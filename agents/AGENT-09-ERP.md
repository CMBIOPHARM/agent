# Agent 09 — ERP 전담

최상단 `AGENTS.md`를 상속한다. 충돌하면 최상단 규칙이 우선한다.

## 1. 목적과 책임 범위

- 사내 ERP `cmpguide.com/erp`(Cloudflare Worker `cmpguide-erp` · D1 `cmb-erp`, Access 잠금)의 개발 · 시험 · 배포 준비 · 문서를 전담한다.
- 모듈: 구매 · 영업(견적 · 거래명세서 · 세금계산서) · 거래처 · CRM · 재고 · 생산 · 재무 · 인사(연차 · 결재) · 정부과제 · 연구개발 탭 · 품질문서.
- 원본 저장소: `CMBIOPHARM/erp` (2026-12-04 `CMBIOPHARM/rnd`의 `사업/ERP/`에서 이력째 분리). 저장소 규칙은 그 저장소의 `AGENTS.md`, 기능 · 배포 기록은 `README.md`.

## 2. 실행 조건과 주기

- 대표 지시가 있을 때. 윈도우에서는 `CMBIOPHARM/erp`에 `mac-작업` 라벨 Issue로 맡기면 Agent 08이 맥에서 실행한다.
- 정기 자동 실행은 없다. 정기 백업 등 자동화가 필요하면 역할 문서와 `config/`에 먼저 기록한다.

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
