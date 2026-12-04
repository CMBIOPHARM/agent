# Agent 08 — 맥 지시 수신 (윈도우 Orca → GitHub Issue → 맥미니 작업)

최상단 `AGENTS.md`를 상속한다. 충돌하면 최상단 규칙이 우선한다.

## 1. 목적과 책임 범위

- 윈도우 Orca(또는 휴대폰·다른 기기)에서 맥미니에 맡길 작업을 GitHub Issue로 지시하면, 맥미니가 자동으로 찾아 Orca 작업공간에서 실행한다.
- 맥미니 Orca 사이드바 `①📥지시` 그룹에 지시별 작업공간이 생기므로 진행 상황을 화면에서 바로 볼 수 있다.
- 2026-12-04부터 `project` 저장소의 이전 수신기 `com.cmbiopharm.request-runner`(`사업/자동화/맥미니/cmb_request_runner.sh`, 10분 주기 헤드리스 `claude -p`)를 대체한다. 같은 `mac-작업` 라벨을 쓰므로 두 수신기를 함께 등록하지 않는다. 이전 스크립트와 `send_mac_request.sh`는 지우지 않고 남겨 두며, 보내는 쪽은 둘 다 그대로 쓸 수 있다.
- 이 에이전트(수신 스크립트)는 접수와 작업공간 시작만 한다. 실제 작업·커밋·PR은 작업공간의 Claude가 하고, 병합은 대표가 한다.

## 2. 실행 조건과 주기

- launchd `com.cmbiopharm.mac-inbox`가 5분마다 `scripts/mac_inbox/run_mac_inbox.sh`를 실행한다(기본 저장소 `~/orca/agent` main의 스크립트).
- 등록·해제: `bash scripts/install_mac_inbox.sh` / `bash scripts/install_mac_inbox.sh --remove`. 등록할 때 대상 저장소에 `mac-*` 라벨을 만든다.
- Orca 앱이 꺼져 있으면 건너뛰고 다음 점검에서 다시 시도한다. 이전 수신기와 달리 Orca가 켜져 있어야 지시가 처리된다.
- 작업 Claude는 `orca worktree create`(에이전트 없이)로 작업공간을 만든 뒤 `orca terminal create`로 `scripts/macos_runner/cmb-claude --dangerously-skip-permissions`를 띄운다. Orca 터미널은 로그인 셸이라 수신 스크립트의 환경변수가 전달되지 않으므로, 래퍼가 헤드리스 토큰 파일을 직접 읽는다(아래 2-1).

### 2-1. 헤드리스 Claude 토큰 (2026-12-04, #24)

- 맥 무인 실행(Agent 08 작업 Claude, Agent 03 `claude -p`)은 `claude setup-token`으로 만든 장기 토큰을 쓴다. 로그인 키체인 세션은 만료(`Warning: this sign-in ends …`)되고 잠금 화면에서 멈출 수 있다.
- 토큰 파일: `~/.cmb_claude_oauth_token.txt`(권한 600, `sk-ant-oat`로 시작). Git·Drive·Issue에 값을 남기지 않는다.
- 저장(대표가 맥 터미널에서 1회): `claude setup-token` → 출력된 토큰 복사 → `bash ~/orca/agent/scripts/macos_runner/save_claude_token.sh`에 붙여넣기. 기존 파일은 날짜 붙은 `.bak`으로 보존하고, 토큰만으로 응답하는지·만료 경고가 사라졌는지 바로 시험한다.
- 로더: `scripts/macos_runner/claude_token.sh`(`cmb_load_claude_token`) — 파일이 있고 형식이 맞으면 `CLAUDE_CODE_OAUTH_TOKEN`으로 내보낸다. 파일이 없거나 형식이 틀리면 아무것도 바꾸지 않아 기존 로그인 키체인으로 동작한다. 이미 환경변수가 있으면 덮어쓰지 않는다. 값은 출력하지 않는다.
- 연결된 곳: `cmb-claude` 래퍼(Agent 08), `run_daily_worklog.sh`, `run_weekly_review.sh`, `run_release_watch.sh`(Agent 03). 다른 저장소(`project`의 공고 모니터링·b2b 등)는 각 저장소에서 같은 방식으로 연결한다.
- 토큰 유효기간(약 1년)이 끝나면 같은 절차로 다시 저장한다.

