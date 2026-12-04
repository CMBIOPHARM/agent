#!/usr/bin/env bash
# 맥미니 헤드리스 Claude 토큰 저장(대표가 맥 터미널에서 직접 1회 실행).
#   1) claude setup-token   → 브라우저 로그인 후 터미널에 sk-ant-oat… 토큰이 나온다. 복사한다.
#   2) bash scripts/macos_runner/save_claude_token.sh   → 붙여넣기(화면에 안 보임) 후 Enter
# 값은 화면·셸 기록·Git에 남기지 않고 ~/.cmb_claude_oauth_token.txt(권한 600)에만 저장한다.
# 이미 파일이 있으면 날짜를 붙인 백업을 만든 뒤 바꾼다.
set -euo pipefail
dest="${HOME}/.cmb_claude_oauth_token.txt"

printf '토큰을 붙여넣고 Enter (화면에 표시되지 않음): '
IFS= read -rs token; echo
token="$(printf '%s' "${token}" | tr -d '[:space:]')"
[[ "${token}" == sk-ant-oat* ]] || { echo "중단: sk-ant-oat 로 시작하지 않음 — 'claude setup-token' 출력의 토큰 줄을 복사하세요." >&2; exit 1; }

umask 077
if [[ -e "${dest}" ]]; then
  backup="${dest}.$(date '+%Y%m%d-%H%M%S').bak"
  cp -p "${dest}" "${backup}"; chmod 600 "${backup}"
  echo "기존 파일 백업: ${backup}"
fi
tmp="$(mktemp "${dest}.XXXXXX")"
printf '%s\n' "${token}" > "${tmp}"
chmod 600 "${tmp}"; mv -f "${tmp}" "${dest}"
unset token
echo "저장: ${dest} (권한 $(stat -f '%Lp' "${dest}"), 글자 수 $(tr -d '[:space:]' < "${dest}" | wc -c | tr -d ' '))"

# 토큰만으로 동작하는지 바로 시험한다(로그인 만료 경고가 없어야 정상).
script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
echo "시험: claude -p (토큰 사용)"
out="$(cd "${HOME}" && "${script_dir}/cmb-claude" -p 'ok 라고만 답해' --max-turns 1 2>&1 || true)"
printf '%s\n' "${out}" | head -5
if grep -qiE 'invalid|failed to authenticate|401' <<<"${out}"; then
  echo "실패: 토큰 인증 실패 — 'claude setup-token'을 다시 실행해 새 토큰을 저장하세요."; exit 1
elif grep -q 'sign-in ends' <<<"${out}"; then
  echo "주의: 로그인 만료 경고가 아직 나옴 — 토큰이 쓰이지 않았습니다."; exit 1
elif grep -qi 'ok' <<<"${out}"; then
  echo "확인: 토큰만으로 응답 정상, 로그인 만료 경고 없음"
else
  echo "주의: 예상과 다른 응답 — 위 출력을 확인하세요."; exit 1
fi
