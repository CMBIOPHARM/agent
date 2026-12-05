#!/usr/bin/env bash
# Agent 03 · 04 — 주간 업무중점 초안.
# WEEKLY_OUTPUT=erp(2026-12-04 대표 지시, agent#46): 토 · 일 10:00에 차주 한 주 전체 초안(두 사람 합산 10개까지)을
#   ERP '주간 업무중점'(cmpguide.com/erp/hr/weekly, POST /erp/ingest/weekly)으로 보낸다. 드라이브 Word · 공유 드라이브 v0은 만들지 않는다.
#   ERP로 못 보내면(토큰 · 연결 · 거부) 사람별 Word 대체본을 대표 내 드라이브(DRAFT_DIR)에만 저장하고 실패로 알린다.
# WEEKLY_OUTPUT=drive(이전 방식): 사람별 주간 정리 v0 Word — 앞쪽 지난주 중점 대비 수행, 뒤쪽 차주 권장 업무.
# 사용: run_weekly_review.sh [--next-monday YYYY-MM-DD] [--mode shadow|live] [--only 이름(drive 방식만)]
# 원본 일지와 rnd 리포는 읽기만 한다. Git 커밋·푸시는 하지 않는다. 외부 전송은 ERP 수신 창구뿐이다.
set -uo pipefail

export PATH="${HOME}/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
export TZ="Asia/Seoul"
export GIT_TERMINAL_PROMPT=0

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
repo_dir="$(cd -- "${script_dir}/../.." && pwd)"
# 헤드리스 토큰 파일(~/.cmb_claude_oauth_token.txt)이 있으면 claude -p 가 로그인 키체인 대신 그 토큰을 쓴다.
# shellcheck source=../macos_runner/claude_token.sh
source "${repo_dir}/scripts/macos_runner/claude_token.sh" && cmb_load_claude_token
conf="${repo_dir}/config/daily_worklog.conf"
people="${repo_dir}/config/daily_worklog_people.tsv"
drive_root="${HOME}/Library/CloudStorage/GoogleDrive-jpark@cmbiopharm.com"
log_dir="${HOME}/Library/Logs/CMBIOPHARM"
log_file="${log_dir}/weekly-review.log"
state_dir="${HOME}/Library/Application Support/CMBIOPHARM/weekly-review"
lock_dir="${TMPDIR:-/tmp}/cmbiopharm-weekly-review.lock"

next_monday=""
mode_override=""
only=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --next-monday) next_monday="$2"; shift 2 ;;
    --mode) mode_override="$2"; shift 2 ;;
    --only) only="$2"; shift 2 ;;
    *) echo "알 수 없는 인자: $1" >&2; exit 64 ;;
  esac
done

mkdir -p "${log_dir}" "${state_dir}"
exec >>"${log_file}" 2>&1

stamp() { date '+%Y-%m-%d %H:%M:%S %Z'; }
log() { printf '[%s] %s\n' "$(stamp)" "$*"; }
notify() {
  /usr/bin/osascript -e "display notification \"$1\" with title \"Agent 03 주간 정리\"" >/dev/null 2>&1 || true
}
fail() {
  log "FAIL $*"
  notify "실패: $*"
  exit 1
}

if ! mkdir "${lock_dir}" 2>/dev/null; then
  log "SKIP 이전 실행이 아직 진행 중"
  exit 0
fi
trap 'rmdir "${lock_dir}" 2>/dev/null || true' EXIT

