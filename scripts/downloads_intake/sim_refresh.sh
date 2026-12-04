#!/usr/bin/env bash
# Agent 07 -> Agent 02 연결. 분석 원자료가 Analysis_Raw 에 들어온 뒤 Windows 에서
# rnd 의 scripts/sim_data_weekly.sh (게이트 포함)를 부른다.
#   bash sim_refresh.sh <rnd 저장소> <dry-run|no-push|live> <상태 폴더>
# sim_data_weekly.sh 는 Mac 용이라 venv 를 bin/python 으로 찾는다. Windows 에는 그 경로가
# 없으므로 시스템 python 을 부르는 대역(shim)을 상태 폴더에 만들어 넘긴다.
set -uo pipefail
rnd="${1:?rnd 저장소 경로}"; mode="${2:-dry-run}"; state="${3:?상태 폴더}"
mkdir -p "${state}/shim/bin" "${state}/sim" "${state}/workspaces"
for n in python python3; do
  printf '#!/usr/bin/env bash\nexec python.exe "$@"\n' > "${state}/shim/bin/${n}"
  chmod +x "${state}/shim/bin/${n}"
done
case "${mode}" in
  dry-run) flags=(--now --dry-run) ;;
  no-push) flags=(--now --no-push) ;;
  live)    flags=(--now) ;;
  *) echo "모르는 모드: ${mode}" >&2; exit 64 ;;
esac
git -C "${rnd}" fetch --quiet origin main || echo "fetch 실패 - 로컬 기준으로 진행" >&2
export PATH="${state}/shim/bin:${PATH}" PYTHONUTF8=1
export SIM_DATA_VENV="${state}/shim" SIM_DATA_LOG_DIR="${state}/sim" SIM_DATA_WORKSPACES="${state}/workspaces"
bash "${rnd}/scripts/sim_data_weekly.sh" "${flags[@]}"
