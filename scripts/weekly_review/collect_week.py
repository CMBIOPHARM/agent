#!/usr/bin/env python3
"""주간 정리 입력 묶음을 사람별로 만든다.

- 지난주 대표 완성본: 공유 드라이브 업무일지/주간_업무중점/<지난주 월요일>주/*_업무지시_<이름>_V<n>.pdf 중 최고 V (PDFKit로 텍스트 추출).
  PDF가 없으면 같은 폴더의 주간 정리 발행본 *_주간정리_<이름>_v<n>.docx 중 최고 v(대표 검토본)를 쓴다.
- 지난주 업무일지: ERP 업무일지(cmpguide.com/erp/hr 누적, agent#48)를 먼저 쓴다 — 날짜별 요약 + ERP에 직접 쓴 일지 + 원문
  (Drive 일일 보고서 · ERP에 올린 파일, 맥 worklog-sync가 넣음). ERP를 못 읽거나 그 사람 기록이 없으면 Drive 월~토 원본
  (daily_worklog/collect_worklogs.py 재사용)으로 대신한다. 토큰: ~/.cmb_erp_worklog_token.txt
- rnd 리포: 지난주 월요일 이후 main 커밋 목록과 바뀐 파일(모델이 리포에서 직접 읽을 목록)
- 사내 카톡 백업: 대표가 매주 넣는 내보내기 파일(.txt/.csv/.zip)에서 지난주 월~일 대화만(이행 지시 추출용)
- (--memo-dir) 대표 할 일 메모: 차주 폴더의 `*메모*.txt|.md`(결과 파일 제외) — ERP 전환(agent#46) 뒤에도 있으면 읽어 최우선 반영
출력: <out_dir>/<이름>.md, <out_dir>/meta.json, (--memo-dir) <out_dir>/memo.md
"""
import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import unicodedata
import urllib.parse
import urllib.request
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "daily_worklog"))
import collect_worklogs as cw  # noqa: E402

JXA_PDF_TEXT = (
    'ObjC.import("PDFKit"); function run(a){'
    'var d=$.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(a[0]));'
    'if(!d||d.isNil()) return ""; return d.string.js}'
)
MAX_COMMITS_CHARS = 30000
MAX_KAKAO_CHARS = 120000
KAKAO_EXT = (".txt", ".csv")
# 카톡 내보내기의 날짜 머리(줄 맨 앞): '2026년 10월 19일 …', '2026. 10. 19. 오후 3:15, …', '2026-10-19 15:15:00,…'
KAKAO_DATE = re.compile(r'^[\s\-="\[]*(20\d\d)\s*(?:년|[.\-/])\s*(\d{1,2})\s*(?:월|[.\-/])\s*(\d{1,2})(?!\d)')


def pdf_text(path):
    res = subprocess.run(["/usr/bin/osascript", "-l", "JavaScript", "-e", JXA_PDF_TEXT, path],
                         capture_output=True, text=True, timeout=120)
    return res.stdout.strip() if res.returncode == 0 else ""


def latest_directive(focus_root, week_monday, name):
    folder = os.path.join(focus_root, "%s주" % week_monday.isoformat())
    if not os.path.isdir(folder):
        return None, None
    best, best_v = None, -1
    for f in os.listdir(folder):
        m = re.search(r"_업무지시_%s_V(\d+)\.pdf$" % re.escape(name), unicodedata.normalize("NFC", f))
        if m and int(m.group(1)) > best_v:
            best, best_v = f, int(m.group(1))
    if best:
        return best, pdf_text(os.path.join(folder, best))
    # 대표 검토를 거친 주간 정리 vN의 '차주 권장 업무'가 그 주의 지시다.
    for f in os.listdir(folder):
        m = re.search(r"_주간정리_%s_v(\d+)\.docx$" % re.escape(name), unicodedata.normalize("NFC", f))
        if m and int(m.group(1)) > best_v:
            best, best_v = f, int(m.group(1))
    if not best:
        return None, None
    text = cw.docx_text(os.path.join(folder, best))
    return best, "(주간 정리 발행본. 뒤쪽 '2. 차주 권장 업무 방향' 표의 각 행이 지난주 중점 항목이다)\n" + text