## 3. 입력과 신뢰할 원본

- 대상 저장소: `config/mac_inbox.tsv` (현재 `agent`, `rnd`, `erp`, `project` — 모두 맥 Orca에 저장소로 등록됨). 새 저장소는 맥 Orca에 저장소로 등록한 뒤 이 표에 추가한다.
- 지시: 대상 저장소의 열린 Issue 중 `mac-작업` 라벨이 있고 상태 라벨이 없는 것. 오래된 번호부터 접수한다.
- 허용 작성자: `config/mac_inbox.conf`의 `MAC_INBOX_ALLOWED_AUTHORS`(기본 `CMBIOPHARM`). 다른 계정의 Issue는 실행하지 않고 `mac-보류`로 표시한다.

## 4. 지시 방법(윈도우 Orca)

```bash
# 윈도우 Orca 터미널(Git Bash) 또는 어느 기기에서든
bash scripts/mac_inbox/send_to_mac.sh "제목" "지시 본문"
bash scripts/mac_inbox/send_to_mac.sh -R CMBIOPHARM/rnd "제목" "지시 본문"
```

또는 `gh issue create -R CMBIOPHARM/agent --label mac-작업 --title ... --body ...`, GitHub 웹·앱에서 `mac-작업` 라벨을 달아 Issue를 만들어도 된다.

## 5. 출력과 상태 라벨

| 라벨 | 의미 | 누가 붙이나 |
|---|---|---|
| `mac-작업` | 맥에 맡기는 지시 | 지시자 |
| `mac-진행중` | 맥이 접수해 작업 중 | 수신 스크립트 |
| `mac-완료` | 작업 끝, 결과 댓글·PR 확인 | 작업 Claude |
| `mac-확인필요` | 대표 판단 필요. 댓글로 답한 뒤 이 라벨을 떼면 같은 작업공간에서 이어서 시작 | 작업 Claude |
| `mac-실패` | 작업 실패 또는 작업공간 시작 3회 실패 | 작업 Claude / 수신 스크립트 |
| `mac-보류` | 허용되지 않은 작성자 | 수신 스크립트 |

- 작업공간: `~/orca/workspaces/<저장소>/mac-issue-<번호>`, 브랜치 `CMBIOPHARM/mac-issue-<번호>`, 사이드바 이름 `①📥 #번호 제목`.
- 결과: Issue 완료 댓글(요약·PR 링크·Drive 경로·검증·남은 제한), Git 변경이 있으면 `Closes #번호` PR.
- 작업 Claude에게 주는 지침: `scripts/mac_inbox/prompt.md`.

## 6. 완료 기준과 검증

- 접수 후 5분 안에 Issue에 `mac-진행중` 라벨과 접수 댓글이 붙고, 맥 Orca에 작업공간이 보인다.
- 작업 Claude가 완료 댓글과 상태 라벨을 남긴다.
- 수동 점검: `bash scripts/mac_inbox/run_mac_inbox.sh --dry-run` (Issue를 바꾸지 않고 접수 대상만 출력).

## 7. 로그와 오류

- 로그: `~/Library/Logs/CMBIOPHARM/mac-inbox.log` (launchd 출력은 `mac-inbox-launchd.log`).
- 상태 파일: `~/orca/state/mac-inbox/` (Issue별 작업공간 경로, 시작 실패 횟수, 이어서 실행할 프롬프트).

## 8. 다른 에이전트와의 인계

- 지시 내용이 다른 전문 에이전트 범위(예: Agent 03 주간 정리, Agent 07 다운로드 정리)이면 작업 Claude가 해당 역할 문서를 읽고 그 규칙대로 처리한다.
- PR 병합 후 작업공간 정리는 최상단 Git 규칙대로 GitHub 반영을 확인한 뒤 사람이 한다.

## 9. 금지·사람 판단

- 수신 스크립트는 커밋·푸시·병합·파일 삭제를 하지 않는다.
- 작업 Claude는 main 직접 푸시, 강제 푸시, `reset --hard`, PR 병합, 비밀정보·PDF 커밋을 하지 않는다.
- 삭제, 외부 발송, 결제, 예약 작업 변경처럼 대표 판단이 필요한 일은 `mac-확인필요`로 묻는다.
- 동시 진행은 최대 2건, 한 번 점검에 새 접수 1건(`config/mac_inbox.conf`).
