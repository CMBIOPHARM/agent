# Agent 07 — 다운로드 수신 정리 (재무 · R&D 자동 분류 → CaPSim 데이터 갱신 연결)

- 기록일: 2026-12-04
- 상태: **운영 중** (Windows 메인 PC 작업 스케줄러 15분 주기)
- 상위 규칙: 최상단 `AGENTS.md`(Agent 00). 이 문서는 그 규칙을 구체화하며 변경하지 않는다.
- 근거: 사용자 12-04 "다운로드에 들어가는 파일은 자동으로 정리를 해야한다. 분석 자료 같은 건 raw에 넣고 캡심이 등 다 연결이 자동으로 되고 러닝이 돼야", "통장이나 계산서 쪽이면 재무나 알엔디 쪽으로 알아서 정리가 돼야"

## 1. 목적과 책임 범위

Windows 메인 PC의 `다운로드` 폴더 맨 위에 새로 들어온 파일 · 폴더를 내용으로 분류해 기존 보관 폴더로 옮긴다.
분석 원자료가 `Analysis_Raw`에 들어가면 시뮬레이터 데이터 갱신(Agent 02 `sim_data_weekly.sh`)을 부른다.

| 분류 | 판정 근거 | 옮기는 곳 |
|---|---|---|
| 재무-통장내역 | 파일명 `거래내역` 또는 내용 `계좌번호`+`거래일/거래후 잔액` (xls · xlsx · csv) | 내 드라이브 `10. 통장내역/<계좌 폴더>/` — 계좌번호 숫자로 폴더를 찾고, 이름은 그 폴더 README 규칙 `YYMMDD_은행_끝6자리_용도_거래내역_시작-종료` |
| 재무-카드내역 | `법인이용내역` · `이용대금 상세내역` · 카드번호+승인 | `10. 통장내역/카드_<끝4자리>_법인/` |
| 재무-홈택스 | `NTS_eTaxInvoice` · `매입/매출 전자(세금)계산서 목록` | 내 드라이브 `08. 송금관리/<연도>/`, 이름 앞 `YYMMDD_홈택스_` |
| 재무-계산서·명세서 | 파일명 세금계산서 · 거래명세서, 또는 PDF 내용 전자세금계산서+승인번호 | `08. 송금관리/<연도>/` |
| 재무-구매증빙 | 견적서 · 발주서 · 사업자등록증 · 통장/계좌사본 | 내 드라이브 `07. 구매관리/_다운로드_수신함/<연-월>/` (과제별 증빙 폴더 배정은 사람) |
| R&D-분석원자료 | 파일명에 배치 ID(`261130A` 형식) 하나 + 장비 파일 확장자 | 공유 드라이브 KB `Analysis_Raw/<배치>/` (데이터 파일이면 폴더가 없을 때 새로 만듦) |
| R&D-분석원자료(기준 시료) | 파일명이 `[기준 시료] NEOBONE` 같은 폴더 이름과 맞음 | `Analysis_Raw/[기준 시료] …/` |
| R&D-외부분석결과 | `YYMMDD_CMBIOPHARM (…)` 세기원 결과 묶음 | `01. 세라믹 연구소/07.시험분석/KICET/결과/` |
| R&D-Elicit · 논문 · 연구일지 | `Elicit - ` / DOI·ISSN+초록 / `experiment note` | `Elicit_RAW/` · `Paper_RAW/_다운로드_수신함/` · KB `연구일지/` |
| 그 밖 | 확장자 | 다운로드 안의 `01_PDF` … `10_기타` (11-05 수동 정리와 같은 칸) |

책임 범위 밖: 과제별 증빙 폴더 배정, `RnD_Data_Master` 원장 기입, 연구일지 md 변환, Paper_RAW 주제 폴더 배정(Agent 05), 세기원 현황표(Agent 06).

## 2. 실행 조건과 주기

| 항목 | 값 |
|---|---|
| 정기 실행 | 작업 스케줄러 `CMB Downloads Intake`, 15분마다 → `run_intake_hidden.vbs` → `run_intake.ps1` |
| 등록 · 해제 | `powershell -ExecutionPolicy Bypass -File scripts/downloads_intake/register_task.ps1` (`-Remove`로 해제) |
| 수동 실행 | `python scripts/downloads_intake/intake.py --dry-run` (옮기지 않고 결과만), `--all`(방금 받은 것 포함), `--undo N`(마지막 N건 되돌림) |
| 대기 | 받은 지 20분(`min_age_minutes`) 안 된 파일, `.crdownload` 등 받는 중 파일, `_`로 시작하는 이름, 번호 폴더(`01_`…)는 건드리지 않는다 |
| 동시 실행 | 이름 있는 뮤텍스 `Global\CMB-downloads-intake` |
| 실행 위치 | `C:\Users\user\Desktop\agent`(이 저장소의 기본 클론, pull-only — 실행 때 깨끗하면 fast-forward만) |