def rnd_commits(rnd_dir, since):
    fmt = "--format=@@ %h %ad %s"
    res = subprocess.run(
        ["git", "-C", rnd_dir, "log", "origin/main", "--since=%sT00:00:00+09:00" % since.isoformat(),
         "--date=format:%m-%d", "--name-only", fmt],
        capture_output=True, text=True, timeout=120)
    if res.returncode != 0:
        return "(rnd 커밋 목록을 읽지 못함: %s)" % res.stderr.strip()
    lines = []
    for ln in res.stdout.splitlines():
        if not ln.strip():
            continue
        if ln.startswith("@@ "):
            lines.append("- " + ln[3:])
        elif ln.endswith(".md"):
            lines.append("    - " + ln)
    text = "\n".join(lines)
    if len(text) > MAX_COMMITS_CHARS:
        text = text[:MAX_COMMITS_CHARS] + "\n…(이하 생략. git log로 직접 확인)"
    return text


def decode(raw):
    for enc in ("utf-8-sig", "utf-16", "cp949"):
        if enc == "utf-16" and not raw.startswith((b"\xff\xfe", b"\xfe\xff")):
            continue
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", "replace")


def kakao_sources(kakao_dir, since):
    """(표시 이름, 내용) 목록. 지난주 이전에 마지막으로 수정된 파일은 건너뛴다."""
    out = []
    for root, _dirs, files in os.walk(kakao_dir):
        for f in files:
            path = os.path.join(root, f)
            ext = os.path.splitext(f)[1].lower()
            if f.startswith(".") or dt.date.fromtimestamp(os.path.getmtime(path)) < since:
                continue
            if ext in KAKAO_EXT:
                out.append((os.path.getmtime(path), f, decode(open(path, "rb").read())))
            elif ext == ".zip":
                try:
                    with zipfile.ZipFile(path) as zf:
                        for n in zf.namelist():
                            if os.path.splitext(n)[1].lower() in KAKAO_EXT:
                                out.append((os.path.getmtime(path), "%s/%s" % (f, n), decode(zf.read(n))))
                except zipfile.BadZipFile:
                    continue
    return [(name, text) for _m, name, text in sorted(out)]


def kakao_week(kakao_dir, start, end):
    """start~end(포함) 날짜의 대화 줄만 모은다. 겹치는 백업은 같은 줄을 한 번만 남긴다."""
    if not kakao_dir or not os.path.isdir(kakao_dir):
        return [], ""
    used, seen, parts = [], set(), []
    for name, text in kakao_sources(kakao_dir, start):
        day, lines = None, []
        for ln in text.splitlines():
            m = KAKAO_DATE.match(ln)
            if m:
                try:
                    day = dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
                except ValueError:
                    pass
            if day is None or not (start <= day <= end) or not ln.strip():
                continue
            key = (day, ln.strip())
            if key not in seen:
                seen.add(key)
                lines.append(ln.rstrip())
        if lines:
            used.append(name)
            parts.append("### %s\n%s" % (name, "\n".join(lines)))
    text = "\n\n".join(parts)
    if len(text) > MAX_KAKAO_CHARS:
        text = text[:MAX_KAKAO_CHARS] + "\n…(이하 생략. 분량 초과)"
    return used, text


ERP_EXPORT = os.environ.get("WORKLOG_ENDPOINT", "https://cmpguide.com/erp/ingest/worklog")
ERP_TOKEN = os.path.join(os.path.expanduser("~"), ".cmb_erp_worklog_token.txt")
_ERP = {}