[[ -f "${conf}" ]] || fail "설정 파일 없음: ${conf}"
# shellcheck source=/dev/null
source "${conf}"
mode="${mode_override:-${MODE:-shadow}}"
[[ "${mode}" == "shadow" || "${mode}" == "live" ]] || fail "MODE 값 오류: ${mode}"
# 기본값: 오늘 이후 처음 오는 월요일(일요일 실행이면 내일)
next_monday="${next_monday:-$(/usr/bin/python3 -I -c 'import datetime as d; t=d.date.today(); print((t+d.timedelta(days=7-t.weekday())).isoformat())')}"
raw_dir="${drive_root}/${RAW_DIR}"
rnd_dir="${RND_DIR:-${CMBIOPHARM_RND_DIR:-$(cd -- "${repo_dir}/.." && pwd)/rnd}}"
model="${WEEKLY_MODEL:-claude-opus-5-5}"
kakao_dir="${KAKAO_DIR:+${drive_root}/${KAKAO_DIR}}"
output="${WEEKLY_OUTPUT:-drive}"
[[ "${output}" == "erp" || "${output}" == "drive" ]] || fail "WEEKLY_OUTPUT 값 오류: ${output}"

log "START 차주 ${next_monday} mode=${mode} output=${output} model=${model} repo=$(git -C "${repo_dir}" rev-parse --short HEAD 2>/dev/null || echo '?')"
[[ -d "${raw_dir}" ]] || fail "Drive 원본 폴더 없음(마운트 확인): ${raw_dir}"
git -C "${rnd_dir}" rev-parse --verify --quiet origin/main >/dev/null || fail "rnd 리포를 찾지 못함: ${rnd_dir}"
git -C "${rnd_dir}" fetch --quiet origin || log "WARN rnd fetch 실패. 로컬 origin/main 기준으로 진행"

run_dir="${state_dir}/runs/${next_monday}_$(date '+%m%d-%H%M%S')"
mkdir -p "${run_dir}"
if ! /usr/bin/python3 -I "${script_dir}/collect_week.py" --raw-dir "${raw_dir}" --people "${people}" \
    --rnd-dir "${rnd_dir}" --next-monday "${next_monday}" --out-dir "${run_dir}" --kakao-dir "${kakao_dir}" \
    --memo-dir "${drive_root}/${DRAFT_DIR}/${next_monday}주" \
    | while IFS= read -r line; do log "READ ${line}"; done; then
  fail "입력 추출 실패 (${run_dir})"
fi