수신 폴더(12-04 대표 지시로 2곳): `~/Downloads`, `~/Documents/카카오톡 받은 파일`(`rules.json` `inboxes`). 폴더마다 같은 규칙으로 분류하고, 종류별 칸(`01_PDF`…, 카카오톡 통화 녹음 txt는 `11_통화녹음`) · `_자동정리_기록.csv` · `_중복` 폴더는 그 수신 폴더 안에 따로 둔다. 카카오톡 쪽 되돌리기는 `--undo N --inbox "~/Documents/카카오톡 받은 파일"`.

Windows에서 도는 이유: 다운로드 · 카카오톡 폴더가 이 PC에만 있다. 최상단 `AGENTS.md`의 "새 정기 작업은 Mac" 원칙의 예외이며, Mac으로 옮길 수 없는 입력이라 Agent 00 판단으로 둔다.

## 3. 입력 자료

- `%USERPROFILE%\Downloads` 맨 위 항목(하위 폴더 안은 보지 않는다. 모르는 폴더는 그대로 둔다)
- 분류 규칙: `scripts/downloads_intake/rules.json` (목적지 · 확장자 · 대기 시간 · 시뮬레이터 연결 설정)
- 계좌 · 카드 폴더 목록: 내 드라이브 `10. 통장내역/` 폴더 이름(새 계좌는 폴더만 만들면 자동으로 맞춘다)

## 4. 출력과 저장 위치

| 산출물 | 위치 |
|---|---|
| 옮긴 파일 | 위 §1 표 |
| 이동 기록 | `다운로드/_자동정리_기록.csv` (일시 · 원래 이름 · 분류 · 상태 · 옮긴 곳 · 비고) |
| 이미 보관된 같은 내용 | 목적지(통장 · 카드는 `10. 통장내역` 전체)에 같은 해시 파일이 있으면 옮기지 않고 `다운로드/_중복(확인 후 삭제 가능)/`으로 |
| 실행 로그 | `%LOCALAPPDATA%\CMBIOPHARM\downloads-intake\intake-YYYY-MM.log` |
| 시뮬레이터 갱신 요청 · 결과 | 같은 폴더 `sim_pending.json`, `sim/`(Agent 02 보고서 · 실행 기록) |

Git에 올리는 것은 이 문서와 `scripts/downloads_intake/` 코드뿐이다. 파일 · 로그는 커밋하지 않는다.

## 5. 시뮬레이터 연결 (Agent 02)

1. 배치 폴더 · 기준 시료 폴더에 장비 데이터(`.xlsx .xls .txt .asc .tsv .csv`)가 새로 들어가면 `sim_pending.json`에 적는다.
2. `run_intake.ps1`이 60분에 한 번까지 `sim_refresh.sh`를 부르고, 이것이 rnd `scripts/sim_data_weekly.sh --now`를 실행한다(Windows용 python 대역을 만들어 넘긴다).
3. Agent 02가 원장 · `Analysis_Raw`에서 CaPSim `inhouse.json`, CMBind `batches.json` · `materials.json`을 다시 만들고 게이트 a~g · 회귀 검사를 한다.
4. `rules.json` `sim_hook.mode`: `dry-run`(검사 · 보고서만) → `no-push` → `live`(게이트 통과 시 rnd `main`에 자동 커밋 → CaPSim · CMBind가 새 실측을 앵커로 사용).
   - 12-04 10:40부터 **live** (대표 승인: NEOBONE ID 예외 · 기존 9배치 변경). 앞으로 기존 배치 값이 바뀌면 게이트 c가 다시 막고 보고서에 `[확인 필요]`가 붙는다 — 승인은 rnd `agents/logs/sim-data-weekly/approved_changes.json`.
   - `calibrate`(모델 계수 재적합)는 Agent 02와 같이 **제안만** 보고서에 싣는다. 적용은 대표 승인 뒤(R&D 순환 로직 6단계).

- 유출 검사 금칙어: 이 PC `~/.config/cmbiopharm/denylist.txt`(레포 밖, 고객명 = project `사업/영업/CRM/업체목록.md`의 고객 · ODM · 유통 · 잠재고객). 업체가 늘면 같이 적는다. `파마리서치`는 이미 커밋된 `inhouse.json` 상태 문구 2건에 들어 있어 주석 처리해 둠 — 원장 status 문구에서 빼면 주석을 푼다.
- 승인 파일 `approved_changes.json`(12-04 9배치)은 반영된 다음 실행부터 필요 없으므로 다음 주 정리 때 지운다(Agent 02 §9).
- 이관 메모: 12-04 대표 결정으로 정기 자동화는 맥 담당이고 Windows엔 이 정리 작업만 남긴다. 시뮬레이터 갱신 호출은 이 작업에 딸린 단계라 우선 Windows에서 돌리고, 맥 Agent 02(launchd)가 등록되면 `sim_hook.enabled`를 false로 돌려 맥으로 넘긴다.

## 6. 완료 기준과 검증

