#!/usr/bin/env bash
# 윈도우(Git Bash)·맥 어디서든 맥미니에 작업을 지시한다.
# GitHub Issue에 `mac-작업` 라벨을 달아 만들면 맥미니가 5분 안에 찾아 Orca 작업공간에서 실행한다.
#
# 사용:
#   bash scripts/mac_inbox/send_to_mac.sh "제목" "지시 본문"
#   bash scripts/mac_inbox/send_to_mac.sh -R CMBIOPHARM/rnd "제목" "지시 본문"
#   echo "긴 본문" | bash scripts/mac_inbox/send_to_mac.sh "제목" -
set -euo pipefail

repo="CMBIOPHARM/agent"
if [[ "${1:-}" == "-R" ]]; then
  repo="${2:?저장소를 적어 주세요(예: CMBIOPHARM/rnd)}"
  shift 2
fi
title="${1:?제목을 적어 주세요}"
body="${2:?지시 본문을 적어 주세요(표준입력은 -)}"
[[ "${body}" == "-" ]] && body="$(cat)"

host="$(hostname 2>/dev/null || echo unknown)"
full_body="${body}

---
보낸 곳: ${host} · $(date '+%Y-%m-%d %H:%M %Z')
처리: 맥미니 Agent 08이 Orca 작업공간에서 실행하고, 결과·PR 링크를 이 Issue 댓글로 회신합니다."

url="$(gh issue create -R "${repo}" --title "${title}" --body "${full_body}" --label "mac-작업")"
echo "맥 지시 등록: ${url}"
echo "진행 상황: 라벨이 mac-진행중 → mac-완료(또는 mac-확인필요·mac-실패)로 바뀝니다."
