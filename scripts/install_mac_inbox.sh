#!/usr/bin/env bash
# Agent 08 맥 지시 수신을 5분 주기 LaunchAgent로 등록하거나 해제한다.
# 등록할 때 config/mac_inbox.tsv의 저장소에 mac-* 라벨이 없으면 만든다.
#
# 사용: bash scripts/install_mac_inbox.sh            # 등록
#       bash scripts/install_mac_inbox.sh --remove   # 해제
set -euo pipefail

export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
control_repo="$(cd -- "${script_dir}/.." && pwd)"
program="${HOME}/orca/agent/scripts/mac_inbox/run_mac_inbox.sh"
registry="${control_repo}/config/mac_inbox.tsv"
label="com.cmbiopharm.mac-inbox"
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

# 자동 실행은 기본 저장소(main, Mac 중앙 루틴이 fast-forward)의 스크립트를 쓴다.
if [[ ! -f "${program}" ]]; then
  echo "실행 파일을 찾지 못함: ${program} (PR 병합 후 main이 갱신되었는지 확인)" >&2
  exit 1
fi

# 라벨 준비(이미 있으면 색·설명만 맞춘다)
while IFS=$'\t' read -r repo rel extra; do
  [[ -z "${repo}" || "${repo}" == \#* ]] && continue
  gh label create "mac-작업"     -R "${repo}" --color 1D76DB --description "윈도우→맥미니 작업 지시" --force >/dev/null
  gh label create "mac-진행중"   -R "${repo}" --color FBCA04 --description "맥미니가 작업 중" --force >/dev/null
  gh label create "mac-완료"     -R "${repo}" --color 0E8A16 --description "맥미니 작업 완료(PR 확인)" --force >/dev/null
  gh label create "mac-확인필요" -R "${repo}" --color D93F0B --description "대표 답변 필요 — 답변 후 이 라벨을 떼면 이어서 진행" --force >/dev/null
  gh label create "mac-실패"     -R "${repo}" --color B60205 --description "맥미니 작업 실패" --force >/dev/null
  gh label create "mac-보류"     -R "${repo}" --color 999999 --description "허용되지 않은 작성자 등으로 실행 보류" --force >/dev/null
  echo "라벨 준비: ${repo}"
done < "${registry}"

mkdir -p "${HOME}/Library/LaunchAgents" "${log_dir}"
launchctl bootout "${domain}" "${plist}" 2>/dev/null || true

plutil -create xml1 "${plist}"
plutil -insert Label -string "${label}" "${plist}"
plutil -insert ProgramArguments -json "[\"/bin/bash\",\"${program}\"]" "${plist}"
plutil -insert RunAtLoad -bool true "${plist}"
plutil -insert StartInterval -integer 300 "${plist}"
plutil -insert ProcessType -string Background "${plist}"
plutil -insert StandardOutPath -string "${log_dir}/mac-inbox-launchd.log" "${plist}"
plutil -insert StandardErrorPath -string "${log_dir}/mac-inbox-launchd.log" "${plist}"

plutil -lint "${plist}"
launchctl bootstrap "${domain}" "${plist}"
launchctl kickstart -k "${domain}/${label}"
echo "등록 완료: ${label} (5분마다, 윈도우 지시 Issue 수신)"
echo "상태 로그: ${log_dir}/mac-inbox.log"
