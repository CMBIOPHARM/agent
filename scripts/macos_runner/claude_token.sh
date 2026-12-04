# shellcheck shell=bash
# 맥 헤드리스 Claude 토큰 로더. bash 스크립트에서 source 한 뒤 cmb_load_claude_token 을 부른다.
#   source "<agent>/scripts/macos_runner/claude_token.sh" && cmb_load_claude_token
# ~/.cmb_claude_oauth_token.txt('claude setup-token' 결과, 권한 600)가 있으면 CLAUDE_CODE_OAUTH_TOKEN 으로 내보낸다.
# 파일이 없거나 형식이 다르면 아무것도 바꾸지 않는다(기존 로그인 키체인 사용). 토큰 값은 절대 출력하지 않는다.
CMB_CLAUDE_TOKEN_FILE="${CMB_CLAUDE_TOKEN_FILE:-${HOME}/.cmb_claude_oauth_token.txt}"

cmb_load_claude_token() {
  [[ -n "${CLAUDE_CODE_OAUTH_TOKEN:-}" ]] && return 0
  [[ -f "${CMB_CLAUDE_TOKEN_FILE}" && -r "${CMB_CLAUDE_TOKEN_FILE}" ]] || return 0
  local value perm
  value="$(tr -d '[:space:]' < "${CMB_CLAUDE_TOKEN_FILE}")"
  if [[ "${value}" != sk-ant-oat* ]]; then
    echo "[claude 토큰] ${CMB_CLAUDE_TOKEN_FILE} 형식이 아님(sk-ant-oat…) — 무시하고 로그인 키체인 사용" >&2
    return 0
  fi
  perm="$(stat -f '%Lp' "${CMB_CLAUDE_TOKEN_FILE}" 2>/dev/null || echo '?')"
  [[ "${perm}" == "600" || "${perm}" == "400" ]] || echo "[claude 토큰] ${CMB_CLAUDE_TOKEN_FILE} 권한 ${perm} — chmod 600 권장" >&2
  export CLAUDE_CODE_OAUTH_TOKEN="${value}"
}