# ---------- ERP 방식(agent#46): 한 주 전체 초안 하나 → ERP ----------
if [[ "${output}" == "erp" ]]; then
  prev_monday="$(/usr/bin/python3 -I -c 'import datetime as d,sys; print((d.date.fromisoformat(sys.argv[1])-d.timedelta(days=7)).isoformat())' "${next_monday}")"
  case "$(date +%u)" in 6) kind_label="토 10:00 차주 초안" ;; 7) kind_label="일 10:00 주간 요약 · 갱신" ;; *) kind_label="수동 실행" ;; esac
  erp="${script_dir}/erp_weekly.py"
  # E: ERP 지난주 승인본 + 코멘트(대외 반출 금지 — 이 실행 폴더와 모델 입력에만 쓴다)
  if ! erp_read="$(/usr/bin/python3 -I "${erp}" fetch --week "${prev_monday}" --out-md "${run_dir}/erp_prev.md" 2>&1)"; then
    log "WARN ERP 지난주 읽기 실패(${erp_read}) — 드라이브 완성본(A)으로 대신"
    printf '## E. ERP 지난주 업무중점\n(ERP에서 읽지 못함 — 아래 A의 드라이브 완성본을 지난주 기준으로 쓴다)\n' > "${run_dir}/erp_prev.md"
  else
    log "READ ${erp_read}"
  fi
  {
    cat "${script_dir}/prompt_weekly_erp.md"
    cat "${run_dir}/erp_prev.md"; echo
    [[ -s "${run_dir}/memo.md" ]] && { cat "${run_dir}/memo.md"; echo; }
    while IFS=$'\t' read -r name _rest; do
      [[ -z "${name}" || "${name}" == \#* ]] && continue
      [[ -s "${run_dir}/${name}.md" ]] && { cat "${run_dir}/${name}.md"; printf '\n\n---\n\n'; }
    done < "${people}"
  } > "${run_dir}/week.input.md"
  ok=1
  # rnd 리포 안에서 읽기 전용 도구만. 두 사람 합쳐 40분 제한.
  if ! (cd "${rnd_dir}" && /usr/bin/perl -e 'alarm shift; exec @ARGV' 2400 \
      claude -p --model "${model}" --tools Read Glob Grep --allowedTools Read Glob Grep \
      --strict-mcp-config --no-session-persistence --setting-sources "" \
      < "${run_dir}/week.input.md" > "${run_dir}/week.json" 2> "${run_dir}/week.err"); then
    log "FAIL 주간 초안 생성 실패: $(head -c 300 "${run_dir}/week.err" | tr '\n' ' ')"
    fail "차주 ${next_monday} 초안 생성 실패 (${run_dir})"
  fi
  post_args=(post --json "${run_dir}/week.json" --week "${next_monday}" --model "${model}" --save-payload "${run_dir}/payload.json"
             --note "${kind_label} · rnd $(git -C "${rnd_dir}" rev-parse --short origin/main 2>/dev/null || echo '?')")
  [[ "${mode}" == "live" ]] || post_args+=(--dry)
  if sent="$(/usr/bin/python3 -I "${erp}" "${post_args[@]}" 2>&1)"; then
    log "ERP ${sent}"
  else
    ok=0
    log "FAIL ERP 보내기 실패: ${sent}"
  fi
  if [[ "${ok}" == 0 && "${mode}" == "live" ]]; then
    # 대체본: 사람별 Word를 대표 내 드라이브에만(공유 드라이브에는 올리지 않음). 다음 실행이나 수동 재전송으로 ERP에 넣는다.
    dest_dir="${drive_root}/${DRAFT_DIR}/${next_monday}주"
    while IFS=$'\t' read -r name title _rest; do
      [[ -z "${name}" || "${name}" == \#* ]] && continue
      /usr/bin/python3 -I "${erp}" split --json "${run_dir}/week.json" --name "${name}" --out "${run_dir}/${name}.fallback.json" \
        && /usr/bin/python3 -I "${script_dir}/render_weekly_docx.py" --json "${run_dir}/${name}.fallback.json" --name "${name}" --title "${title}" \
             --next-monday "${next_monday}" --output "${run_dir}/${name}.fallback.docx" --label "ERP 전송 실패 대체본 · 대표 검토 전 · 배포 금지" >/dev/null \
        && final="$(/usr/bin/python3 -I "${repo_dir}/scripts/daily_worklog/publish_summary.py" --make-dir --markdown "${run_dir}/${name}.fallback.docx" \
             --dest-dir "${dest_dir}" --stem "${next_monday}주_주간정리_${name}" | tail -n 1)" && [[ -f "${final}" ]] \
        && log "SAVE [${name}] 대체본 ${final}" || log "FAIL [${name}] 대체본 저장 실패 (${run_dir})"
    done < "${people}"
    fail "차주 ${next_monday} ERP 전송 실패 — 대체본 내 드라이브. 재전송: python3 ${erp} post --json ${run_dir}/week.json --week ${next_monday}"
  fi
  [[ "${ok}" == 1 ]] || fail "차주 ${next_monday} ERP 전송 실패(shadow)"
  log "DONE 차주 ${next_monday} mode=${mode} output=erp"
  exit 0
fi

if [[ "${mode}" == "live" ]]; then
  [[ -d "${drive_root}/${DRAFT_DIR}" ]] || fail "v0 저장 위치 없음(마운트 확인): ${drive_root}/${DRAFT_DIR}"
  dest_dir="${drive_root}/${DRAFT_DIR}/${next_monday}주"
  # 대표 지시(2026-12-04): 메모 없이도 v0을 공유 드라이브 주간_업무중점/<주>/에 함께 올린다. v1 이상은 메모 규칙 그대로.
  share_dir="${drive_root}/${SHARE_DIR}/주간_업무중점/${next_monday}주"
  [[ -d "${drive_root}/${SHARE_DIR}" ]] || fail "공유 드라이브 위치 없음(마운트 확인): ${drive_root}/${SHARE_DIR}"
else
  dest_dir="${state_dir}/out/${next_monday}주"
fi

failures=0
while IFS=$'\t' read -r name title _rest; do
  [[ -z "${name}" || "${name}" == \#* ]] && continue
  [[ -n "${only}" && "${only}" != "${name}" ]] && continue
  [[ -s "${run_dir}/${name}.md" ]] || { log "FAIL [${name}] 입력 묶음 없음"; failures=$((failures + 1)); continue; }

  cat "${script_dir}/prompt_weekly.md" "${run_dir}/${name}.md" > "${run_dir}/${name}.input.md"
  # rnd 리포 안에서 읽기 전용 도구만 허용한다. 사람당 25분 제한.
  if ! (cd "${rnd_dir}" && /usr/bin/perl -e 'alarm shift; exec @ARGV' 1500 \
      claude -p --model "${model}" --tools Read Glob Grep --allowedTools Read Glob Grep \
      --strict-mcp-config --no-session-persistence --setting-sources "" \
      < "${run_dir}/${name}.input.md" > "${run_dir}/${name}.json" 2> "${run_dir}/${name}.err"); then
    log "FAIL [${name}] 정리 생성 실패: $(head -c 300 "${run_dir}/${name}.err" | tr '\n' ' ')"
    failures=$((failures + 1)); continue
  fi

  docx="${run_dir}/${name}.docx"
  if ! /usr/bin/python3 -I "${script_dir}/render_weekly_docx.py" --json "${run_dir}/${name}.json" \
      --name "${name}" --title "${title}" --next-monday "${next_monday}" --output "${docx}" >/dev/null; then
    log "FAIL [${name}] Word 변환 실패 (${run_dir}/${name}.json)"
    failures=$((failures + 1)); continue
  fi

  if ! final="$(/usr/bin/python3 -I "${repo_dir}/scripts/daily_worklog/publish_summary.py" --make-dir \
      --markdown "${docx}" --dest-dir "${dest_dir}" --stem "${next_monday}주_주간정리_${name}" | tail -n 1)" \
      || [[ ! -f "${final}" ]]; then
    log "FAIL [${name}] 저장 실패. 로컬 유지: ${docx}"
    failures=$((failures + 1)); continue
  fi
  log "SAVE [${name}] ${final}"

  if [[ "${mode}" == "live" ]]; then
    share_docx="${run_dir}/${name}.share.docx"
    if ! /usr/bin/python3 -I "${script_dir}/render_weekly_docx.py" --json "${run_dir}/${name}.json" \
        --name "${name}" --title "${title}" --next-monday "${next_monday}" --output "${share_docx}" \
        --label "v0 · 대표 검토 전 초안 · $(date '+%Y-%m-%d')" >/dev/null \
      || ! shared="$(/usr/bin/python3 -I "${repo_dir}/scripts/daily_worklog/publish_summary.py" --make-dir \
        --markdown "${share_docx}" --dest-dir "${share_dir}" --stem "${next_monday}주_주간정리_${name}" | tail -n 1)" \
      || [[ ! -f "${shared}" ]]; then
      log "FAIL [${name}] 공유 드라이브 v0 저장 실패. 내 드라이브 v0은 저장됨"
      failures=$((failures + 1)); continue
    fi
    log "SHARE [${name}] ${shared}"
  fi
done < "${people}"

if [[ "${failures}" -gt 0 ]]; then
  fail "차주 ${next_monday} 실패 ${failures}건 (${run_dir})"
fi
log "DONE 차주 ${next_monday} mode=${mode}"
