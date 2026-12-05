# -*- coding: utf-8 -*-
"""맥 무인 작업용 Claude 인증 만료 확인 (대표 지시 2026-12-05).

일일 업무보고(generate_daily_report.sh)가 매일 07:00 부른다. 갱신은 대표가 직접 한다 — 여기서는 알리기만 한다.
  - 키체인 로그인: `claude auth status` 의 loginExpiresAt (b2b 등 토큰 파일을 안 쓰는 작업, 토큰 파일이 없을 때 전부)
  - 장기 토큰 파일 ~/.cmb_claude_oauth_token.txt (`claude setup-token`, paper-auto · Agent 08 등): 만료일이 파일에 없어
    `~/.cmb_claude_oauth_token.expires`(YYYY-MM-DD, 있으면) 또는 파일 저장일 + 365일로 추정한다
토큰 값 · 메일 · 조직 정보는 읽어도 출력하지 않는다.

    python3 scripts/claude_login_check.py --banner   # 만료 3일 전부터(지났으면 계속) 보고서 맨 위 경고. 아니면 아무것도 안 냄
    python3 scripts/claude_login_check.py --line     # '실행 환경' 칸 한 줄(늘 냄)
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import subprocess
import sys

KST = dt.timezone(dt.timedelta(hours=9))
HOME = os.path.expanduser("~")
TOKEN_FILE = os.environ.get("CMB_CLAUDE_TOKEN_FILE") or os.path.join(HOME, ".cmb_claude_oauth_token.txt")
TOKEN_EXPIRES = os.path.splitext(TOKEN_FILE)[0] + ".expires"
WARN_DAYS = 3


def claude_bin():
    return shutil.which("claude") or next((p for p in (os.path.join(HOME, ".local", "bin", "claude"), "/opt/homebrew/bin/claude",
                                                       "/usr/local/bin/claude") if os.path.exists(p)), None)


def keychain_expiry(status_json=None):
    """키체인 로그인 만료 시각(aware datetime) 또는 None. status_json 은 시험용."""
    if status_json is None:
        exe = claude_bin()
        if not exe:
            return None
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_CODE_OAUTH_TOKEN"}   # 키체인 로그인 자체를 본다
        try:
            p = subprocess.run([exe, "auth", "status"], capture_output=True, text=True, timeout=60, env=env)
        except (OSError, subprocess.SubprocessError):
            return None
        status_json = p.stdout
    try:
        s = json.loads(status_json)
    except ValueError:
        return None
    v = s.get("loginExpiresAt") if s.get("loggedIn", True) else None
    if not v:
        return None
    try:
        return dt.datetime.fromisoformat(v.replace("Z", "+00:00"))
    except ValueError:
        return None


def token_expiry(path=TOKEN_FILE, expires_path=TOKEN_EXPIRES):
    """(만료 시각, 추정 여부) 또는 (None, None)."""
    if not os.path.exists(path):
        return None, None
    try:
        with open(expires_path, encoding="utf-8") as fh:
            d = dt.date.fromisoformat(fh.read().strip()[:10])
        return dt.datetime.combine(d, dt.time(0, 0), KST), False
    except (OSError, ValueError):
        pass
    saved = dt.datetime.fromtimestamp(os.path.getmtime(path), KST)
    return saved + dt.timedelta(days=365), True


def checks(now=None, status_json=None, token_path=TOKEN_FILE, expires_path=TOKEN_EXPIRES):
    """[(이름, 만료 시각 KST, 남은 날(달력), 추정 여부)]"""
    now = (now or dt.datetime.now(KST)).astimezone(KST)
    out = []
    k = keychain_expiry(status_json)
    if k:
        k = k.astimezone(KST)
        out.append(("키체인 로그인(claude auth login)", k, (k.date() - now.date()).days, False))
    t, est = token_expiry(token_path, expires_path)
    if t:
        t = t.astimezone(KST)
        out.append(("장기 토큰 파일(claude setup-token)", t, (t.date() - now.date()).days, est))
    return out


def has_token(token_path=TOKEN_FILE):
    return os.path.exists(token_path)


def banner(items, token_present, warn_days=WARN_DAYS, now=None):
    now = now or dt.datetime.now(KST)
    lines = []
    for name, at, left, est in items:
        # 토큰 파일이 있으면 무인 작업(paper-auto 등)은 토큰을 쓰므로 키체인 만료는 b2b 같은 일부 작업만 멈춘다
        if left > warn_days:
            continue
        when = at.strftime("%Y-%m-%d %H:%M KST") + (" (추정)" if est else "")
        head = ("만료됨" if left < 0 or at <= now else ("오늘 만료" if left == 0 else "만료 D-%d" % left))
        lines.append("> ⚠️ **Claude %s %s — %s.**" % (name, head, when))
    if not lines:
        return ""
    if token_present:
        tail = "> 무인 작업 대부분은 토큰 파일을 쓴다. 갱신: 맥 터미널 `claude setup-token` → `~/.cmb_claude_oauth_token.txt` 저장 · `chmod 600` (키체인은 `claude auth login`)."
    else:
        tail = ("> 토큰 파일이 없어 밤 작업(paper-auto 논문 카드 · Agent 08 등)이 전부 키체인 로그인을 쓴다 — 만료되면 멈춘다. "
                "갱신: 맥 터미널 `claude auth login`, 또는 `claude setup-token` → `~/.cmb_claude_oauth_token.txt` 저장 · `chmod 600`.")
    return "\n".join(lines + [tail]) + "\n"


def line(items):
    if not items:
        return "- Claude 인증 만료: 확인 못 함(`claude auth status` 실패 · 토큰 파일 없음)"
    parts = ["%s %s%s (D-%d)" % (n.split("(")[0], a.strftime("%m-%d %H:%M"), " 추정" if e else "", d) if d >= 0
             else "%s 만료됨(%s)" % (n.split("(")[0], a.strftime("%m-%d")) for n, a, d, e in items]
    return "- Claude 인증 만료: " + " · ".join(parts)


def main(argv=None):
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--banner", action="store_true")
    g.add_argument("--line", action="store_true")
    ap.add_argument("--warn-days", type=int, default=WARN_DAYS)
    a = ap.parse_args(argv)
    try:
        items = checks()
    except Exception:                                     # noqa: BLE001 — 보고서를 막지 않는다
        items = []
    if a.banner:
        sys.stdout.write(banner(items, has_token(), a.warn_days))
    else:
        print(line(items))
    return 0


if __name__ == "__main__":
    sys.exit(main())
