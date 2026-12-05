# CMBIOPHARM 전문 에이전트 등록부

이 문서는 최상단 `AGENTS.md`를 상속하는 전문 에이전트의 번호, 역할과 운영 상태를 관리한다.
총괄 운영 규칙은 항상 최상단 `AGENTS.md`가 우선한다.

## 등록 현황

| 번호 | 역할 | 상태 | 역할 문서 |
|---|---|---|---|
| Agent 00 | 전체 운영·저장·기기·전문 에이전트 조정 | 운영 중 | `../AGENTS.md` |
| Agent 01 | 연구개발 | 설계 예정 | 추후 작성 |
| Agent 02 | 시뮬레이션 강화 | 설계 예정 | 추후 작성 |
| Agent 03 | 매일 루틴 업무 — 주간 업무중점 초안을 ERP로(토 · 일 10:00, Mac `com.cmbiopharm.weekly-review`, agent#46). 일일요약은 중지 | 운영 중 | `AGENT-03-매일업무일지.md` |
| Agent 04 | 주간 업무지시·주간 요약 — ERP '주간 업무중점'(cmpguide.com/erp/hr/weekly) 초안. 실행은 Agent 03의 Mac LaunchAgent 하나(토 · 일 10:00)로 통합(agent#46) | 운영 중(ERP 배포 뒤) | `CMBIOPHARM/rnd`의 `agents/AGENT-04-주간업무지시.md` |
| Agent 05 | 미지정 | 비어 있음 | 추후 작성 |
| Agent 07 | 다운로드 수신 정리 — Windows 다운로드 폴더를 재무(통장 · 카드 · 홈택스 · 계산서 · 구매증빙) · R&D(분석 원자료 · 세기원 결과 · Elicit · 논문) Drive 폴더로 자동 분류, 분석 원자료가 들어오면 Agent 02 시뮬레이터 데이터 갱신 호출 (15분, Windows) | 운영 중 | `AGENT-07-다운로드수신정리.md` |
| Agent 08 | 맥 지시 수신 — 윈도우 Orca가 `mac-작업` 라벨 Issue로 지시하면 맥미니가 5분 안에 찾아 Orca 작업공간(사이드바 `①📥지시`)에서 Claude로 실행, 결과·PR을 Issue로 회신 (5분, Mac) | 운영 중 | `AGENT-08-맥지시수신.md` |
| Agent 09 | ERP 전담 — 사내 ERP(cmpguide.com/erp) 개발 · 시험 · 배포 준비. 원본 `CMBIOPHARM/erp`(2026-12-04 rnd `사업/ERP/`에서 분리), 맥 사이드바 `②🧾` (지시 시). 연구개발 '일자별 연구조사' 탭은 맥 `com.cmbiopharm.rnd-daily`가 매일 20:40 · 07:30 갱신. 인사 '매일 업무일지' 요약 · 누적 · 올리기는 맥 `com.cmbiopharm.worklog-sync`가 5분마다 처리 | 운영 중 | `AGENT-09-ERP.md` |
| Agent 09 | ERP 전담 — 사내 ERP(cmpguide.com/erp) 개발 · 시험 · 배포 준비. 원본 `CMBIOPHARM/erp`(2026-12-04 rnd `사업/ERP/`에서 분리), 맥 사이드바 `②🧾` (지시 시). 연구개발 '일자별 연구조사' 탭은 맥 `com.cmbiopharm.rnd-daily`가 매일 20:40 · 07:30 갱신 | 운영 중 | `AGENT-09-ERP.md` |
| Agent 10 | 주주 전용 시세판 — `cmpguide.com/value`(Access 이메일 OTP · 주주만). 소식 → 채점표 → AI 추정가 · 주주 본인 보유 평가. 원본 `CMBIOPHARM/value`, 맥 `com.cmbiopharm.value-auto`(10분: AI 초안 PR · main 변경 시 시험 → 배포), 사이드바 `③💰` | 운영 중(대표 메일만 허용, 주주 메일 추가 대기) | `AGENT-10-주주시세판.md` |
| Agent 09 | ERP 전담 — 사내 ERP(cmpguide.com/erp) 개발 · 시험 · 배포 준비. 원본 `CMBIOPHARM/erp`(2026-12-04 rnd `사업/ERP/`에서 분리), 맥 사이드바 `②🧾` (지시 시). 연구개발 '일자별 연구조사' 탭은 맥 `com.cmbiopharm.rnd-daily`가 매일 20:40 · 07:30 갱신, R&D 현황판 핵심 연구주제 주차별 달성도 기록 · 연구개발 화면 재배포는 `com.cmbiopharm.rnd-weekly`가 매주 월 08:30, 논문 원문 확보 탭 목록 갱신 재배포는 `com.cmbiopharm.rnd-daily-deploy`가 매일 02:30 | 운영 중 | `AGENT-09-ERP.md` |

번호 메모: Agent 05 · 06은 `CMBIOPHARM/rnd`의 `agents/README.md`에서 문헌 · 특허 수집, 분석의뢰 관리로 쓰고 있다(Agent 05는 2026-12-04 agent#42로 맥 가동 — LaunchAgent `com.cmbiopharm.lit-nightly` 매일 02:00, 역할 문서 rnd `agents/AGENT-05-문헌특허수집.md`. 2026-12-06 대표 지시로 흐름 변경: 주제 13개, 매일 원문확보 — 찾은 논문은 그날 무료본 탐색 → 무료본은 Drive 원문확보 폴더로 자동 확보 · 카드 · 실험 행까지, 유료는 원문 요청목록 '요청' → ERP 현황판(DOI · 출판사 버튼). 요청 메일 · 금요일 주 20편 묶음 없음 — rnd#17 · erp#23). 새 번호는 두 등록부를 함께 보고 정한다.

에이전트 번호는 한 번 실제 업무에 사용하기 시작하면 다른 역할에 재사용하지 않는다. 역할이 종료되면 문서를 삭제하지 않고 상태를 `중지` 또는 `보관`으로 바꾼다.

## GitHub Project 운영 현황판

- CMBIOPHARM 조직의 에이전트 전용 GitHub Project 하나에서 모든 전문 에이전트의 상태와 업무를 누적 관리한다.
- 최상단 `AGENTS.md`와 각 역할 문서가 운영 규칙의 원본이며, GitHub Project는 진행 상황과 이력을 보는 현황판이다.
- 에이전트마다 상위 항목 하나를 만들고 `번호`, `역할`, `상태`, `담당 범위`, `실행 주기`, `최근 실행`, `다음 작업`을 관리한다.
- 구체적인 개발·조사·자동화 작업은 저장소 Issue로 만들고 해당 에이전트 상위 항목과 연결한다.
- 기본 상태는 `설계 예정`, `준비`, `운영 중`, `대기`, `중지`, `보관`을 사용한다.
- 완료 항목과 중지된 에이전트도 삭제하지 않고 Project에 남겨 운영 이력을 보존한다.
- Project의 상태를 바꾸면서 역할이나 저장 정책이 달라지면 관련 Markdown 문서도 같은 작업에서 갱신한다.

## Agent 00 통합 저장소 감시

- 감시 대상 저장소는 최상위 `config/repositories.tsv`에 등록한다.
- Mac의 `scripts/mac_hub_routine.sh`가 등록된 저장소를 15분마다 순회한다.
- 각 저장소에서 GitHub 연결, `main` 동기화, 미커밋 변경, 분기 상태와 미병합 원격 브랜치를 확인한다.
- 깨끗한 `main`이 `origin/main`보다 뒤에 있을 때만 fast-forward한다.
- 자동 커밋, 자동 푸시, 브랜치 병합과 파일 삭제는 하지 않는다.
- 실행 로그는 `~/Library/Logs/CMBIOPHARM/agent-hub.log`에 기록한다.

## Agent 03 매일 업무일지 요약·점검

- 일일요약(`scripts/daily_worklog/run_daily_worklog.sh`)은 2026-10-18부터 자동 실행을 중지했다. 필요할 때만 `--date`로 수동 실행한다.
- 매일 업무일지 요약은 2026-12-04부터 ERP '누적 · 올리기'(agent#48, 맥 `com.cmbiopharm.worklog-sync`)가 맡는다. 주간 정리 입력(`collect_week.py`)도 ERP 업무일지를 먼저 읽고 못 읽으면 Drive 원본을 쓴다(`AGENT-09-ERP.md` §16).
- 입력은 공유 드라이브 `CMBIOPHARM/업무일지/<이름>/` 원본(읽기 전용), 대상자는 `config/daily_worklog_people.tsv`.
- 출력은 v0 초안 `YYYY-MM-DD_일일요약_v0.docx`이며 대표 내 드라이브 `09. 인사/01. 차주업무지시/YYYY-MM-DD주/`(그 주 월요일)에 저장한다.
- 대표가 검토·수정을 지시하면 v1 이상을 공유 드라이브 `CMBIOPHARM/업무일지/`에 올린다. 자동 실행은 공유 드라이브에 쓰지 않는다.
- 실행 로그는 `~/Library/Logs/CMBIOPHARM/daily-worklog.log`에 기록한다.
- 주간 정리 v0: launchd `com.cmbiopharm.weekly-review`가 일요일 10:00에 `scripts/weekly_review/run_weekly_review.sh`를 실행한다. 사람별 `<차주 월요일>주_주간정리_<이름>_v0.docx`(앞쪽 지난주 중점 대비 수행, 뒤쪽 차주 권장 업무)를 같은 주 폴더에 저장하고, 같은 v0을 공유 드라이브 `업무일지/주간_업무중점/<주>/`에도 올린다(2026-12-04 대표 지시). 로그는 `weekly-review.log`에 남긴다.
- 주간 정리 입력에는 대표가 매주 넣는 사내 카톡 백업(`09. 인사/01. 차주업무지시/사내 카톡 백업/`)의 지난주 대화가 포함된다. 대표 이행 지시는 앞쪽 대조 행과 뒤쪽 맨 앞 행으로 들어간다.
- v1 발행: 대표가 v0 폴더에 첫 줄이 `v1발행`인 메모장(.txt)을 저장하면 launchd `com.cmbiopharm.weekly-release`(10분 주기)가 메모를 반영해 공유 드라이브 `업무일지/주간_업무중점/<주>/`에 `_vN.docx`를 발행하고 `<메모>_결과.txt`로 회신한다.

## Agent 08 맥 지시 수신

- 윈도우 Orca·휴대폰에서 `bash scripts/mac_inbox/send_to_mac.sh "제목" "지시"`(또는 `mac-작업` 라벨 Issue)를 만들면 맥미니 launchd `com.cmbiopharm.mac-inbox`가 5분마다 찾아 접수한다.
- 대상 저장소는 `config/mac_inbox.tsv`, 허용 작성자·동시 진행 수는 `config/mac_inbox.conf`에서 관리한다.
- 접수하면 `mac-진행중` 라벨을 붙이고 Orca 작업공간 `mac-issue-<번호>`(사이드바 `①📥 #번호 제목`)를 만들어 Claude를 실행한다. Claude는 `scripts/mac_inbox/prompt.md` 지침대로 작업하고 PR·완료 댓글을 남긴 뒤 `mac-완료`로 바꾼다. 병합은 대표가 한다.
- 대표 판단이 필요하면 `mac-확인필요`로 묻는다. 댓글로 답하고 라벨을 떼면 같은 작업공간에서 이어서 시작한다.
- 로그는 `~/Library/Logs/CMBIOPHARM/mac-inbox.log`에 남긴다.

## 문헌 데이터 · 보유 논문 탐색 (paper-auto 확장, 대표 지시 2026-12-05)

rnd main `scripts/paper_auto/run_paper_auto.py`(launchd `com.cmbiopharm.paper-auto`, 1시간, Mac) 한 작업 안에서 돈다. 새 정기 작업을 따로 만들지 않았다. 담당: 문헌 · 모델 데이터는 rnd Agent 02(시뮬레이터 데이터 갱신), ERP 화면은 Agent 09.

| 단계 | 실행 · 주기 | 입력 | 출력 | 토큰 |
|---|---|---|---|---|
| 문헌 점 점검표 | 매 실행 `python -m capsim litreview --drive` | rnd `scripts/capsim/data/literature.json` + 판정 `literature_review.json` | rnd `연구/AI_소재예측/문헌점검/관계별_문헌점.md`, Drive `00. AI_R&D_Knowledge_Base/CaPSim/문헌점검/문헌점_YYYY-MM-DD.csv`(바뀐 때만, 같은 이름은 `_HHMM`) | 0 |
| ERP 카테고리 수정 가져오기 | 매 실행 `scripts/paper_auto/category_sync.py` | ERP D1 `paper_category_edits`(읽기 전용, 토큰 `~/.cloudflare_erp_token.txt`) | rnd `논문/paper_category_overrides.json` | 0 |
| 보유 논문 카탈로그 | 매 실행 `scripts/paper_auto/paper_catalog.py` | Drive `Paper_RAW` 전 폴더 · `Elicit_RAW` · rnd `논문/` PDF(읽기만 — 옮기거나 이름 바꾸지 않음), 카드, 카테고리 트리 `data/paper_categories.json` | rnd `논문/paper_catalog.json`(논문 한 편 = 한 줄, Drive 파일 id) → ERP 재배포 | 0 |
| 논문 카드 2단계(실험 행) | 매 실행 `paper_cards.py`, **대표 확인 뒤 `--backlog on`** 으로만 켬. 켜면 22:00~07:00 KST 하루 150편 · 한 번 10편, 끝나면 하루 20편으로 자동 복귀 + 알림 Issue | 카탈로그의 '대기' 논문 | rnd `논문/분석카드/` + `scripts/capsim/data/literature_rows.json` | Claude(구독) |
| 실험 행 검증 | 매 실행 `python -m capsim rowverify` (규칙 · 통계 · 사내 실측 대조 · 등급). 켜면 밤에 `--gpt`(지팀장 2차 추출, 한 번 20행), 월요일 첫 밤 `--weekly`(20행 재추출 + 사람 확인 10행) | `literature_rows.json`, Drive 원문, `inhouse.json` | `literature_rows.json` 검증 상태 · 이력, `연구/AI_소재예측/문헌점검/실험행_검증현황.md` · `주간검증_YYYY-Www.md` | 0 / GPT(구독) |
| 일일 업무보고 칸 | 매일 07:00 `scripts/generate_daily_report.sh` → rnd `scripts/paper_auto/daily_status.py` | rnd origin/main(git show) · paper-auto 상태 폴더 | 보고서 '문헌 데이터' 절(카드 진행 · 예상 완료일 · 검증 상태 · 미분류 · 홀드아웃 오차 추이) | 0 |
| Claude 인증 만료 경고 | 매일 07:00 `scripts/generate_daily_report.sh` → `scripts/claude_login_check.py` | `claude auth status` 의 loginExpiresAt(키체인) · `~/.cmb_claude_oauth_token.txt` 저장일 + 365일(또는 `.expires` 파일) | 만료 3일 전부터 보고서 맨 위 경고, '실행 환경' 칸에 만료일 한 줄. 갱신은 대표가 직접(대표 지시 2026-12-05) | 0 |

- 로그 · 상태: `~/Library/Application Support/CMBIOPHARM/paper-auto/` 의 `run.log` · `last_run.json` · `cards_state.json` · `cards_config.json` · `catalog_cache.json` · `rowverify_state.json` · `holdout_history.json`.
- 모델 상수(`calibration.json`)는 이 단계들이 바꾸지 않는다. 문헌 판정을 적합에 반영(`literature_review.json` `apply_to_fit`)하거나 상수를 바꾸는 것은 대표 확인 뒤 사람이 한다.
- PDF는 Git · ERP · Worker · R2 에 올리지 않는다(ERP는 Drive 파일 id 링크만). 카테고리는 보기용이며 Drive 폴더 구조와 무관하다.

## Mac launchd의 Google Drive 접근

- launchd 작업은 권한 없이 `~/Library/CloudStorage`를 읽지 못한다. Drive를 쓰는 작업은 `scripts/macos_runner/build_drive_runner.sh`로 만든 `cmb-drive-runner`를 거쳐 실행하고, 이 실행기에만 전체 디스크 접근 권한을 준다.
- 권한이 있어도 launchd 작업은 Drive가 아직 내려받지 않은 파일(다른 기기·웹에서 막 저장한 파일)을 열면 `Resource deadlock avoided`(EDEADLK)로 실패한다. 실행기 뒤에 `cmb-materialize`(같은 빌드 스크립트가 만듦, 권한 불필요)를 두어 내려받기를 허용한다: `cmb-drive-runner cmb-materialize /bin/bash 스크립트`.

## 역할 문서 필수 항목

각 역할 문서는 다음 항목을 포함한다.

1. 목적과 책임 범위
2. 실행 조건과 주기
3. 입력 자료와 신뢰할 원본
4. 생성하는 출력과 저장 위치
5. 사용할 도구와 실행 환경
6. 완료 기준과 검증 방법
7. 로그·오류 보고 방식
8. 다른 에이전트와의 인계 조건
9. 금지하거나 사람의 판단이 필요한 작업

## 실행 순서

1. 최신 `origin/main`의 최상단 `AGENTS.md`를 읽는다.
2. 이 등록부에서 배정된 번호와 운영 상태를 확인한다.
3. 해당 역할 문서를 읽고 정해진 범위 안에서 작업한다.
4. 결과를 최상단 저장 규칙에 따라 GitHub 또는 Google Drive에 저장한다.
5. 완료 결과, 저장 경로, 검증 결과와 다음 인계 대상을 보고한다.

## 수정이력

| 일시 | 작성 | 내용 |
|---|---|---|
| 2026-12-04 10:00 | 페 총괄(Claude Opus 5.5) | Agent 07(다운로드 수신 정리) 등록, rnd 등록부와 번호 겹침 메모. 수정이력 표 신설 |
| 2026-12-04 12:00 | 페 총괄(Claude Opus 5.5) | Agent 08(맥 지시 수신) 등록. Orca 사이드바를 업무 구분(①지시 ②ERP ③재무 ④R&D ⑤품질 ⑥업무일지 ⑦맥운영 ⑧보관)으로 정리 |
| 2026-12-04 12:30 | 페 총괄(Claude Opus 5.5) | Agent 09(ERP 전담) 등록 — 전용 저장소 `CMBIOPHARM/erp` 분리, 통합 감시 · 맥 지시 수신 대상에 추가 |
| 2026-12-04 13:45 | 페 총괄(Claude Opus 5.5, 맥) | agent#27: ERP '어제 연구조사' 칸 삭제 → 연구개발 '일자별 연구조사' 탭 · 매일 자동 갱신 상시 규칙(`AGENT-09-ERP.md` §10) |
| 2026-12-04 16:15 | 맥미니 Agent 08(Claude Opus 5.5) | agent#35: ERP R&D 현황판 메인에서 '논문 원문 확보' 영역 삭제(중제목 탭과 중복, 탭은 전용 화면) · 메인 = 핵심 연구주제 달성도 상시 규칙(`AGENT-09-ERP.md` §11) |
| 2026-12-04 18:45 | 맥미니 Agent 08(Claude Opus 5.5) | agent#46: 주간 업무중점 드라이브 → ERP. Agent 04 실행 위치를 Mac `com.cmbiopharm.weekly-review`(토 · 일 10:00) 하나로 정리(클라우드 예약 작업 없음 확인) |
| 2026-12-04 19:30 | 맥미니 Agent 08(Claude Opus 5.5) | agent#48: 매일 업무일지를 ERP로 — 쓰기 · 끌어다 놓기 · Drive 일일 보고서 백필 · 날짜별 요약 · 누적, 맥 `com.cmbiopharm.worklog-sync`(5분) 등록, 주간 정리 입력을 ERP 업무일지 우선으로(`AGENT-09-ERP.md` §16) |
| 2026-12-05 15:50 | Agent 10(Claude Opus 5.5, 맥) | Agent 10(주주 전용 시세판) 등록 — 전용 저장소 `CMBIOPHARM/value` 신설, 통합 감시 · 맥 지시 수신 대상에 추가 |
| 2026-12-04 18:15 | 맥미니 Agent 08(Claude Opus 5.5) | agent#40: ERP 연구개발 '보유 논문 · 분석 데이터' 탭(논문 원문 확보 옆) 화면 구성 · 자동 갱신(paper-auto → rnd `논문/paper_library.json`) · 유출 검사 상시 규칙(`AGENT-09-ERP.md` §12) |
| 2026-12-04 18:50 | 맥미니 Agent 08(Claude Opus 5.5) | agent#41: 논문 근거 DB(rnd `data/evidence/`) · ERP 연구개발 '근거 찾기'(DOE 추천 버튼 · 맥 Claude 세 구분 답 · LaunchAgent `com.cmbiopharm.evidence-ask`) · '연구 판단 · DOE · 대외 자료 전에 근거 DB 먼저 조회' 상시 규칙(`AGENT-09-ERP.md` §13) |
| 2026-12-04 19:00 | 맥미니 Agent 08(Claude Opus 5.5) | agent#42: rnd Agent 05 야간 문헌 수집 맥 가동(`com.cmbiopharm.lit-nightly` 02:00) · ERP 논문 원문 확보 탭 매일 갱신(`com.cmbiopharm.rnd-daily-deploy` 02:30) · '구할 수 없음' 수동 체크 상시 규칙(`AGENT-09-ERP.md` §14) |
| 2026-12-04 19:50 | 맥미니 Agent 08(Claude Opus 5.5) | agent#53: 원문 요청목록 단일 원천(rnd `논문/원문확보/원문확보_요청목록.json`) · 대화 중 기록 도구(`paper_request_add.py`) 규칙을 최상단 `AGENTS.md` 파일과 산출물에 추가, `AGENT-09-ERP.md` §15(요청 칸 · 거르기 · 14일 · paper-auto 추적) |
| 2026-12-06 08:40 | 맥미니 총괄(Claude Opus 5.5) | Agent 05 흐름 변경 반영(대표 지시 2026-12-06): 매일 원문확보(무료본 자동 확보 · 유료는 요청 → ERP 현황판 DOI · 출판사 버튼), 요청 메일 · 금요일 묶음 없음, 주제 13개, ERP 현황판 목록 등록일(`AGENT-09-ERP.md` §14 · §15, rnd#17 · erp#23) |
| 2026-12-05 10:45 | 맥미니 Agent 08(Claude Opus 5.5) | agent#57: 대화 수집기 후보를 `[웹 문헌]` 칸만 · 보유(Paper_RAW 목록 · 분석 카드) · 이미 요청(상태 무관) · Elicit 대조로 중복 없이, 사유별 건수 기록(`AGENT-09-ERP.md` §15, rnd#13) |
| 2026-12-04 19:30 | 맥미니 Agent 08(Claude Opus 5.5) | agent#54: 최상위 `AGENTS.md` 현행화 — 대화 기록(`CMBIOPHARM/agent-conversations`) Windows 예외 작업 명시 · 통합 감시 등록, 고민지도 자동 갱신 폐지 반영, Windows 잔류 자동화 3건 · Mac 이관 3건(12-07 이후 해제) 목록 |
