# cafewrecker

네이버 카페 특정 게시판에 새 글이 올라오면 디스코드 채널에 알려주는 봇.
GitHub Actions에서 5분마다 확인함. 서버 필요 없음, 무료.

- 대상: `https://cafe.naver.com/f-e/cafes/28870327/menus/78`
- 보내는 내용: 글 제목, 작성자, 링크

## 세팅

### 1. 디스코드 봇 만들기 (관리자: 나)

1. https://discord.com/developers/applications → **New Application**
2. 왼쪽 **Bot** → **Reset Token** → 토큰 복사 (한 번만 보임. 절대 공유 금지)
3. Privileged Gateway Intents는 전부 꺼둬도 됨
4. 왼쪽 **General Information**에서 **Application ID** 복사

### 2. 스트리머 서버에 초대 (스트리머)

아래 링크의 `APP_ID`를 위 Application ID로 바꿔서 스트리머에게 전달:

```
https://discord.com/oauth2/authorize?client_id=APP_ID&scope=bot&permissions=19456
```

권한: 채널 보기, 메시지 보내기, 링크 첨부 (이것만 요청함)

스트리머가 할 일:
1. 링크 클릭 → 서버 선택 → 승인
2. 알림 받을 채널 ID 전달
   - 디스코드 설정 → 고급 → **개발자 모드** 켜기
   - 알림 채널 우클릭 → **채널 ID 복사**
3. 비공개 채널이면 채널 권한에 봇 추가

### 3. GitHub 설정 (관리자: 나)

저장소 **Settings → Secrets and variables → Actions**

| 종류 | 이름 | 값 |
|---|---|---|
| Secrets | `DISCORD_BOT_TOKEN` | 1번에서 복사한 봇 토큰 |
| Variables | `DISCORD_CHANNEL_ID` | 스트리머가 준 채널 ID |
| Variables (선택) | `CAFE_CLUB_ID` | 다른 카페로 바꿀 때만. 기본 `28870327` |
| Variables (선택) | `CAFE_MENU_ID` | 다른 게시판으로 바꿀 때만. 기본 `78` |

### 4. 테스트

**Actions** 탭 → **cafe-alert** → **Run workflow** → `최신 글 1개를 디스코드로 테스트 전송` 체크 → Run

디스코드에 최신 글 하나가 뜨면 성공. 이후는 5분마다 자동 실행.

## 참고

- 저장소는 **public** 유지. private이면 무료 실행 시간(월 2000분) 초과함. 토큰은 Secret이라 public이어도 안 보임.
- 실행이 GitHub 사정으로 5~15분 밀릴 수 있음.
- 첫 실행 때는 기존 글을 보내지 않음. 기준 글 번호만 `state.json`에 저장함.
- 한 번에 최대 10개까지만 보냄.
- 60일 비활성으로 자동 중지되는 걸 막으려고 30일마다 `state.json`을 커밋함.
- 네이버 내부 API를 쓰므로 네이버가 구조를 바꾸면 깨질 수 있음. 실패하면 Actions 로그 확인.