def erp_export(monday):
    """ERP 업무일지 내보내기(지난주 월~토). 못 읽으면 None."""
    key = monday.isoformat()
    if key in _ERP:
        return _ERP[key]
    _ERP[key] = None
    if not os.path.exists(ERP_TOKEN) or os.environ.get("WEEKLY_NO_ERP"):
        return None
    q = urllib.parse.urlencode({"what": "export", "from": key, "to": (monday + dt.timedelta(days=5)).isoformat(), "full": "1"})
    req = urllib.request.Request(ERP_EXPORT + "?" + q, headers={"X-CMB-Token": open(ERP_TOKEN, encoding="utf-8").read().strip(), "User-Agent": "cmb-weekly-review/1"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            _ERP[key] = json.loads(r.read().decode("utf-8"))
    except Exception as e:  # 배포 전 · 네트워크 → Drive 원본으로
        print("ERP 업무일지 읽기 실패(%s) — Drive 원본으로" % e)
    return _ERP[key]


def erp_week_logs(person, monday):
    """ERP 업무일지 → week_logs와 같은 꼴. 그 사람 기록이 하나도 없으면 None(→ Drive)."""
    d = erp_export(monday)
    if not d:
        return None
    nm = unicodedata.normalize("NFC", person["name"])
    same = lambda x: unicodedata.normalize("NFC", x.get("name") or "") == nm
    dg = {x["day"]: x["summary"] for x in d.get("digests", []) if same(x)}
    wl = {x["day"]: x for x in d.get("worklogs", []) if same(x)}
    src = {}
    for x in d.get("sources") or []:
        if same(x):
            src.setdefault(x["day"], []).append(x)
    if not (dg or wl or src):
        return None
    parts, written, missing = [], [], []
    for i in range(6):
        day = monday + dt.timedelta(days=i)
        k = day.isoformat()
        if k not in dg and k not in wl and k not in src:
            if i < 5:
                missing.append(cw.kdate(day))
            continue
        written.append(cw.kdate(day))
        block = ["### %s — ERP 업무일지" % cw.kdate(day)]
        s = dg.get(k)
        if s:
            block.append("요약: %s" % s.get("gist", ""))
            block += ["- 한 일: %s" % x.get("text", "") for x in s.get("did", [])]
            block += ["- 문제: %s" % x for x in s.get("problems", [])] + ["- 다음: %s" % x for x in s.get("next", [])]
        w = wl.get(k)
        if w:
            try:
                items = json.loads(w.get("today_json") or "[]") + json.loads(w.get("tomorrow_json") or "[]")
            except ValueError:
                items = []
            block.append("[ERP에 직접 쓴 일지]\n" + "\n".join(x.get("content", "") for x in items) + ("\n특이사항: " + w["issues"] if w.get("issues") else ""))
        for x in src.get(k, []):
            block.append("[원문 %s%s]\n%s" % (x.get("file_name") or "올린 파일", " · " + x["part"] if x.get("part") else "", (x.get("body") or "")[:cw.MAX_SECTION_CHARS]))
        parts.append("\n".join(block))
    return parts, written, missing


def memo_section(memo_dir):
    """차주 폴더의 대표 할 일 메모(예: 2026-11-23주_문재훈_rnd할일_메모.txt). `_결과` 파일은 맥이 쓴 회신이라 뺀다."""
    if not memo_dir or not os.path.isdir(memo_dir):
        return [], ""
    used, parts = [], []
    for f in sorted(os.listdir(memo_dir)):
        nf = unicodedata.normalize("NFC", f)
        if f.startswith(".") or "메모" not in nf or "_결과" in nf or os.path.splitext(nf)[1].lower() not in (".txt", ".md"):
            continue
        text = decode(cw.read_bytes(os.path.join(memo_dir, f))).strip()
        if text:
            used.append(nf)
            parts.append("### %s\n%s" % (nf, text[:20000]))
    return used, "\n\n".join(parts)


def week_logs(raw_dir, person, monday):
    parts, written, missing = [], [], []
    for i in range(6):
        day = monday + dt.timedelta(days=i)
        try:
            r = cw.collect_person(raw_dir, person, day)
        except (OSError, zipfile.BadZipFile, RuntimeError) as e:
            parts.append("### %s — 원본을 읽지 못함 (%s)" % (cw.kdate(day), e))
            continue
        if r["status"] == "작성":
            written.append(cw.kdate(day))
            files = ", ".join("%s(수정 %s)" % (f["file"], f["modified"]) for f in r["files"])
            issues = "".join("\n- 기계 점검: %s" % x for x in r["issues"])
            parts.append("### %s — %s%s\n%s" % (cw.kdate(day), files, issues, r["today"]))
        elif i < 5:
            missing.append(cw.kdate(day))
    return parts, written, missing


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-dir", required=True)
    ap.add_argument("--people", required=True)
    ap.add_argument("--rnd-dir", required=True)
    ap.add_argument("--next-monday", required=True, help="차주 월요일 YYYY-MM-DD")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--kakao-dir", default="", help="사내 카톡 백업 폴더(없으면 생략)")
    ap.add_argument("--memo-dir", default="", help="차주 폴더(대표 할 일 메모를 찾을 곳, 없으면 생략)")
    args = ap.parse_args()

    next_monday = dt.date.fromisoformat(args.next_monday)
    prev_monday = next_monday - dt.timedelta(days=7)
    focus_root = os.path.join(args.raw_dir, "주간_업무중점")
    commits = rnd_commits(args.rnd_dir, prev_monday)
    rnd_head = subprocess.run(["git", "-C", args.rnd_dir, "log", "-1", "--format=%h %ad", "--date=format:%Y-%m-%d %H:%M",
                               "origin/main"], capture_output=True, text=True).stdout.strip()
    os.makedirs(args.out_dir, exist_ok=True)
    kakao_files, kakao = kakao_week(args.kakao_dir, prev_monday, next_monday - dt.timedelta(days=1))
    print("카톡 백업: %s" % (", ".join(kakao_files) or "지난주 대화 없음"))

    meta = {"prev_monday": prev_monday.isoformat(), "next_monday": next_monday.isoformat(),
            "rnd_head": rnd_head, "kakao_files": kakao_files, "people": []}
    for person in cw.load_people(args.people):
        directive_file, directive = latest_directive(focus_root, prev_monday, person["name"])
        got = erp_week_logs(person, prev_monday)
        source = "ERP 업무일지" if got else "Drive 원본"
        parts, written, missing = got or week_logs(args.raw_dir, person, prev_monday)
        prev_fri = prev_monday + dt.timedelta(days=4)
        next_fri = next_monday + dt.timedelta(days=4)
        doc = [
            "# 주간 정리 입력 — %s %s" % (person["name"], person["title"]),
            "",
            "- 지난주: %s ~ %s" % (cw.kdate(prev_monday), cw.kdate(prev_fri)),
            "- 차주: %s ~ %s" % (cw.kdate(next_monday), cw.kdate(next_fri)),
            "- 담당: %s" % person["scope"],
            "- 업무일지 작성일: %s" % (", ".join(written) or "없음"),
            "- 업무일지 미작성(평일): %s" % (", ".join(missing) or "없음"),
            "- rnd main 최신: %s" % rnd_head,
            "",
            "## A. 지난주 대표 완성본(중점 기준) — %s" % (directive_file or "없음"),
            directive or "(지난주 완성본을 찾지 못함. 중점 대비 대조는 '미확인'으로 두고 업무일지 기준으로만 정리)",
            "",
            "## B. 지난주 업무일지 (%s)" % source,
            "\n\n".join(parts) or "(지난주 업무일지 없음)",
            "",
            "## C. rnd 리포 지난주 이후 커밋과 바뀐 문서 (현재 작업 폴더가 rnd 리포다. 필요한 문서는 직접 읽는다)",
            commits or "(커밋 없음)",
            "",
            "## D. 사내 카톡 백업 — 지난주 %s ~ %s 대화 (%s)" % (
                cw.kdate(prev_monday), cw.kdate(next_monday - dt.timedelta(days=1)), ", ".join(kakao_files) or "없음"),
            kakao or "(지난주 카톡 백업 없음. 카톡 지시는 반영하지 않았다고 notes에 적는다)",
        ]
        with open(os.path.join(args.out_dir, "%s.md" % person["name"]), "w", encoding="utf-8") as fh:
            fh.write("\n".join(doc))
        meta["people"].append({"name": person["name"], "title": person["title"], "directive": directive_file,
                               "written": written, "missing": missing, "worklog_source": source})
        print("%s %s: 완성본 %s, 일지 %d일(%s), 미작성 %d일" % (
            person["name"], person["title"], directive_file or "없음", len(written), source, len(missing)))
    if args.memo_dir:
        memo_files, memo = memo_section(args.memo_dir)
        meta["memo_files"] = memo_files
        print("대표 할 일 메모: %s" % (", ".join(memo_files) or "없음"))
        with open(os.path.join(args.out_dir, "memo.md"), "w", encoding="utf-8") as fh:
            fh.write("## M. 대표 할 일 메모 — 차주 폴더 (%s) · 최우선 입력\n%s\n" % (
                ", ".join(memo_files) or "없음", memo or "(메모 없음)"))
    with open(os.path.join(args.out_dir, "meta.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