- `cd scripts/downloads_intake && python -m unittest discover -s tests` 통과(분류 · 중복 · 이름 충돌 · 대기 · dry-run · 되돌리기)
- 실제 실행 뒤 `_자동정리_기록.csv`에 `실패`가 없고, 옮긴 곳에 파일이 있다
- 다른 드라이브로 옮길 때는 복사 → SHA-256 대조 → 원본 제거. 대조가 틀리면 원본을 남기고 `실패`로 적는다

## 7. 로그 · 오류

- 실패 · 분류 오류는 기록 csv에 `실패`/`오류`로 남기고 원본은 다운로드에 그대로 둔다.
- Google Drive가 안 붙어 있으면 Drive행 파일은 옮기지 않고 `남김`으로 적는다(종류별 폴더행만 처리).

## 8. 인계

- **드라이브 → 맥이 ERP 반영**: 이 작업이 `10. 통장내역` · `08. 송금관리/<연도>`로 옮긴 통장 · 카드 · 홈택스 파일은 맥 `com.cmbiopharm.finance-ingest`(30분)가 읽어 ERP 재무(`/erp/ingest/finance`)에 넣는다. 이 작업(`intake.py`)은 고치지 않고 토큰도 두지 않는다(agent#30, erp `finance_drive_ingest.mjs`)
- Agent 02: 시뮬레이터 데이터 재생성 · 게이트 · 커밋(위 §5)
- Agent 05: `Paper_RAW/_다운로드_수신함/` 원문의 주제 폴더 반입
- Agent 06: `KICET/결과/`에 들어온 결과로 현황표 `결과수령` 갱신
- 배치 작업 세션: `Analysis_Raw/<배치>/` 새 파일의 원장 · 연구일지 반영
- 재무 담당 세션: `07. 구매관리/_다운로드_수신함/`의 과제별 증빙 배정, `10. 통장내역/_미분류/`의 새 계좌 폴더 신설

## 9. 금지 · 사람 판단

- 파일을 지우지 않는다. 덮어쓰지 않는다(이름이 같고 내용이 다르면 `_2`). 중복도 지우지 않고 `_중복` 폴더로만 옮긴다.
- 하위 폴더 안을 재정리하지 않는다. 다운로드의 번호 폴더(`01_PDF` …)를 다시 분류하지 않는다.
- 시뮬레이터 `live` 전환, 게이트 승인(`approved_changes.json`), `calibration.json` 적용은 사람이 결정한다.
- 분류 규칙에 고객명 · 단가 등 비공개 문자열을 넣지 않는다(규칙 파일은 GitHub에 올라간다).

## 실행 기록

| 일시 | 내용 |
|---|---|
| 2026-12-04 10:13 | 첫 정리 189건: 재무 이동 28 · 중복 23, R&D 이동 3 · 중복 9, 종류별 폴더 108 · 중복 5. `.xls` 30건은 내용 읽기 뒤 파일 핸들을 안 닫아 1차 실패 → 수정 후 재실행으로 전부 처리. 다운로드 맨 위 낱개 파일 0 |
| 2026-12-04 10:40 | Agent 02 dry-run이 게이트 b(NEOBONE) · c(기존 9배치)에서 차단 → 대표 승인, rnd `cd12888`로 반영, `sim_hook.mode` live 전환 |
| 2026-12-04 11:04 | 첫 live 갱신 성공: rnd `91d19b0` `data(sim): 주간 자동 갱신 2026-12-04 (배치 378→388, 신규 10)` — CaPSim `inhouse.json` · CMBind `batches.json` · `materials.json`. 중간 차단 2건 해결: denylist 없음(→ 로컬 `~/.config/cmbiopharm/denylist.txt` 작성, CRM 업체목록 기준), 커밋용 보고서에 `C:\` 경로(→ `sim_refresh.sh` POSIX 경로 변환) |
| 2026-12-04 10:20 | Data_Master `01_Current`에 있던 11-25 · 11-27 백업 2개를 `02_Archive`로 이동(Agent 02 ② "현재본 1개" 조건) |

## 수정이력

| 일시 | 작성 | 내용 |
|---|---|---|
| 2026-12-04 10:00 | 페 총괄(Claude Opus 5.5) | 신설 (사용자 12-04 지시). 분류기 · 테스트 18건 · 작업 스케줄러 등록기 · Agent 02 연결 |
| 2026-12-04 10:40 | 페 총괄(Claude Opus 5.5) | 대표 승인으로 시뮬레이터 연결 live 전환, 실행 기록 추가 |
| 2026-12-04 14:30 | 페 총괄(Claude Opus 5.5, 맥) | agent#30: 인계에 '드라이브 → 맥이 ERP 재무 반영' 추가 |
| 2026-12-04 15:20 | 페 총괄(Claude Opus 5.5) | 대표 지시: 카카오톡 받은 파일 폴더도 수신 폴더로 추가(`inboxes`), 통화 녹음 txt → `11_통화녹음`, `--inbox` 되돌리기, 테스트 21건 |
