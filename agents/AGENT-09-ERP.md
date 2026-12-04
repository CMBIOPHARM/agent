# Agent 09 — ERP 전담

최상단 `AGENTS.md`를 상속한다. 충돌하면 최상단 규칙이 우선한다.

## 1. 목적과 책임 범위

- 사내 ERP `cmpguide.com/erp`(Cloudflare Worker `cmpguide-erp` · D1 `cmb-erp`, Access 잠금)의 개발 · 시험 · 배포 준비 · 문서를 전담한다.
- 모듈: 구매 · 영업(견적 · 거래명세서 · 세금계산서) · 거래처 · CRM · 재고 · 생산 · 재무 · 인사(연차 · 결재) · 정부과제 · 연구개발 탭 · 품질문서.
- 원본 저장소: `CMBIOPHARM/erp` (2026-12-04 `CMBIOPHARM/rnd`의 `사업/ERP/`에서 이력째 분리). 저장소 규칙은 그 저장소의 `AGENTS.md`, 기능 · 배포 기록은 `README.md`.

## 2. 실행 조건과 주기

- 대표 지시가 있을 때. 윈도우에서는 `CMBIOPHARM/erp`에 `mac-작업` 라벨 Issue로 맡기면 Agent 08이 맥에서 실행한다.
- ERP 코드 배포의 정기 자동 실행은 없다. 정기 백업 등 자동화가 필요하면 역할 문서와 `config/`에 먼저 기록한다.
- 예외(데이터만 보냄, 배포 아님): 맥 LaunchAgent `com.cmbiopharm.rnd-daily`가 매일 20:40(그날) · 07:30(전날 보충)에 연구 레포 커밋 · 연구 md를 모아 '일자별 연구조사' 항목을 `POST /erp/ingest/rnd-daily`로 보낸다(아래 §10).
- rnd main `paper-auto`(1시간)는 새 논문 PDF가 있을 때 project `사업/자동화/맥미니/erp_deploy_mac.sh`로 ERP를 재배포한다. 이 스크립트는 `CMBIOPHARM/erp` main을 배포한다(project PR #8 병합, 2026-12-04).
- 논문 분석 카드(agent#39, rnd PR #6): ERP '논문 원문 확보'에서 올린 논문은 같은 paper-auto가 rnd `scripts/paper_auto/paper_cards.py`로 카드를 만들어 rnd main `논문/분석카드/`에 커밋하고 곧바로 재배포한다. 카드는 **배포 때 Worker에 고정**되므로 카드가 main에 있는데 화면이 '분석 대기'면 재배포가 안 된 것이다 — paper-auto는 main 카드 목록이 마지막 배포본과 다르면 다음 실행에서 다시 배포한다. 새로 올린 논문(48시간 안)은 하루 상한 없이 다음 실행에 분석하고, 모델 실패는 매 실행 재시도 → 3회째 요약 없는 카드로 닫고 `CMBIOPHARM/agent`에 알림 Issue(`mac-작업` + `mac-확인필요`)를 낸다. ERP 배포 3회 연속 실패도 같은 방식으로 알린다. 자세한 것은 rnd `scripts/paper_auto/README.md`.

## 3. 입력과 신뢰할 원본

- 코드 · 문서: `CMBIOPHARM/erp` main.
- 연구비 예산 · 계획의 기준은 `07. 구매관리/00. 연구비 원장 MASTER` xlsx. ERP와 숫자가 다르면 MASTER가 기준.
- 연구개발 탭 화면 생성기: `CMBIOPHARM/rnd`(`scripts/dashboard`, `scripts/capsim`, `scripts/cmbind`).

## 4. 출력과 저장 위치

- 코드 · 문서 변경은 `CMBIOPHARM/erp` PR. 맥 작업본 `~/orca/erp`, 작업 worktree `~/orca/workspaces/erp/<작업>`.
- 맥 Orca 사이드바 이름은 `②🧾`로 시작한다.

## 5. 도구와 실행 환경

- Python 3(배포 · 수신 창구 설정), Node(시험), Cloudflare API 토큰(저장소 밖 `~/.cloudflare_erp_token.txt`).

## 6. 완료 기준과 검증

- 바꾼 모듈의 `tests/*_test.mjs` 통과(전체 8묶음 기준 2026-12-04: 413건).
- 운영 배포는 대표 승인 뒤 `python deploy_erp.py`, 배포 후 화면 확인 결과를 README 수정이력에 적는다.

## 7. 로그 · 오류 보고

- PR 본문과 README 수정이력에 변경 · 시험 결과 · 배포 여부를 남긴다. 맥 지시로 한 일은 Issue 댓글로 회신한다.

## 8. 다른 에이전트와의 인계

- Agent 07(다운로드 수신 정리)이 드라이브 재무 폴더로 옮긴 자료 → 맥 `com.cmbiopharm.finance-ingest`(erp `finance_drive_ingest.mjs`, 30분)가 ERP 재무 수신 창구(`/erp/ingest/finance`)로 보낸다(agent#30). 읽기 규칙은 화면과 같은 `finance_parse.js`.
- 재무 상시 규칙(agent#32, 2026-12-04 대표 지시) — 재무 기능을 고칠 때도 지킨다. ① 등록 안 된 통장 · 카드 파일은 파일 머리의 은행 · 계좌번호로 새 통장(`<은행> <용도>(<끝6>)`)을 자동 등록하고 '등록 안 됨'으로 멈추지 않는다. ② 계정은 완전 자동(규칙 → 같은 상대 과거 분류 → 맥 AI `finance_ai_classify.mjs`)으로 붙이고, 확신 낮은 줄만 후보 2~3개 버튼으로 묻는다(전체 계정 목록에서 고르게 하지 않음). 답 · 수정은 규칙으로 기억. 투자금은 신주청약증거금 + '확인 권장'. 자세한 것은 erp README 재무 절.
- Agent 02 · rnd 시뮬레이터 → 연구개발 탭 화면. 생성기 수정은 rnd에서 한다.

## 9. 금지 · 사람 판단

- 대표 승인 없는 운영 배포, D1 데이터 실제 삭제, 권한 확대(개인정보 열람), 비밀값 커밋, `main` 직접 푸시.
- 세금계산서 국세청 전송 · 유료 발행 API 연동 · 이카운트 전환은 대표 결정 사항.

## 10. 연구개발 '일자별 연구조사' 상시 규칙 (대표 지시 2026-12-04, agent#27)

다음 세션 · 다른 자동 작업도 이 구조를 그대로 따른다.

- 날짜별 연구조사 기록은 ERP **연구개발 > '일자별 연구조사' 탭(`/erp/rnd/daily`)에만** 쌓는다. 하위 메뉴 순서는 `현황판 | R&D 현황판 · 일자별 연구조사 · 논문 원문 확보 · 인허가 현황판 | CaPSim · CMBind`.
- R&D 현황판이나 다른 화면에 '어제 연구조사' · '어제 · 오늘 연구조사' 같은 별도 칸을 **다시 만들지 않는다**. 비슷한 요청이 오면 이 탭에 항목 · 원천을 더하는 방식으로 처리하고, 구조를 바꿔야 하면 대표에게 먼저 묻는다.
- 매일 항목: 맥 `com.cmbiopharm.rnd-daily`가 그날(KST) 연구 레포(rnd · hocl · whitlockite-paper, 모든 브랜치) 커밋과 바뀐 연구 md를 모아 Claude로 요약(한눈에 1~2줄 · 실험 · 조사 · 도구 · 저녁 · 이어서 할 것 + 근거 문서 GitHub 원문 링크)해 보낸다. 탭은 ERP D1을 바로 읽으므로 **그날 항목을 더하는 데 재배포는 필요 없다**. 화면 · API를 바꿀 때만 배포한다.
- 문헌감시 일일 수집 · 야간 문헌 · Elicit 정리 · 논문 자동 반영 · 논문 분석 카드 같은 연구조사 산출물은 연구 레포에 md로 커밋하면 그날 항목에 자동으로 들어온다. 새 원천을 붙이려면 ERP `rnd_daily/collect_rnd_daily.py`를 고치고 `bash rnd_daily/register_rnd_daily_mac.sh`로 다시 등록한다(맥 사본 `~/Library/Application Support/CMBIOPHARM/rnd-daily/bin/`).
- 소급: `python3 rnd_daily/collect_rnd_daily.py --since YYYY-MM-DD --force`. 기록 · 상태: `rnd-daily/run.log` · `last_run.json` · `sent.json`.
- 원본: ERP 저장소 `README.md` '일자별 연구조사' 절 · `AGENTS.md` 8항, 수집기 docstring · 프롬프트.

## 11. 연구개발 'R&D 현황판' 구조 상시 규칙 (대표 지시 2026-12-04, agent#35)

- **메인 = 핵심 연구주제 달성도.** R&D 현황판(`/erp/rnd/dashboard`) 첫 화면은 주제당 카드 하나(목표 대비 현재 최고 실측값 진행 막대 · 큰 숫자 · 실측 3점 이상이면 최근 추이 선그래프 · 다음 할 일)와 맨 위 요약 한 줄 "핵심 주제 n개 중 달성 a · 근접 b · 미달 c"다. 그 아래 기존 누적 수 칸 · 갱신 상태 · 차트는 그대로 둔다.
- **메인에 '논문 원문 확보' 영역(확보율 · 상태별 수 · 미확보 목록 · 원문 확보 요청 칸)을 다시 만들지 않는다 — 중제목 '논문 원문 확보' 탭과 중복.** 그 내용은 탭(`/erp/rnd/papers`, 생성기 `--part papers` 화면)에서만 본다.
- 생성: rnd `scripts/dashboard/build_dashboard.py --part main`(메인) · `--part papers`(논문 탭)을 ERP `build_rnd_pages.py`가 배포 때마다 돌린다. 메인에 원문 확보 영역이 섞여 오면 `build_rnd_pages.py`가 그 화면을 실패로 처리한다. Drive 단독본(`--part all`)은 탭이 없으므로 전부 싣는다.
- 주제 · 목표의 원본은 rnd `scripts/dashboard/core_topics.json`. 주제와 목표값은 rnd에 이미 있는 문서(설계서 · 계획서 · 과제 성과지표 · 고객 규격)에서만 옮기고 `target_source`에 경로를 적는다. 맥이 목표를 지어내지 않는다 — 문서에 없으면 `target: null`(화면 '목표 미정', 회색 점선 막대)로 두고 대표에게 묻는다.
- 현재값: 실측 기록(연구일지 · 배치 결과 md)은 같은 파일 `series`에 로트 · 날짜 · 근거 경로와 함께 더하고, CaPSim 사내 실측(`scripts/capsim/data/inhouse.json`)에 있는 지표는 `auto` 규칙으로 생성 때마다 자동으로 읽는다. 새 실측이 연구일지에 들어오면 그 주제 `series`에 한 줄을 더하는 것이 갱신 방법이다.
- 원본: ERP 저장소 `README.md` '연구개발 화면' 절 · `AGENTS.md` 9항, rnd `scripts/dashboard/README.md` '핵심 연구주제 달성도' 절.

## 12. 인사 '매일 업무일지' 요약 · 누적 · 올리기 (대표 지시 2026-12-04, agent#48)

- 화면: ERP 업무 · 인사 > 업무일지 > '누적 · 올리기'(`/erp/hr#acc`). 직원이 ERP에 쓰거나 끌어다 놓은 파일 · 예전처럼 Drive `공유 드라이브/CMBIOPHARM/업무일지/<이름>/`에 넣은 일일 보고서를 **날짜마다 요약**(한 줄 요지 · 한 일 3~6줄 · 문제 · 이슈 · 다음 할 일)해 사람별 누적 타임라인(월 단위 접기 · 최신 위)과 누적 요약(이번 달 · 전체 근무일 수, 주요 실험 · 배치 수, 반복 이슈)으로 보여 준다. 직원 원문은 지우지 않고 요약과 함께 둔다. 열람은 직원 본인 · 대표 전원.
- 정기 작업(맥): LaunchAgent `com.cmbiopharm.worklog-sync` **5분마다**(로그인 때 한 번) — ERP `worklog/worklog_sync.py` 사본(`~/Library/Application Support/CMBIOPHARM/worklog-sync/bin/`)을 `cmb-drive-runner` + `cmb-materialize` + rnd `.venv-data` 파이썬으로 실행.
  - 입력: ERP 수신 창구 `GET /erp/ingest/worklog?what=state`(올린 파일 · 요약 대기 날) · Drive 업무일지 폴더(읽기) · ERP에 쓴 일지.
  - 출력: 올린 파일 원본 → Drive 그 사람 폴더 `일일_업무보고서_YYMMDD_이름.확장자`(덮어쓰지 않음, 있으면 `_2`), 날짜별 원문 · 요약 → ERP D1(`wl_sources` · `wl_digest`). 요약은 맥 `claude -p`(도구 없음)로만 만들고 외부로 보내지 않는다. 숫자 · 로트 번호는 원문과 대조한다.
  - 기록: `worklog-sync/run.log` · `last_run.json`, launchd 출력 `~/Library/Logs/CMBIOPHARM/worklog-sync.launchd.log`. 토큰 `~/.cmb_erp_worklog_token.txt`(Worker 비밀값 `WORKLOG_TOKEN`, ERP `setup_worklog_ingest.py`).
  - 등록 · 점검 · 해제: ERP `bash worklog/register_worklog_sync_mac.sh [--check|--remove]`. ERP에 수신 창구가 배포되기 전에는 매번 '수신 창구 404'만 남기고 끝난다.
- ERP 직원 표에 없는 사람의 Drive 폴더는 건너뛴다(`last_run.json`의 `skipped`). 새 직원은 대표가 ERP 관리 → 직원에 등록하면 다음 실행부터 백필된다.
- 주간 정리 입력: agent `scripts/weekly_review/collect_week.py`(Agent 03 주간 정리 · Agent 04 초안)는 지난주 업무일지를 **ERP 업무일지(`what=export&full=1`)에서 먼저** 읽고, 못 읽거나 그 사람 기록이 없으면 Drive 원본으로 대신한다.
- 원본: ERP 저장소 `README.md` '매일 업무일지' 절.
