"""네이버 카페 특정 게시판 새 글 -> 디스코드 채널 알림 봇.

GitHub Actions에서 5분마다 한 번 실행되고 끝나는 구조.
마지막으로 알린 글 번호는 state.json에 저장한다.
"""
import asyncio
import datetime as dt
import html
import json
import os
import sys

import discord
import requests

CLUB_ID = int(os.environ.get("CAFE_CLUB_ID") or 28870327)
MENU_ID = int(os.environ.get("CAFE_MENU_ID") or 78)
TOKEN = os.environ.get("DISCORD_BOT_TOKEN", "")
CHANNEL_ID = os.environ.get("DISCORD_CHANNEL_ID", "")
TEST_SEND = os.environ.get("TEST_SEND") == "1"

STATE_FILE = "state.json"
MAX_PER_RUN = 10      # 한 번에 너무 많이 쏟아지는 것 방지
KEEPALIVE_DAYS = 30   # GitHub 60일 비활성 자동중지 방지용 주기적 커밋

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
    ),
    "Referer": "https://cafe.naver.com/",
}

ENDPOINTS = [
    # 신규 카페 UI(f-e)에서 쓰는 목록 API
    f"https://apis.naver.com/cafe-web/cafe-boardlist-api/v1/cafes/{CLUB_ID}"
    f"/menus/{MENU_ID}/articles?page=1&pageSize=15&sortBy=TIME&viewType=L",
    # 구형 목록 API (fallback)
    "https://apis.naver.com/cafe-web/cafe2/ArticleListV2dot1.json"
    f"?search.clubid={CLUB_ID}&search.menuid={MENU_ID}"
    "&search.page=1&search.perPage=15",
]


def article_url(aid: int) -> str:
    return f"https://cafe.naver.com/f-e/cafes/{CLUB_ID}/articles/{aid}"


def normalize(raw: dict) -> dict | None:
    a = raw.get("item", raw) if isinstance(raw, dict) else None
    if not isinstance(a, dict):
        return None
    aid = a.get("articleId") or a.get("articleid")
    if not aid:
        return None
    writer = a.get("writerInfo") or {}
    return {
        "id": int(aid),
        "subject": html.unescape(str(a.get("subject") or a.get("title") or "(제목 없음)")),
        "nick": html.unescape(str(a.get("writerNickname") or writer.get("nickName") or "")),
    }


def extract_list(data: dict) -> list:
    for path in (("result", "articleList"), ("message", "result", "articleList")):
        cur = data
        for key in path:
            cur = cur.get(key) if isinstance(cur, dict) else None
        if isinstance(cur, list):
            return cur
    return []


def fetch_articles() -> list[dict]:
    errors = []
    for url in ENDPOINTS:
        try:
            r = requests.get(url, headers=HEADERS, timeout=15)
            r.raise_for_status()
            items = [n for n in map(normalize, extract_list(r.json())) if n]
            if items:
                return items
            errors.append(f"{url} -> 글 목록이 비어 있음")
        except Exception as e:  # noqa: BLE001
            errors.append(f"{url} -> {e}")
    raise RuntimeError("카페 글 목록을 못 가져옴:\n" + "\n".join(errors))


def load_state() -> dict:
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"last_id": 0, "touched": ""}


def save_state(state: dict) -> None:
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
        f.write("\n")


def make_embed(a: dict) -> discord.Embed:
    e = discord.Embed(title=a["subject"][:256], url=article_url(a["id"]), color=0x03C75A)
    if a["nick"]:
        e.set_author(name=a["nick"][:256])
    e.set_footer(text="네이버 카페 새 글")
    return e


async def send(posts: list[dict]) -> None:
    client = discord.Client(intents=discord.Intents.none())
    error: list[Exception] = []

    @client.event
    async def on_ready():
        try:
            ch = await client.fetch_channel(int(CHANNEL_ID))
            for a in posts:
                await ch.send(embed=make_embed(a))
        except Exception as e:  # noqa: BLE001
            error.append(e)
        finally:
            await client.close()

    await client.start(TOKEN)
    if error:
        raise error[0]


def main() -> int:
    if not TOKEN or not CHANNEL_ID:
        print("DISCORD_BOT_TOKEN / DISCORD_CHANNEL_ID 설정 안 됨", file=sys.stderr)
        return 1

    articles = fetch_articles()
    latest = max(a["id"] for a in articles)
    state = load_state()
    last = int(state.get("last_id") or 0)
    today = dt.date.today().isoformat()

    if TEST_SEND:
        top = max(articles, key=lambda a: a["id"])
        print(f"테스트 전송: #{top['id']} {top['subject']}")
        asyncio.run(send([top]))
        if last == 0:
            state.update(last_id=latest, touched=today)
            save_state(state)
        return 0

    if last == 0:
        # 첫 실행: 기존 글은 보내지 않고 기준점만 저장
        print(f"첫 실행. 기준 글 번호 = {latest}")
        state.update(last_id=latest, touched=today)
        save_state(state)
        return 0

    new = sorted((a for a in articles if a["id"] > last), key=lambda a: a["id"])
    new = new[-MAX_PER_RUN:]
    if new:
        print("새 글:", ", ".join(f"#{a['id']}" for a in new))
        asyncio.run(send(new))
        state.update(last_id=new[-1]["id"], touched=today)
        save_state(state)
        return 0

    print("새 글 없음")
    touched = state.get("touched") or "1970-01-01"
    if (dt.date.today() - dt.date.fromisoformat(touched)).days >= KEEPALIVE_DAYS:
        state["touched"] = today
        save_state(state)
    return 0


if __name__ == "__main__":
    sys.exit(main())
