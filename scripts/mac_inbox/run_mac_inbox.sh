#!/usr/bin/env bash
# Agent 08 맥 지시 수신.
# 윈도우 Orca가 `mac-작업` 라벨로 만든 GitHub Issue를 찾아,
# 맥 Orca에 Issue 전용 작업공간을 만들고 그 안에서 Claude를 실행한다.
# 이 스크립트는 커밋·푸시·병합을 하지 않는다. 작업과 PR은 작업공간의 Claude가 맡는다.
#
# 사용: run_mac_inbox.sh [--dry-run]
set -uo pipefail

export PATH="/Applications/Orca.app/Contents/Resources/bin:${HOME}/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
export GIT_TERMINAL_PROMPT=0
export GH_PROMPT_DISABLED=1

dry_run=0
[[ "${1:-}" == "--dry-run" ]] && dry_run=1

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
control_repo="$(cd -- "${script_dir}/../.." && pwd)"
orca_root="${CMBIOPHARM_ORCA_ROOT:-${HOME}/orca}"
registry="${control_repo}/config/mac_inbox.tsv"
conf="${control_repo}/config/mac_inbox.conf"
prompt_template="${script_dir}/prompt.md"
claude_wrapper="${control_repo}/scripts/macos_runner/cmb-claude"
state_dir="${orca_root}/state/mac-inbox"
log_dir="${HOME}/Library/Logs/CMBIOPHARM"
log_file="${log_dir}/mac-inbox.log"
lock_dir="${TMPDIR:-/tmp}/cmbiopharm-mac-inbox.lock"

LABEL_TODO="mac-작업"
LABEL_ACTIVE="mac-진행중"
LABEL_DONE="mac-완료"
LABEL_FAIL="mac-실패"
LABEL_ASK="mac-확인필요"
LABEL_HOLD="mac-보류"

MAC_INBOX_ALLOWED_AUTHORS="CMBIOPHARM"
MAC_INBOX_MAX_ACTIVE=2
MAC_INBOX_MAX_NEW_PER_RUN=1
MAC_INBOX_MAX_ATTEMPTS=3
# shellcheck source=/dev/null
[[ -f "${conf}" ]] && source "${conf}"

mkdir -p "${log_dir}" "${state_dir}"
if [[ "${dry_run}" -eq 0 ]]; then
  if [[ -f "${log_file}" ]] && [[ "$(stat -f%z "${log_file}" 2>/dev/null || echo 0)" -gt 1048576 ]]; then
    tail -n 2000 "${log_file}" > "${log_file}.tmp" && mv "${log_file}.tmp" "${log_file}"
  fi
  exec >>"${log_file}" 2>&1
fi

stamp() { date '+%Y-%m-%d %H:%M:%S %Z'; }
log() { printf '[%s] %s\n' "$(stamp)" "$*"; }

if ! mkdir "${lock_dir}" 2>/dev/null; then
  # 비정상 종료로 남은 잠금은 30분 뒤 정리한다.
  if [[ -n "$(find "${lock_dir}" -maxdepth 0 -mmin +30 2>/dev/null)" ]]; then
    rmdir "${lock_dir}" 2>/dev/null; mkdir "${lock_dir}" 2>/dev/null || exit 0
  else
    exit 0
  fi
fi
trap 'rmdir "${lock_dir}" 2>/dev/null || true' EXIT

for tool in gh jq orca claude git; do
  if ! command -v "${tool}" >/dev/null 2>&1; then
    log "FAIL 필요한 명령 없음: ${tool}"
    exit 1
  fi
done
[[ -f "${registry}" ]] || { log "FAIL 등록부 없음: ${registry}"; exit 1; }
[[ -f "${prompt_template}" ]] || { log "FAIL 프롬프트 없음: ${prompt_template}"; exit 1; }
[[ -x "${claude_wrapper}" ]] || { log "FAIL claude 래퍼 없음·실행 불가: ${claude_wrapper}"; exit 1; }

if ! orca status 2>/dev/null | grep -q '^runtimeReachable: true'; then
  log "SKIP Orca 실행 환경에 연결할 수 없음(앱이 꺼져 있음?). 다음 점검에서 다시 시도"
  exit 0
fi

is_allowed_author() {
  local who="$1" a
  for a in ${MAC_INBOX_ALLOWED_AUTHORS}; do
    [[ "${who}" == "${a}" ]] && return 0
  done
  return 1
}

