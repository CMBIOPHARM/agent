# Agent 09 — ERP 전담

최상단 `AGENTS.md`를 상속한다. 충돌하면 최상단 규칙이 우선한다.

## 1. 목적과 책임 범위

- 사내 ERP `cmpguide.com/erp`(Cloudflare Worker `cmpguide-erp` · D1 `cmb-erp`, Access 잠금)의 개발 · 시험 · 배포 준비 · 문서를 전담한다.
- 모듈: 구매 · 영업(견적 · 거래명세서 · 세금계산서) · 거래처 · CRM · 재고 · 생산 · 재무 · 인사(연차 · 결재) · 정부과제 · 연구개발 탭 · 품질문서.
- 원본 저장소: `CMBIOPHARM/erp` (2026-12-04 `CMBIOPHARM/rnd`의 `사업/ERP/`에서 이력째 분리). 저장소 규칙은 그 저장소의 `AGENTS.md`, 기능 · 배포 기록은 `README.md`.

## 2. 실행 조건과 주기

- 대표 지시가 있을 때. 윈도우에서는 `CMBIOPHARM/erp`에 `mac-작업` 라벨 Issue로 맡기면 Agent 08이 맥에서 실행한다.
- ERP 코드 배포의 정기 자동 실행은 아래 주 1회 · 매일 02:30 연구개발 화면 재배포 외에는 없다. 정기 백업 등 자동화가 필요하면 역할 문서와 `config/`에 먼저 기록한다.
- 예외(데이터만 보냄, 배포 아님): 맥 LaunchAgent `com.cmbiopharm.rnd-daily`가 매일 20:40(그날) · 07:30(전날 보충)에 연구 레포 커밋 · 연구 md를 모아 '일자별 연구조사' 항목을 `POST /erp/ingest/rnd-daily`로 보낸다(아래 §10).
- 예외(주 1회 재배포, 대표 승인 2026-12-04 agent#38): 맥 LaunchAgent `com.cmbiopharm.rnd-weekly`가 **매주 월요일 08:30 KST**에 erp `rnd_weekly/run_rnd_weekly_mac.sh`를 돌린다 — rnd main 생성기 시험 → 핵심 연구주제 달성도를 그 주차로 rnd `scripts/dashboard/core_topics_weekly.json`에 기록(이 파일 하나만 커밋 · rnd main fast-forward 푸시) → project main `erp_deploy_mac.sh`로 ERP main 시험 전 묶음 통과 시에만 연구개발 화면 재생성 · 배포. 실패하면 배포하지 않고 agent 저장소에 '[자동 알림] ERP 연구개발 주간 재배포 실패' 이슈를 연다. 일별 재배포는 하지 않는다. 기록 `~/Library/Application Support/CMBIOPHARM/rnd-weekly/run.log` · `last_run.json`.
- 예외(매일 재배포, 대표 승인 2026-12-04 agent#42): 맥 LaunchAgent `com.cmbiopharm.rnd-daily-deploy`가 **매일 02:30 KST**에 같은 실행기를 `--daily`로 돌린다 — 02:00 야간 문헌 수집(rnd Agent 05 `com.cmbiopharm.lit-nightly`) 잠금이 풀리길 최대 50분 기다린 뒤, 주차 기록 · 커밋 없이 rnd main 최신으로 `erp_deploy_mac.sh`(ERP main 시험 전 묶음 통과 시만 배포). 실패 시 agent 이슈 '[자동 알림] ERP 연구개발 매일 재배포 실패'(아래 §14).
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

- 날짜별 연구조사 기록은 ERP **연구개발 > '일자별 연구조사' 탭(`/erp/rnd/daily`)에만** 쌓는다. 하위 메뉴 순서는 `현황판 | R&D 현황판 · 일자별 연구조사 · 논문 원문 확보 · 보유 논문 · 분석 데이터 · 인허가 현황판 | CaPSim · CMBind`(보유 논문 · 분석 데이터는 agent#40, §12).
- R&D 현황판이나 다른 화면에 '어제 연구조사' · '어제 · 오늘 연구조사' 같은 별도 칸을 **다시 만들지 않는다**. 비슷한 요청이 오면 이 탭에 항목 · 원천을 더하는 방식으로 처리하고, 구조를 바꿔야 하면 대표에게 먼저 묻는다.
- 매일 항목: 맥 `com.cmbiopharm.rnd-daily`가 그날(KST) 연구 레포(rnd · hocl · whitlockite-paper, 모든 브랜치) 커밋과 바뀐 연구 md를 모아 Claude로 요약(한눈에 1~2줄 · 실험 · 조사 · 도구 · 저녁 · 이어서 할 것 + 근거 문서 GitHub 원문 링크)해 보낸다. 탭은 ERP D1을 바로 읽으므로 **그날 항목을 더하는 데 재배포는 필요 없다**. 화면 · API를 바꿀 때만 배포한다.
- 문헌감시 일일 수집 · 야간 문헌 · Elicit 정리 · 논문 자동 반영 · 논문 분석 카드 같은 연구조사 산출물은 연구 레포에 md로 커밋하면 그날 항목에 자동으로 들어온다. 새 원천을 붙이려면 ERP `rnd_daily/collect_rnd_daily.py`를 고치고 `bash rnd_daily/register_rnd_daily_mac.sh`로 다시 등록한다(맥 사본 `~/Library/Application Support/CMBIOPHARM/rnd-daily/bin/`).
- 소급: `python3 rnd_daily/collect_rnd_daily.py --since YYYY-MM-DD --force`. 기록 · 상태: `rnd-daily/run.log` · `last_run.json` · `sent.json`.
- 원본: ERP 저장소 `README.md` '일자별 연구조사' 절 · `AGENTS.md` 8항, 수집기 docstring · 프롬프트.

## 11. 연구개발 'R&D 현황판' 구조 상시 규칙 (대표 지시 2026-12-04, agent#35)

- **메인 = 핵심 연구주제 달성도.** R&D 현황판(`/erp/rnd/dashboard`) 첫 화면은 주제당 카드 하나(목표 대비 현재 최고 실측값 진행 막대 · 큰 숫자 · 실측 3점 이상이면 최근 추이 선그래프 · 다음 할 일)와 맨 위 요약 한 줄 "핵심 주제 n개 중 달성 a · 근접 b · 미달 c"다. 그 아래 기존 누적 수 칸 · 갱신 상태 · 차트는 그대로 둔다.
- **달성도는 주차별로 관리한다**(대표 지시 2026-12-04, agent#38). 위 주 1회 작업이 갱신마다 그 주차(ISO, 예 2026-W50)로 주제별 달성도를 저장하고, 카드에 최근 10주(8~12주 범위) 주차별 달성도 막대, 맨 위 요약 줄에 평균 달성도 · '지난주 대비 ±n%p'를 보인다. 기록 전 지난 주는 실측 날짜로 재구성해 옅게 그린다. `core_topics_weekly.json`은 손으로 고치지 않는다.
- 판정 규칙(대표 답 2026-12-04, agent#38): 주제는 **7개**(KIMS β-TCP 분말은 고객 납품 건이라 넣지 않는다). 지표가 둘인 주제(필러 pH: 24 h 용출 pH · 건조분 10 wt% pH)는 **둘 다 만족해야 '달성'**. 단계형 주제(골이식 과립 '공정 픽스', 토끼 골형성률은 참고 · 결과 대기 · 집계 제외)는 판정 단계 도달 = 달성이고 미래 일정('2027.02 공정 고정' 등)을 쓰지 않는다. 1차 · 최종 2단계 목표는 1차로 판정하고 최종은 눈금만(분산액 SCCS 95.8 %). 레진 충진은 메스실린더 탭 밀도로 판정하고 5 mL 칼럼 목표를 옮겨 쓰지 않는다.
- **메인에 '논문 원문 확보' 영역(확보율 · 상태별 수 · 미확보 목록 · 원문 확보 요청 칸)을 다시 만들지 않는다 — 중제목 '논문 원문 확보' 탭과 중복.** 그 내용은 탭(`/erp/rnd/papers`, 생성기 `--part papers` 화면)에서만 본다.
- 생성: rnd `scripts/dashboard/build_dashboard.py --part main`(메인) · `--part papers`(논문 탭)을 ERP `build_rnd_pages.py`가 배포 때마다 돌린다. 메인에 원문 확보 영역이 섞여 오면 `build_rnd_pages.py`가 그 화면을 실패로 처리한다. Drive 단독본(`--part all`)은 탭이 없으므로 전부 싣는다.
- 주제 · 목표의 원본은 rnd `scripts/dashboard/core_topics.json`. 주제와 목표값은 rnd에 이미 있는 문서(설계서 · 계획서 · 과제 성과지표 · 고객 규격)에서만 옮기고 `target_source`에 경로를 적는다. 맥이 목표를 지어내지 않는다 — 문서에 없으면 `target: null`(화면 '목표 미정', 회색 점선 막대)로 두고 대표에게 묻는다.
- 현재값: 실측 기록(연구일지 · 배치 결과 md)은 같은 파일 `series`에 로트 · 날짜 · 근거 경로와 함께 더하고, CaPSim 사내 실측(`scripts/capsim/data/inhouse.json`)에 있는 지표는 `auto` 규칙으로 생성 때마다 자동으로 읽는다. 새 실측이 연구일지에 들어오면 그 주제 `series`에 한 줄을 더하는 것이 갱신 방법이다.
- 원본: ERP 저장소 `README.md` '연구개발 화면' 절 · `AGENTS.md` 9항, rnd `scripts/dashboard/README.md` '핵심 연구주제 달성도' 절.

## 12. 연구개발 '보유 논문 · 분석 데이터' 화면 구성 상시 규칙 (대표 지시 2026-12-04, agent#40)

- **'논문 원문 확보' 바로 옆 중제목 '보유 논문 · 분석 데이터'(`/erp/rnd/library`)** = ① 요약 칸(보유 n편 · 분석 완료(카드) · 데이터 추출 편/점 · CaPSim 모델에 쓰인 점 · 분석 대기 · 읽기 실패 사유) ② 깔때기(보유 → 읽힘 → 분석 카드 → 수치 추출 → CaPSim 반영) ③ 보유 논문 표(검색 · 필터 · 정렬, 제목 → Drive 원문, 카드 보기) ④ 물성별 산포도(문헌 자동 · 손확인 · 사내 실측 · CaPSim 곡선, 점 → 원문 문장 · 논문 링크) ⑤ 물성별 · 주제별 막대 + 다음 우선순위. 미확보 목록 · 원문 올리기는 '논문 원문 확보' 탭에만 두고, 보유 논문 현황을 R&D 현황판 메인이나 원문 확보 탭에 따로 다시 만들지 않는다.
- 자동 갱신: rnd paper-auto(맥 `com.cmbiopharm.paper-auto`, 1시간)가 `scripts/paper_auto/paper_library.py`로 rnd main `논문/paper_library.json`을 만들고 **바뀐 때만** 커밋 → 기존 `erp_deploy_mac.sh` 재배포. 새 정기 작업을 따로 만들지 않는다.
- 유출 검사 필수: 목록 파일에 사내 실측(배치 ID) · 고객사명(denylist) · 사내 유통 문구 · 이메일 · 기기 경로가 있으면 이름을 가리거나 쓰지 않는다(fail-closed). 사내 실측 점은 화면에서만 (x, y)로 겹치고 배치 번호는 넣지 않는다.
- 화면 생성기는 rnd `scripts/dashboard/build_paper_library_page.py`(ERP `build_rnd_pages.py`의 `library`)에서 고친다. 원본: ERP `AGENTS.md` 10항 · `README.md` 연구개발 화면 절, rnd `scripts/paper_auto/README.md` '보유 논문' 절.
- 숫자가 0인 논문을 줄이는 2단계(표 · 그림 · 본문을 Claude로 읽는 보조 추출)는 대표 결정 전에는 만들지 않는다.

## 13. 연구개발 '근거 찾기' · 근거 DB 상시 규칙 (대표 지시 · 확정 2026-12-04, agent#41)

- **연구 판단 · DOE · 대외 자료 작성 전에 근거 DB를 먼저 조회한다.** 근거 DB = rnd `data/evidence/`(논문 카드 · 수치 근거, 형식 · 규칙은 rnd `data/evidence/README.md`). 조회는 ERP 연구개발 **'근거 찾기'**(`/erp/rnd/evidence`, 하위 메뉴 '인허가 현황판' 다음) 또는 rnd `python scripts/evidence/ask_evidence.py "질문"`.
- 공정설계서 · DOE 초안을 만들면 저장 직후 rnd `python scripts/evidence/doe_recommend.py "목표 질문" --attach 초안.md`로 **문헌 근거 추천 조건표**(문헌상 잘 된 조건 범위 · 근거 상위 5개 · 같은 속성 사내 실측)를 붙인다. ERP '근거 찾기' 창의 **'DOE 추천'** 버튼도 같은 표를 만든다.
- 답 형식은 rnd CLAUDE.md 세 구분: **[문헌]** 논문 · DOI · 원문 문장 · 쪽 / **[우리 데이터]** rnd 실측 경로 · 로트 / **[AI 추론]** 확신도(높음 · 중간 · 낮음). 문헌값은 사내 실측보다 낮은 신뢰, 사내 실측과 부딪히면 '충돌'로 표시한다. 답의 [문헌] · [우리 데이터] 줄은 근거 DB · 연구 기록에 실제로 있는 id만 남긴다(지어낸 근거는 버림).
- 처리: 화면이 질문을 D1 `evidence_questions`에 저장 → 맥 LaunchAgent **`com.cmbiopharm.evidence-ask`**(2분마다, erp `evidence_ask/answer_evidence_mac.py`)가 `/erp/ingest/evidence`로 가져가 rnd 기본 클론의 `ask_evidence.py`(claude -p, 도구 · MCP 없음)로 답을 만들어 돌려준다. 3번 실패하면 화면에 '실패'. 기록 `~/Library/Application Support/CMBIOPHARM/evidence-ask/`. 등록은 ERP 배포 뒤 `bash evidence_ask/register_evidence_ask_mac.sh --check` → 등록.
- 근거 DB는 배포 때 Worker에 고정된다(`build_rnd_pages.py` → `_rnd/evidence.json`). rnd paper-auto(4-3 단계)가 근거 DB를 바꾸면 그 파일만 커밋하고 ERP를 다시 배포한다. 같은 실행에서 CMBind 레진 문헌 수치(`evidence_feed`)도 공급하며, 사내 실측 재현이 0.3 %p 넘게 나빠지거나 unittest가 깨지면 되돌린다.
- **사내 전용 — 외부 반출 금지**(제알바 등 포함). 근거 DB · 답에는 사내 실측 · 고객명 · 공정 조건이 있다. ERP Access 밖으로 내보내는 API · 링크 · 내보내기를 만들지 않는다. 대외 자료(제품 규격 · 인허가 · 투자자)에는 rnd `data/evidence/public_refs/<주제>.md`(DOI가 있는 공개 문헌만, 유출 검사 통과)만 쓴다.
- 경쟁 제품 · 기술 비교(rnd `data/evidence/competitors.md`): 해외 · 국내 제품 대비 우리 칸은 **'재현 수준 · 같은 급 · 비교 시험 전'**만 쓴다. **'더 좋다 · 우수 · 능가 · best' 류 금지**, 줄마다 출처.
- 2단계(Claude 표 · 그림 · 스캔 추출)와 3단계(결정 기록)는 설계만 되어 있다(rnd `data/evidence/설계_2-3단계.md`). 실행 · 결제 · ERP 새 표는 대표 결정 뒤.
- 원본: ERP `README.md` '근거 찾기' 절 · `AGENTS.md` 11항(agent#42 병합 뒤 번호, 그 전엔 10항), rnd `data/evidence/README.md` · `AGENTS.md` '근거 DB' 절.

## 14. '논문 원문 확보' 탭 — 미확보 목록 매일 갱신 · '구할 수 없음' 수동 체크 상시 규칙 (대표 승인 · 정정 2026-12-04, agent#42)

- **목록 원본 = rnd `연구/문헌감시/논문목록.json`**. 맥 rnd Agent 05 야간 문헌 수집(`com.cmbiopharm.lit-nightly`, 매일 02:00 KST: 세부 주제 자동 확장 · PubMed/Crossref/Semantic Scholar 수집(외부 요청 하루 300) · **원문확보(2026-12-06: 미요청 논문마다 그날 무료본 탐색 → 무료본은 자동 확보, 유료는 요청목록 '요청')** · 원문 상태 갱신)이 정해진 산출물만 rnd main에 커밋하고, `com.cmbiopharm.rnd-daily-deploy`(02:30)가 화면을 다시 배포한다. 탭 맨 위 줄 "목록 갱신: 매일 02:00 · 마지막 갱신 · 오늘 새로 추가 n편 · 이번 주 자동 추가 주제". 요청목록 xlsx · 문헌 대장 경로는 `논문목록.json`이 없을 때만 쓰는 대체 경로다.
- **'구할 수 없음'은 사람이 체크할 때만 바뀐다.** 미확보 목록 줄마다 버튼 → 사유(유료 · 구독 없음 / 요청 실패 / 서지 불명 / 학위논문 · 비공개 / 기타 + 메모, 빈칸 허용) → ERP D1 `paper_unavailable`(누가 · 언제, 해제해도 행은 남김). 연구개발 화면에 들어오는 회사 계정이면 누구나 체크 · 해제. 요청목록 시트의 '구할수없음 · 보류' 표기도 같은 취급.
- 체크한 논문은 미확보 상위 20건 · 야간 원문확보 대상 · 확보율 분모에서 빠지고, 화면의 접힌 '구할 수 없음 n편'(체크한 날 · 사유)에서 되돌린다. 야간 수집이 D1을 읽어(`erp_sync.py`, 이메일 · 메모는 rnd에 안 남김) `논문목록.json` 상태에 반영한다.
- **자동으로 '구할 수 없음'을 정하지 않는다.** 자동은 회색 '받기 어려울 수 있음'(DOI 없음) 힌트만(요청 후 경과 힌트는 2026-12-06 없앰). PDF가 들어오면(화면 올리기 · Paper_RAW) 체크돼 있어도 자동으로 '확보'. 대체(무료 전문 리뷰) 추천은 체크된 논문에만.
- 확보율 분모 = 출처 · 요청 논문 중 구할 수 없음이 아닌 것. 자동 수집 미요청은 분모 밖 "자동 수집 미요청 n편(다음 야간 원문확보 대상)"으로 따로 보인다(보통 0 — 그날 확보 또는 요청으로 넘어감).
- 원본: ERP `AGENTS.md` 12항 · `README.md` '구할 수 없음 체크 · 매일 갱신' 절, rnd `agents/AGENT-05-문헌특허수집.md` §10 · `scripts/dashboard/README.md` 집계 규칙.

## 15. '논문 원문 확보' 탭 — 요청목록 원천 · 요청 칸 · 자동 추적 상시 규칙 (대표 지시 2026-12-04, agent#53)

- **요청목록 원천 = rnd `논문/원문확보/원문확보_요청목록.json` 하나**(요청ID `R0001…`; 옛 Drive xlsx R0001–R0043 + 옛 레포 OR 목록 23건 → R0044–R0066 이관, Drive xlsx는 이관 때 사본으로 동결). 읽기 · 쓰기는 rnd `scripts/paper_request/request_ledger.py`로만 하고 사람이 손으로 고치지 않는다.
- **추가하는 곳**: ① 모든 에이전트가 대화 중 원문이 필요한 문헌을 찾으면 rnd `scripts/paper_request_add.py`(표준 라이브러리, 윈도우 · 맥, DOI 중복 건너뜀, 그 파일 하나만 rnd main 커밋) ② 맥 대화 기록 수집기 `scripts/paper_request/collect_conversations.py`(LaunchAgent `com.cmbiopharm.paper-request-collect` 1시간 — 윈도우 PC 대화 기록 저장소 `CMBIOPHARM/agent-conversations`를 pull 해 처리 커밋 뒤 새 답변만, `claude -p` 판정 + Crossref 확인, `요청 문서` = '대화: 세션 · 날짜'. 윈도우 쪽 수집기는 두지 않는다) ③ Agent 05 매일 원문확보(2026-12-06, 금요일 주 20편 묶음 대신 — 야간 수집이 찾은 논문을 그날 무료본이면 '확보', 아니면 '요청'으로 등록).
- **대화 수집기는 [웹 문헌]만 · 드라이브 보유분 제외**(대표 지시 2026-12-05, agent#57): 답변에 `[보유 문헌]` · `[웹 문헌]` 칸이 있으면 `[웹 문헌]` 칸만 후보로 삼고 `[보유 문헌]` 칸은 건너뛴다. 칸 구분이 없는 옛 답변(12-05 전)은 예전대로 보되 아래 대조를 거치고, 12-05 뒤 칸 없는 답변(작업 보고 등)은 보지 않는다. 추가 전에 판정 전 · 서지 확인 뒤 두 번 **보유**(Paper_RAW 보유 논문 목록 `논문/paper_library.json` · 분석 카드 · 논문목록 확보분) · **이미 요청**(요청목록 원천, 상태 무관) · **Elicit**(내보낸 파일이 있으면)과 대조해 하나라도 걸리면 넣지 않는다(키: DOI 정규화 우선, 없으면 정규화 제목 · 첫 저자 + 연도). 걸러진 수는 사유별(보유 · 이미 요청 · 판정 탈락)로 수집기 로그에 남기며, ERP '논문 원문 확보'에는 새로 추가된 것만 '요청'으로 뜬다.
- **비공개 보호**: 밖으로 나가는 것은 서지 + '찾을 데이터' 한 줄뿐. 대화 원문 · 사내 수치 · 배치 ID · 단가 · 고객사명(denylist)이 섞이면 기록하지 않는다. 대화 원문은 레포 · 이슈 · 로그에 남기지 않는다.
- **추적**: 맥 paper-auto(1시간)가 PDF가 들어온 요청 → 확보, 분석 카드가 생긴 것 → 반영완료로 바꾸고, '요청' 중 오픈액세스 PDF는 한 번에 5편까지 다시 찾아 받는다(처음 탐색은 야간 원문확보, 탐색처 · 약관 · 하루 상한은 rnd `scripts/paper_request/oa_fetch.py`: Unpaywall · OpenAlex · Europe PMC · PMC · CORE, robots 준수 · 막힌 사이트 우회 안 함 · 하루 받기 60 · 사이트별 간격). 원천이 바뀌면 다음 실행이 ERP를 다시 배포한다(재배포 지문에 요청목록 포함).
- **화면**(2026-12-06 대표 지시): 맨 왼쪽 **목록 등록일**(확보 목록에 처음 올라온 날 = 논문목록 처음 본 날 · 요청일 중 이른 날, 모르면 '—', 기본 최신순 · 칸 제목으로 오래된 순), 우선 · 요청 문서 · 찾을 데이터, **원문 받기 버튼(DOI · 출판사 · 무료본, DOI 없으면 제목 검색)**, 상태 거르기. 기한 · 경과 표시('14일 넘은 요청')는 없앴다. 사람은 '요청' 줄을 버튼으로 받아 PDF만 올린다. 원문 요청 메일은 없다(Apps Script 메일 끔). 요청을 ERP D1에 따로 적재하거나 xlsx · 시트를 다시 원천으로 만들지 않는다.
- 원본: ERP `AGENTS.md` 13항 · `README.md` '요청목록 원천' 절, rnd `scripts/paper_request/README.md`.

## 16. 인사 '매일 업무일지' 요약 · 누적 · 올리기 (대표 지시 2026-12-04, agent#48)

- 화면: ERP 업무 · 인사 > 업무일지 > '누적 · 올리기'(`/erp/hr#acc`). 직원이 ERP에 쓰거나 끌어다 놓은 파일 · 예전처럼 Drive `공유 드라이브/CMBIOPHARM/업무일지/<이름>/`에 넣은 일일 보고서를 **날짜마다 요약**(한 줄 요지 · 한 일 3~6줄 · 문제 · 이슈 · 다음 할 일)해 사람별 누적 타임라인(월 단위 접기 · 최신 위)과 누적 요약(이번 달 · 전체 근무일 수, 주요 실험 · 배치 수, 반복 이슈)으로 보여 준다. 직원 원문은 지우지 않고 요약과 함께 둔다. 열람은 직원 본인 · 대표 전원.
- 정기 작업(맥): LaunchAgent `com.cmbiopharm.worklog-sync` **5분마다**(로그인 때 한 번) — ERP `worklog/worklog_sync.py` 사본(`~/Library/Application Support/CMBIOPHARM/worklog-sync/bin/`)을 `cmb-drive-runner` + `cmb-materialize` + rnd `.venv-data` 파이썬으로 실행.
  - 입력: ERP 수신 창구 `GET /erp/ingest/worklog?what=state`(올린 파일 · 요약 대기 날) · Drive 업무일지 폴더(읽기) · ERP에 쓴 일지.
  - 출력: 올린 파일 원본 → Drive 그 사람 폴더 `일일_업무보고서_YYMMDD_이름.확장자`(덮어쓰지 않음, 있으면 `_2`), 날짜별 원문 · 요약 → ERP D1(`wl_sources` · `wl_digest`). 요약은 맥 `claude -p`(도구 없음)로만 만들고 외부로 보내지 않는다. 숫자 · 로트 번호는 원문과 대조한다.
  - 기록: `worklog-sync/run.log` · `last_run.json`, launchd 출력 `~/Library/Logs/CMBIOPHARM/worklog-sync.launchd.log`. 토큰 `~/.cmb_erp_worklog_token.txt`(Worker 비밀값 `WORKLOG_TOKEN`, ERP `setup_worklog_ingest.py`).
  - 등록 · 점검 · 해제: ERP `bash worklog/register_worklog_sync_mac.sh [--check|--remove]`. ERP에 수신 창구가 배포되기 전에는 매번 '수신 창구 404'만 남기고 끝난다.
- ERP 직원 표에 없는 사람의 Drive 폴더는 건너뛴다(`last_run.json`의 `skipped`). 새 직원은 대표가 ERP 관리 → 직원에 등록하면 다음 실행부터 백필된다.
- 주간 정리 입력: agent `scripts/weekly_review/collect_week.py`(Agent 03 주간 정리 · Agent 04 초안)는 지난주 업무일지를 **ERP 업무일지(`what=export&full=1`)에서 먼저** 읽고, 못 읽거나 그 사람 기록이 없으면 Drive 원본으로 대신한다.
- 원본: ERP 저장소 `README.md` '매일 업무일지' 절.
