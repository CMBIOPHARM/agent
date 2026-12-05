# Agent 10 — 주주 전용 시세판

최상단 `AGENTS.md`를 상속한다. 충돌하면 최상단 규칙이 우선한다. 지시문: 2026-12-05 대표 작성 「주주 전용 시세판 작업 지시문」.

## 1. 목적과 책임 범위

- 씨엠바이오팜 주주만 들어오는 한 페이지 시세판 `cmpguide.com/value`를 개발 · 운영한다. 회사 소식을 채점표 규칙으로 반영한 **AI 추정가**, 로그인한 주주 본인의 보유 · 평가액 · 수익률, 봉 차트(일 · 주 · 월, 소식 건수 창, 보조지표 이동평균 · 볼린저 · RSI · MACD · 스토캐스틱), 회사소식 · 하는 일 · 가치평가 · 주주 구성(그룹별 비율)을 보여 준다.
- 목적은 주주 친화 정책. 숫자는 규칙대로 일관되게 움직여야 하고, 나쁜 소식도 반드시 올린다.
- 구성: Cloudflare Worker `cmpguide-value`(경로 `cmpguide.com/value*` · `www.cmpguide.com/value*`) + D1 `cmb-value` + Access 앱 `CMB 주주 시세판`(이메일 OTP만) + 재사용 정책 `CMB 주주 허용 목록`.
- 원본 저장소: `CMBIOPHARM/value`(private, 2026-12-05 신설). 저장소 규칙은 그 `AGENTS.md`, 운영 방법 · 추정가 규칙은 `README.md`.

## 2. 실행 조건과 주기

- 개발 · 규칙 변경: 대표 지시가 있을 때. 윈도우 · 휴대폰에서는 `CMBIOPHARM/value`에 `mac-작업` 라벨 Issue(Agent 08).
- 맥 LaunchAgent `com.cmbiopharm.value-auto`(10분): ① main에 분류가 빈 `news/*.md`가 있으면 AI 초안을 채워 PR을 연다(그 파일만 커밋). ② main이 마지막 배포본과 다르면 시험 → 배포. 등록 `bash tools/install_value_auto_mac.sh`, 실행본은 `~/Library/Application Support/CMBIOPHARM/value/bin/value_auto.sh`.

## 3. 입력과 신뢰할 원본

- 소식: `CMBIOPHARM/value` main의 `news/*.md` 중 `status: 확정`. 채점표 `rubric.json`, 기준가 · 기준일 · 발행주식 `config.json`.
- 주주 명부: 구글드라이브 `3_주주명부_261128.pdf`(2026-11-28 현재) + 대표 지시. 시스템 원본은 맥 `~/Library/Application Support/CMBIOPHARM/value/shareholders.json`(Git 밖, 권한 600) → D1. 주민등록번호 · 주소는 넣지 않는다.

## 4. 출력과 저장 위치

- 운영 화면 `cmpguide.com/value`, API `/value/api/me`(본인 행만) · `/value/api/price` · `/value/api/holders`(그룹 합계만).
- 코드 · 소식 · 채점표 변경은 `CMBIOPHARM/value` PR. 맥 작업본 `~/orca/value`, 작업 worktree `~/orca/workspaces/value/<작업>`.
- 맥 Orca 사이드바 이름은 `③💰`(재무)로 시작한다.

## 5. 도구와 실행 환경

- Node(빌드 · 시험 · AI 초안), Python 3(배포 · 주주 동기화), `claude` CLI(헤드리스 토큰 `scripts/macos_runner/claude_token.sh`), `gh`.
- Cloudflare 토큰(저장소 밖): `~/.cloudflare_erp_token.txt`(D1 · Workers), `~/.cloudflare_access_token.txt`(Access 앱 · 정책), `~/.cloudflare_token.txt`(cmpguide.com 경로).

## 6. 완료 기준과 검증

- `node --test tests/` 통과(2026-12-05 기준 23건: 위조 · 다른 앱 · 만료 JWT 차단, 본인 행만, 그룹 합계만, 소식 추가 → 추정가 · 차트 · 평가액 변화, 하락 → 파랑, 월 한도 · 범위 · 소급 금지, 봉 만들기 · 지표 공식).
- 배포 스크립트가 로그인 없이 `/value` · API 8경로를 열어 Access로 넘어가는지(200 아님) 확인한다. 폭 360px 가로 스크롤 없음.

## 7. 로그 · 오류 보고

- `~/Library/Application Support/CMBIOPHARM/value/`: `auto.log`, `last_test.log`, `last_deploy.log`, `deployed_sha`, `fail_count`, 주주 D1 백업 `backups/`.
- 배포 3회 연속 실패 → `CMBIOPHARM/agent`에 `mac-작업` + `mac-확인필요` Issue(자동).

## 8. 다른 에이전트와의 인계

- Agent 09(ERP)와 Cloudflare 계정 · Zero Trust 팀(`super-feather-c23b`) · 토큰을 같이 쓰지만 Worker · D1 · Access 앱은 따로다. 직원용 ERP 정책(`cmbiopharm.com` 도메인)을 이 앱에 붙이지 않는다.
- 투자 라운드 · 주주 변동(재무)은 대표가 확정한 뒤 `shareholders.json` 수정 → `tools/shareholders.py apply`.

## 9. 금지 · 사람 판단

- 대표 확인 없는 소식 게시(AI는 초안 · PR까지만), 확정 소식의 숫자를 대표 몰래 고치기, 채점표 소급 적용.
- 주주 개인 데이터 Git 커밋, Access 허용 목록과 D1을 따로 고치기, Access 잠금 · Worker JWT 검증 해제, workers.dev 주소 켜기.
- 대표 결정 사항: 기준일(마크앤컴퍼니 납입일), 주주별 로그인 이메일, 박태준 대표 취득금액, 채점표 범위 확정, 투자계약 정보 제공 · 비밀유지 조항 확인과 투자사 사전 공유, 거래처 · 기관 · 개인 이름 공개 여부.
- 결정됨(2026-12-05): 주주 탭 = 그룹별 비율, 기준일 이전 차트 = 기준일부터 시작, 저장소 = `CMBIOPHARM/value` 신설, 첫 배포 = 대표 메일만 허용, 차트 = 봉 + 보조지표(지시문 원안 '보조지표 없음'을 대표가 변경, 봉은 소식 날만 움직이고 없는 값을 만들지 않음).