render_prompt() { # repo number title mode
  local text
  text="$(cat "${prompt_template}")"
  text="${text//\{\{REPO\}\}/$1}"
  text="${text//\{\{NUMBER\}\}/$2}"
  text="${text//\{\{TITLE\}\}/$3}"
  text="${text//\{\{MODE\}\}/$4}"
  printf '%s' "${text}"
}

short_title() { # 사이드바에 들어갈 만큼 자른다
  local t="$1"
  if (( ${#t} > 14 )); then t="${t:0:14}…"; fi
  printf '%s' "${t}"
}

gh_issue() { # 실행 모드에서만 Issue를 바꾼다
  if [[ "${dry_run}" -eq 1 ]]; then
    log "DRY gh issue $*"
    return 0
  fi
  gh issue "$@" >/dev/null
}

# 1) 진행 중 개수 집계
active_total=0
while IFS=$'\t' read -r repo rel extra; do
  [[ -z "${repo}" || "${repo}" == \#* ]] && continue
  n="$(gh issue list -R "${repo}" --label "${LABEL_ACTIVE}" --state open --json number --jq 'length' 2>/dev/null || echo 0)"
  active_total=$((active_total + n))
done < "${registry}"

new_total=0

# 2) 저장소별 새 지시 접수
while IFS=$'\t' read -r repo rel extra; do
  [[ -z "${repo}" || "${repo}" == \#* ]] && continue
  if [[ -z "${rel}" || -n "${extra:-}" || "${rel}" == /* || "${rel}" == *'..'* ]]; then
    log "FAIL [${repo}] 등록 경로가 안전하지 않음: ${rel:-비어 있음}"
    continue
  fi
  repo_path="${orca_root}/${rel}"
  if [[ ! -d "${repo_path}/.git" && ! -f "${repo_path}/.git" ]]; then
    log "FAIL [${repo}] 맥 작업본 없음: ${repo_path}"
    continue
  fi

  if ! issues="$(gh issue list -R "${repo}" --label "${LABEL_TODO}" --state open --limit 50 \
      --json number,title,author,labels 2>&1)"; then
    log "FAIL [${repo}] Issue 조회 실패: ${issues}"
    continue
  fi

  # 상태 라벨이 없는 지시만, 오래된 순서로
  pending="$(jq -r --arg a "${LABEL_ACTIVE}" --arg d "${LABEL_DONE}" --arg f "${LABEL_FAIL}" \
      --arg q "${LABEL_ASK}" --arg h "${LABEL_HOLD}" '
    [ .[] | select([.labels[].name] as $l
        | ($l | index($a)) == null and ($l | index($d)) == null and ($l | index($f)) == null
          and ($l | index($q)) == null and ($l | index($h)) == null) ]
    | sort_by(.number) | .[] | [(.number|tostring), .author.login, (.title | gsub("[\t\n\r]"; " "))] | @tsv' <<<"${issues}")"

  while IFS=$'\t' read -r number author title; do
    [[ -z "${number}" ]] && continue
    key="${repo//\//_}_${number}"

    if ! is_allowed_author "${author}"; then
      log "HOLD [${repo}#${number}] 허용되지 않은 작성자: ${author}"
      gh_issue comment "${number}" -R "${repo}" --body "🖥 맥미니: 허용된 지시 계정(${MAC_INBOX_ALLOWED_AUTHORS})이 아닌 \`${author}\`의 Issue라 실행하지 않았습니다." \
        && gh_issue edit "${number}" -R "${repo}" --add-label "${LABEL_HOLD}"
      continue
    fi

    if (( active_total >= MAC_INBOX_MAX_ACTIVE )); then
      log "WAIT [${repo}#${number}] 진행 중 ${active_total}건(최대 ${MAC_INBOX_MAX_ACTIVE}) — 다음 점검에서 접수"
      continue
    fi
    if (( new_total >= MAC_INBOX_MAX_NEW_PER_RUN )); then
      continue
    fi

    wt_path=""
    [[ -f "${state_dir}/${key}.path" ]] && wt_path="$(cat "${state_dir}/${key}.path")"
    if [[ -n "${wt_path}" && -d "${wt_path}" ]]; then
      mode="이어서"
    else
      mode="새 지시"
      wt_path=""
    fi

    log "TAKE [${repo}#${number}] ${mode}: ${title}"
    if [[ "${dry_run}" -eq 1 ]]; then
      log "DRY 작업공간 ${wt_path:-새로 생성}에서 Claude 실행 예정"
      new_total=$((new_total + 1)); active_total=$((active_total + 1))
      continue
    fi

    # 라벨을 먼저 붙여 같은 지시를 두 번 접수하지 않게 한다. 실패하면 접수하지 않는다.
    if ! gh issue edit "${number}" -R "${repo}" --add-label "${LABEL_ACTIVE}" >/dev/null 2>&1; then
      log "FAIL [${repo}#${number}] ${LABEL_ACTIVE} 라벨 추가 실패 — 접수 보류"
      continue
    fi

    prompt="$(render_prompt "${repo}" "${number}" "${title}" "${mode}")"
    display="①📥 #${number} $(short_title "${title}")"
    prompt_file="${state_dir}/${key}.prompt.txt"
    printf '%s\n' "${prompt}" > "${prompt_file}"
    # Orca 터미널(로그인 셸)에는 이 스크립트의 환경변수가 전달되지 않으므로, 헤드리스 토큰 파일을 읽는 래퍼로 claude를 띄운다.
    agent_cmd="'${claude_wrapper}' --dangerously-skip-permissions \"\$(cat '${prompt_file}')\""
    ok=0
    if [[ "${mode}" == "새 지시" ]]; then
      if out="$(orca worktree create --repo "path:${repo_path}" --name "mac-issue-${number}" \
          --issue "${number}" --no-parent --setup skip \
          --comment "윈도우 지시 ${repo}#${number}" --json 2>&1)"; then
        wt_path="$(jq -r '.result.worktree.path // empty' <<<"${out}" 2>/dev/null)"
        if [[ -n "${wt_path}" ]]; then
          printf '%s\n' "${wt_path}" > "${state_dir}/${key}.path"
          orca worktree set --worktree "path:${wt_path}" --display-name "${display}" --unread --json >/dev/null 2>&1 || true
          if out="$(orca terminal create --worktree "path:${wt_path}" --title "지시 #${number}" \
              --command "${agent_cmd}" --json 2>&1)"; then
            ok=1
          fi
        fi
      fi
    else
      if out="$(orca terminal create --worktree "path:${wt_path}" --title "지시 #${number} 이어서" \
          --command "${agent_cmd}" --json 2>&1)"; then
        orca worktree set --worktree "path:${wt_path}" --unread --json >/dev/null 2>&1 || true
        ok=1
      fi
    fi

    if [[ "${ok}" -eq 1 ]]; then
      rm -f "${state_dir}/${key}.attempts"
      log "OK   [${repo}#${number}] 작업공간 ${wt_path} 에서 Claude 시작"
      gh issue comment "${number}" -R "${repo}" --body "🖥 맥미니 접수(${mode}) — $(stamp)
Orca 작업공간 \`${display}\`에서 Claude가 작업을 시작했습니다. 끝나면 이 Issue에 결과와 PR 링크를 남깁니다." >/dev/null 2>&1 || true
      new_total=$((new_total + 1)); active_total=$((active_total + 1))
    else
      attempts=$(( $(cat "${state_dir}/${key}.attempts" 2>/dev/null || echo 0) + 1 ))
      printf '%s\n' "${attempts}" > "${state_dir}/${key}.attempts"
      log "FAIL [${repo}#${number}] 작업공간 시작 실패(${attempts}/${MAC_INBOX_MAX_ATTEMPTS}): $(printf '%s' "${out:-}" | tr '\n' ' ' | cut -c1-300)"
      if (( attempts >= MAC_INBOX_MAX_ATTEMPTS )); then
        gh issue edit "${number}" -R "${repo}" --remove-label "${LABEL_ACTIVE}" --add-label "${LABEL_FAIL}" >/dev/null 2>&1 || true
        gh issue comment "${number}" -R "${repo}" --body "🖥 맥미니: Orca 작업공간을 ${attempts}번 시작하지 못해 \`${LABEL_FAIL}\`로 표시했습니다. 맥 로그 \`~/Library/Logs/CMBIOPHARM/mac-inbox.log\`를 확인해 주세요." >/dev/null 2>&1 || true
      else
        gh issue edit "${number}" -R "${repo}" --remove-label "${LABEL_ACTIVE}" >/dev/null 2>&1 || true
      fi
    fi
  done <<<"${pending}"
done < "${registry}"

[[ "${new_total}" -gt 0 || "${dry_run}" -eq 1 ]] && log "DONE 새 접수 ${new_total}건, 진행 중 ${active_total}건"
exit 0
