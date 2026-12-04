#!/usr/bin/env bash
# 주간 업무중점 초안(Agent 03 · 04)을 LaunchAgent 하나(com.cmbiopharm.weekly-review)로 등록하거나 해제한다.
# config/daily_worklog.conf 의 WEEKLY_OUTPUT=erp(agent#46): 토 · 일 10:00 KST 두 번(ERP 초안 → 일요일 갱신)
# WEEKLY_OUTPUT=drive(이전): 일요일 10:00 한 번(Word v0)
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
program="${script_dir}/run_weekly_review.sh"
label="com.cmbiopharm.weekly-review"
plist="${HOME}/Library/LaunchAgents/${label}.plist"
domain="gui/$(id -u)"
log_dir="${HOME}/Library/Logs/CMBIOPHARM"

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "이 설치기는 macOS용입니다." >&2
  exit 1
fi

if [[ "${1:-}" == "--remove" ]]; then
  launchctl bootout "${domain}" "${plist}" 2>/dev/null || true
  rm -f "${plist}"
  echo "해제 완료: ${label}"
  exit 0
fi

if [[ ! -x "${program}" ]]; then
  echo "실행 파일을 찾지 못함: ${program}" >&2
  exit 1
fi

mkdir -p "${HOME}/Library/LaunchAgents" "${log_dir}"
launchctl bootout "${domain}" "${plist}" 2>/dev/null || true

# Mac 시간대는 Asia/Seoul이어야 한다. 토(6) · 일(0) 10:00 — 같은 작업 하나에 시각 두 개(중복 등록 금지)
WEEKLY_OUTPUT=drive
# shellcheck source=/dev/null
source "${script_dir}/../../config/daily_worklog.conf"
if [[ "${WEEKLY_OUTPUT:-drive}" == "erp" ]]; then
  schedule='[{"Weekday":6,"Hour":10,"Minute":0},{"Weekday":0,"Hour":10,"Minute":0}]'; when="토 · 일 10:00, ERP 주간 업무중점 초안"
else
  schedule='{"Weekday":0,"Hour":10,"Minute":0}'; when="일요일 10:00, 주간 정리 v0"
fi

plutil -create xml1 "${plist}"
plutil -insert Label -string "${label}" "${plist}"
# Google Drive(~/Library/CloudStorage) 접근은 전체 디스크 접근 권한을 받은 실행기를 거친다.
runner="${HOME}/Library/Application Support/CMBIOPHARM/bin/cmb-drive-runner"
materialize="${HOME}/Library/Application Support/CMBIOPHARM/bin/cmb-materialize"
if [[ -x "${runner}" && -x "${materialize}" ]]; then
  # cmb-materialize: 아직 내려받지 않은 Drive 파일도 열 수 있게 한다(없으면 EDEADLK).
  plutil -insert ProgramArguments -json "[\"${runner}\",\"${materialize}\",\"/bin/bash\",\"${program}\"]" "${plist}"
elif [[ -x "${runner}" ]]; then
  plutil -insert ProgramArguments -json "[\"${runner}\",\"/bin/bash\",\"${program}\"]" "${plist}"
else
  echo "경고: ${runner} 없음. scripts/macos_runner/build_drive_runner.sh 후 권한을 주지 않으면 Drive 접근이 막힌다." >&2
  plutil -insert ProgramArguments -json "[\"/bin/bash\",\"${program}\"]" "${plist}"
fi
plutil -insert StartCalendarInterval -json "${schedule}" "${plist}"
plutil -insert ProcessType -string Background "${plist}"
plutil -insert StandardOutPath -string "${log_dir}/weekly-review-launchd.log" "${plist}"
plutil -insert StandardErrorPath -string "${log_dir}/weekly-review-launchd.log" "${plist}"

plutil -lint "${plist}"
launchctl bootstrap "${domain}" "${plist}"
echo "등록 완료: ${label} (${when})"
echo "상태 로그: ${log_dir}/weekly-review.log"
