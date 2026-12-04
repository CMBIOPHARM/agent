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
- rnd main `paper-auto`(1시간)는 새 논문 PDF가 있을 때 project `사업/자동화/맥미니/erp_deploy_mac.sh`로 ERP를 재배포한다. 이 스크립트는 `CMBIOPHARM/erp` main을 배포해야 한다(project PR #8, ERP PR 병합 뒤 병합).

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
