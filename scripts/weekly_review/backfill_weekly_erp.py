#!/usr/bin/env python3
"""드라이브의 지난 주차 업무중점을 ERP '주간 업무중점'으로 가져온다(백필, 2026-12-04 대표 지시 agent#46).

주차마다 사람별로 가장 믿을 만한 문서 하나를 고른다(대표 완성본 V 최고 번호 우선, 없으면 초안).
  1) 공유 드라이브 업무일지/주간_업무중점/<주>/<주>_업무지시_<이름>_V<n>.pdf      — 대표 완성본(PDF)
  2) 같은 폴더 <주>_주간정리_<이름>_v<n>.docx (n ≥ 1)                          — 대표 검토 반영본
  3) v0 초안 <주>_주간정리_<이름>_v0[-k].docx (공유 드라이브 → 내 드라이브 09. 인사/01. 차주업무지시/<주>/)
  4) 내 드라이브 <주>_차주업무지시_<이름>_초안.pdf                                — Agent 04 토요일 초안(PDF)
문서에서 '차주 권장 업무'(또는 업무지시 할 일 표)를 줄로 뽑아 담당 = 그 사람으로 넣고, 두 사람을 합쳐 주차 하나로 보낸다.
ERP에는 kind=backfill로 들어가 '승인(과거)' v1이 된다(직원은 본인 + 공동 줄만 봄). 이미 있는 주차는 건드리지 않는다(--replace는
백필로 만든 · 고치지 않은 · 코멘트 없는 주차만 바꿈). 드라이브 원본은 읽기만 한다.

사용: backfill_weekly_erp.py [--dry] [--replace] [--since 2026-10-01] [--until YYYY-MM-DD] [--only 2026-11-23]
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "daily_worklog"))
import collect_worklogs as cw  # noqa: E402
from collect_week import pdf_text  # noqa: E402
import erp_weekly  # noqa: E402

DRIVE = os.path.expanduser("~/Library/CloudStorage/GoogleDrive-jpark@cmbiopharm.com")
SHARE = os.path.join(DRIVE, "공유 드라이브/CMBIOPHARM/업무일지/주간_업무중점")
DRAFT = os.path.join(DRIVE, "내 드라이브/09. 인사/01. 차주업무지시")
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
WEEK_DIR = re.compile(r"^(\d{4}-\d{2}-\d{2})주$")
NFC = lambda s: unicodedata.normalize("NFC", s)  # noqa: E731


def listdir(d):
    try:
        return [NFC(f) for f in os.listdir(d) if not f.startswith(".")]
    except OSError:
        return []


def real(d, name):                                     # 드라이브 파일 이름이 NFD일 수 있어 실제 이름으로
    for f in os.listdir(d):
        if NFC(f) == name:
            return os.path.join(d, f)
    return os.path.join(d, name)


def pick(week, name):
    """(경로, 설명) — 위 우선순위대로."""
    sd, dd = os.path.join(SHARE, week + "주"), os.path.join(DRAFT, week + "주")
    best = None
    for f in listdir(sd):
        m = re.search(r"_업무지시_%s_V(\d+)\.pdf$" % re.escape(name), f)
        if m and (best is None or int(m.group(1)) > best[0]):
            best = (int(m.group(1)), real(sd, f), "대표 완성본 V%s(PDF)" % m.group(1))
    if best:
        return best[1:]
    for f in listdir(sd):
        m = re.search(r"_주간정리_%s_v(\d+)\.docx$" % re.escape(name), f)
        if m and int(m.group(1)) >= 1 and (best is None or int(m.group(1)) > best[0]):
            best = (int(m.group(1)), real(sd, f), "대표 검토본 v%s" % m.group(1))
    if best:
        return best[1:]
    for d, where in ((sd, "공유"), (dd, "내 드라이브")):
        cands = sorted((f for f in listdir(d) if re.search(r"_주간정리_%s_v0(-\d+)?\.docx$" % re.escape(name), f)),
                       key=lambda f: int((re.search(r"v0-(\d+)", f) or [0, 1])[1]))
        if cands:
            return real(d, cands[-1]), "초안 %s(%s, 대표 완성본 없음)" % (re.search(r"v0(-\d+)?", cands[-1]).group(0), where)
    for f in listdir(dd):
        if re.search(r"_차주업무지시_%s_초안\.pdf$" % re.escape(name), f):
            return real(dd, f), "Agent 04 초안(PDF, 대표 완성본 없음)"
    return None, None


def paras(cell):
    return ["".join(t.text or "" for t in p.iter(W + "t")).strip() for p in cell.findall(W + "p")]


def parse_docx(path):
    """주간 정리 Word(render_weekly_docx.py 양식) → focus, items, review, decisions, deferred."""
    root = ET.fromstring(zipfile.ZipFile(cw_path(path)).read("word/document.xml"))
    body = root.find(W + "body")
    out = {"focus": "", "items": [], "review": [], "decisions": [], "deferred": []}
    sect = None
    for el in body:
        if el.tag == W + "p":
            t = "".join(x.text or "" for x in el.iter(W + "t")).strip()
            if t.startswith("방향:"):
                out["focus"] = t[3:].strip()
            elif t == "대표 결정 대기":
                sect = "decisions"
            elif t == "미룬 것":
                sect = "deferred"
            elif t.startswith("· ") and sect and t != "· 없음":
                out[sect].append(t[2:].strip())
            elif t:
                sect = None if not t.startswith("· ") else sect
        elif el.tag == W + "tbl":
            rows = [[paras(tc) for tc in tr.findall(W + "tc")] for tr in el.findall(W + "tr")]
            if not rows:
                continue
            head = [" ".join(c) for c in rows[0]]
            if "권장 업무" in head:
                for r in rows[1:]:
                    if len(r) < 3 or not r[1] or not r[1][0]:
                        continue
                    out["items"].append({"title": r[1][0], "detail": " ".join(r[1][1:]).strip(), "criteria": " ".join(r[2]).strip()})
            elif "중점 항목" in head:
                for r in rows[1:]:
                    if len(r) >= 4 and r[1] and r[1][0]:
                        out["review"].append({"item": " ".join(r[1]), "done": " ".join(r[2]), "status": " ".join(r[3]).strip()})
    return out


def cw_path(path):                                     # 아직 내려받지 않은 드라이브 파일을 기다려 연다
    cw.read_bytes(path)
    return path


def parse_pdf(path):
    """업무지시 PDF(대표 완성본 · Agent 04 초안) 본문 글자 → 할 일 표. 줄바꿈은 PDF 그대로라 대략적이다."""
    cw.read_bytes(path)
    text = pdf_text(path)
    if not text:
        raise ValueError("PDF 글자를 읽지 못함")
    lines = [ln.strip() for ln in text.splitlines()]
    focus = next((ln[3:].strip() for ln in lines if ln.startswith("중점:")), "")
    try:
        start = next(i for i, ln in enumerate(lines) if re.match(r"^#\s*할\s*일", ln)) + 1
    except StopIteration:
        raise ValueError("할 일 표 머리(# 할 일 기한 완료 기준)를 찾지 못함")
    stop = next((i for i in range(start, len(lines)) if re.match(r"^(확인 필요|AI 추가|대표 결정 대기|근거:)", lines[i])), len(lines))
    rows, cur = [], None
    for ln in lines[start:stop]:
        m = re.match(r"^(\d{1,2})\s+(.*)$", ln)
        if m and (cur is None or int(m.group(1)) == cur["n"] + 1):
            cur = {"n": int(m.group(1)), "lines": [m.group(2)]}
            rows.append(cur)
        elif cur and ln:
            cur["lines"].append(ln)
    items = []
    for r in rows:
        blob = " ".join(r["lines"])
        before, _, after = blob.partition("금주 중")
        parts = before.split(" — ", 1) if " — " in before else [before]
        title = parts[0].strip()
        items.append({"title": title[:300], "detail": (parts[1].strip() if len(parts) > 1 else "")[:600],
                      "criteria": after.strip().lstrip(":").strip()[:500]})
    if not items:
        raise ValueError("할 일 줄을 찾지 못함")
    decisions = [ln.split(":", 1)[1].strip() for ln in lines if ln.startswith("대표 결정 대기")]
    return {"focus": focus, "items": items, "review": [], "decisions": decisions, "deferred": []}


def weeks(since, until):
    found = set()
    for root in (SHARE, DRAFT):
        for f in listdir(root):
            m = WEEK_DIR.match(f)
            if m and since <= m.group(1) <= until:
                found.add(m.group(1))
    return sorted(found)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true", help="보내지 않고 뽑은 결과만 출력")
    ap.add_argument("--replace", action="store_true")
    ap.add_argument("--since", default="2026-10-01")
    ap.add_argument("--until", default="")
    ap.add_argument("--only", default="")
    ap.add_argument("--people", default=os.path.join(HERE, "..", "..", "config", "daily_worklog_people.tsv"))
    ap.add_argument("--save", default="", help="주차별 보낼 JSON을 저장할 폴더")
    a = ap.parse_args()
    today = dt.date.today()
    until = a.until or (today - dt.timedelta(days=today.weekday())).isoformat()   # 이번 주까지(차주는 AI 초안 몫)
    people = [p["name"] for p in cw.load_people(a.people)]
    report, failed = [], []
    for wk in ([a.only] if a.only else weeks(a.since, until)):
        items, focus, review, decisions, deferred, notes = [], [], [], [], [], []
        for name in people:
            path, how = pick(wk, name)
            if not path:
                notes.append("%s: 문서 없음" % name)
                continue
            try:
                d = parse_pdf(path) if path.lower().endswith(".pdf") else parse_docx(path)
            except (OSError, ValueError, ET.ParseError, zipfile.BadZipFile, KeyError) as e:
                failed.append("%s주 %s — %s: %s" % (wk, name, os.path.basename(path), e))
                notes.append("%s: 읽기 실패" % name)
                continue
            for x in d["items"]:
                items.append({**x, "owner": name, "basis": "드라이브 " + os.path.basename(path)})
            if d["focus"]:
                focus.append("%s: %s" % (name, d["focus"]))
            review += [{**r, "owner": name} for r in d["review"]]
            decisions += ["[%s] %s" % (name, x) for x in d["decisions"]]
            deferred += ["[%s] %s" % (name, x) for x in d["deferred"]]
            notes.append("%s: %s %s · %d줄" % (name, how, os.path.basename(path), len(d["items"])))
        if not items:
            failed.append("%s주 — 가져올 줄 없음 (%s)" % (wk, "; ".join(notes)))
            report.append((wk, 0, "건너뜀"))
            continue
        payload = {"week_start": wk, "kind": "backfill", "replace": a.replace, "focus_line": " / ".join(focus)[:300], "items": items[:40],
                   "review": review[:40], "decisions": decisions[:10], "deferred": deferred[:15],
                   "source_note": ("드라이브 가져오기 · " + "; ".join(notes))[:480]}
        if a.save:
            os.makedirs(a.save, exist_ok=True)
            json.dump(payload, open(os.path.join(a.save, wk + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        if a.dry:
            report.append((wk, len(items), "DRY · " + "; ".join(notes)))
            continue
        try:
            _st, r = erp_weekly.call("POST", "", payload)
            report.append((wk, len(items), ("이미 있음 — 그대로" if r.get("kept") else "승인(과거) v1 저장") + " · " + "; ".join(notes)))
        except erp_weekly.ErpError as e:
            failed.append("%s주 — ERP: %s" % (wk, e))
            report.append((wk, len(items), "ERP 실패"))
    for wk, n, msg in report:
        print("%s주\t%d줄\t%s" % (wk, n, msg))
    print("주차 %d개 · 실패 %d건" % (len(report), len(failed)))
    for f in failed:
        print("실패\t" + f)
    return 1 if failed and not report else 0


if __name__ == "__main__":
    sys.exit(main())
