#!/usr/bin/env python3
"""주간 업무중점 ERP 연동 (2026-12-04 대표 지시, CMBIOPHARM/agent#46).

드라이브 Word/PDF 대신 ERP `cmpguide.com/erp/hr/weekly`에 주차 초안을 넣는다.
- 수신 창구: GET · POST https://cmpguide.com/erp/ingest/weekly (헤더 X-CMB-Token = ~/.cmb_erp_weekly_token.txt,
  Worker 비밀값 WEEKLY_TOKEN — erp 저장소 setup_weekly_ingest.py가 만든다)
- AI 초안은 **한 주 전체(직원 전원 합산) 10개까지**. 우선순위 상위 10개만 보내고 나머지는 '다음 주로 미룬 것' 한 줄로 남긴다.
  수신 창구도 11개 이상은 거부한다. 대표는 ERP 화면에서 개수 제한 없이 고친다.
- 대표가 이미 고쳤거나 승인한 주차는 ERP가 표를 덮어쓰지 않는다(지난주 대조만 갱신, AI 초안은 참고로 보관).
- 지난주 코멘트(대표 ↔ 직원)는 `fetch`로 읽어 다음 초안 입력에만 쓴다. Git · Drive · 다른 외부로 옮기지 않는다.

사용
  erp_weekly.py fetch --week YYYY-MM-DD --out-md 지난주.md [--out-json 지난주.json]
  erp_weekly.py post  --json 주간.json --week YYYY-MM-DD [--model M] [--note 메모] [--save-payload p.json] [--dry]
  erp_weekly.py split --json 주간.json --name 문재훈 --out 문재훈.json      # ERP 실패 때 Word 대체본용(사람별)
종료 코드: 0 성공, 2 토큰 · 연결 실패, 3 ERP가 거부(4xx), 4 입력 JSON 오류
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from render_weekly_docx import load_json  # noqa: E402

INGEST = os.environ.get("CMB_ERP_WEEKLY_URL", "https://cmpguide.com/erp/ingest/weekly")
TOKEN_FILE = os.environ.get("CMB_ERP_WEEKLY_TOKEN_FILE", os.path.expanduser("~/.cmb_erp_weekly_token.txt"))
AI_MAX = 10
JOINT = "공동"
TITLES = r"\s*(주임연구원|선임연구원|책임연구원|연구원|주임|이사|팀장|과장|대리|사원|님)$"
REVIEW_ST = ("완료", "일부", "미완료", "미확인")


class ErpError(Exception):
    def __init__(self, code, msg):
        super().__init__(msg)
        self.code = code


def token():
    try:
        t = open(TOKEN_FILE, encoding="utf-8").read().strip()
    except OSError:
        raise ErpError(2, "토큰 파일 없음: %s (erp 저장소 python setup_weekly_ingest.py)" % TOKEN_FILE)
    if len(t) < 32:
        raise ErpError(2, "토큰 형식 오류: %s" % TOKEN_FILE)
    return t


def call(method, query="", payload=None):
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(INGEST + query, data=data, method=method, headers={
        "content-type": "application/json; charset=utf-8", "X-CMB-Token": token(), "user-agent": "cmb-weekly-agent/1"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            body = json.loads(e.read() or b"{}")
        except ValueError:
            body = {"error": "HTTP %d" % e.code}
        raise ErpError(3 if 400 <= e.code < 500 and e.code not in (403, 404) else 2,
                       "ERP %d: %s" % (e.code, body.get("error") or body))
    except (urllib.error.URLError, OSError, ValueError) as e:
        raise ErpError(2, "ERP 연결 실패: %s" % e)


def owner_of(v):
    s = re.sub(r"\s+", " ", str(v or "")).strip()
    if re.match(r"^(공동|공통|전원|모두)", s):
        return JOINT
    return re.sub(TITLES, "", s).strip() or JOINT


def as_list(v):
    if v is None or v == "":
        return []
    return [str(x).strip() for x in (v if isinstance(v, list) else [v]) if str(x).strip()]


def normalize(data, week, model="", note=""):
    """모델이 낸 주간 JSON → 수신 창구 형식. 한 주 전체 10개 상한(우선순위 순), 넘친 것은 '미룬 것' 한 줄."""
    raw = [x for x in (data.get("items") or []) if isinstance(x, dict) and str(x.get("title") or x.get("task") or "").strip()]
    order = sorted(range(len(raw)), key=lambda i: (raw[i].get("priority") if isinstance(raw[i].get("priority"), (int, float)) else 999, i))
    items = []
    for i in order:
        x = raw[i]
        title = str(x.get("title") or x.get("task")).strip()
        carry = bool(x.get("carry")) or title.startswith("(이월)")
        title = re.sub(r"^\(이월\)\s*", "", title) or title
        items.append({"owner": owner_of(x.get("owner")), "title": title[:300], "detail": str(x.get("detail") or "")[:600],
                      "due": "금주 중", "criteria": str(x.get("criteria") or "")[:500], "carry": carry,
                      "basis": str(x.get("basis") or "")[:500]})
    keep, over = items[:AI_MAX], items[AI_MAX:]
    deferred = as_list(data.get("deferred"))
    if over:
        deferred.insert(0, "상한 %d개를 넘어 다음 주로 미룸(우선순위 낮은 순): %s" % (
            AI_MAX, "; ".join("[%s] %s" % (x["owner"], x["title"]) for x in over)))
    review = []
    for r in data.get("review") or data.get("front_rows") or []:
        if isinstance(r, dict) and (r.get("item") or "").strip():
            review.append({"owner": owner_of(r.get("owner")) if r.get("owner") else "", "item": r["item"][:300],
                           "done": str(r.get("done") or "")[:600], "status": r.get("status") if r.get("status") in REVIEW_ST else "미확인"})
    return {"week_start": week, "kind": "draft", "focus_line": str(data.get("focus_line") or data.get("direction_line") or "")[:300],
            "items": keep, "ai_notes": as_list(data.get("ai_notes"))[:10], "decisions": as_list(data.get("decisions"))[:10],
            "deferred": deferred[:15], "review": review[:40], "model": model,
            "generated_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "source_note": note[:300]}, len(over)


def prev_md(d):
    """ERP 주차(지난주) → 프롬프트 입력 markdown. 승인본 줄과 코멘트."""
    w = d.get("week_start")
    if not d.get("plan"):
        return "## E. ERP 지난주(%s주) 업무중점\n(ERP에 지난주 주차가 없음 — 아래 A의 드라이브 완성본을 지난주 기준으로 쓴다)\n" % w
    ap, out = d.get("approved"), []
    src = ap if ap else {"items": d.get("items") or [], "focus_line": d["plan"].get("focus_line")}
    out.append("## E. ERP 지난주(%s주) 업무중점 — %s (이것이 지난주 중점 기준. A의 드라이브 문서보다 우선)" % (
        w, "대표 승인 v%s" % ap["version"] if ap else "승인 전 초안(대표 미승인)"))
    if src.get("focus_line"):
        out.append("- 중점: %s" % src["focus_line"])
    for x in src.get("items") or []:
        out.append("%d. [%s] %s%s — 완료 기준: %s%s" % (x.get("seq", 0), x.get("owner"), "(이월) " if x.get("carry") else "",
                                                 x.get("title"), x.get("criteria") or "-", (" · " + x["detail"]) if x.get("detail") else ""))
    cms = d.get("comments") or []
    out.append("")
    out.append("### 지난주 코멘트 (대표 ↔ 직원, %d건 — 이월 · 완료 판단에 반영. 원문을 길게 옮기지 않는다)" % len(cms))
    for c in cms:
        out.append("- %s[%s] %s %s: %s" % ("  ↳ " if c.get("parent_id") else "", (c.get("item") or "")[:40], (c.get("at") or "")[5:16],
                                         c.get("author"), re.sub(r"\s+", " ", c.get("body") or "")[:400]))
    if not cms:
        out.append("(코멘트 없음)")
    return "\n".join(out) + "\n"


def split_person(data, name):
    """주 전체 JSON → 사람별 Word(render_weekly_docx.py) 입력. ERP 실패 때 내 드라이브 대체본용."""
    mine = [x for x in data.get("items") or [] if owner_of(x.get("owner")) in (name, JOINT)]
    return {"focus_source": "ERP 대체본(주 전체 초안에서 %s 몫)" % name, "focus_line": data.get("focus_line") or "",
            "front_rows": [r for r in data.get("review") or [] if owner_of(r.get("owner")) in (name, JOINT)],
            "extra_done": [], "record_checks": data.get("record_checks") or [], "direction_line": data.get("focus_line") or "",
            "back_rows": [{"task": ("(이월) " if x.get("carry") else "") + str(x.get("title") or ""), "detail": x.get("detail") or "",
                           "basis": x.get("basis") or "", "criteria": x.get("criteria") or ""} for x in mine],
            "decisions": data.get("decisions") or [], "deferred": data.get("deferred") or [], "notes": data.get("notes") or []}


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("--week", required=True)
    f.add_argument("--out-md", required=True)
    f.add_argument("--out-json")
    p = sub.add_parser("post")
    p.add_argument("--json", required=True)
    p.add_argument("--week", required=True)
    p.add_argument("--model", default="")
    p.add_argument("--note", default="")
    p.add_argument("--save-payload")
    p.add_argument("--dry", action="store_true")
    s = sub.add_parser("split")
    s.add_argument("--json", required=True)
    s.add_argument("--name", required=True)
    s.add_argument("--out", required=True)
    a = ap.parse_args()
    try:
        if a.cmd == "fetch":
            _st, d = call("GET", "?week=" + a.week)
            open(a.out_md, "w", encoding="utf-8").write(prev_md(d))
            if a.out_json:
                json.dump(d, open(a.out_json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            print("ERP 지난주 %s: %s, 줄 %d, 코멘트 %d" % (a.week, (d.get("plan") or {}).get("status", "없음"),
                  len((d.get("approved") or {}).get("items") or d.get("items") or []), len(d.get("comments") or [])))
            return 0
        try:
            data = load_json(a.json)
        except (OSError, ValueError) as e:
            print("주간 JSON 오류: %s" % e, file=sys.stderr)
            return 4
        if a.cmd == "split":
            json.dump(split_person(data, a.name), open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            return 0
        payload, n_over = normalize(data, a.week, a.model, a.note)
        if not payload["items"]:
            print("주간 JSON에 할 일(items)이 없음", file=sys.stderr)
            return 4
        if a.save_payload:
            json.dump(payload, open(a.save_payload, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        counts = {}
        for x in payload["items"]:
            counts[x["owner"]] = counts.get(x["owner"], 0) + 1
        summary = "%d개(%s)%s" % (len(payload["items"]), ", ".join("%s %d" % kv for kv in counts.items()),
                                 " · 상한 초과 %d개는 미룬 것으로" % n_over if n_over else "")
        if a.dry:
            print("DRY %s주 %s" % (a.week, summary))
            return 0
        st, d = call("POST", "", payload)
        print("ERP %s주 %s → %s" % (a.week, summary, "표 교체(rev %s)" % d.get("revision") if d.get("replaced")
                                    else "표 그대로 — %s(지난주 대조만 갱신)" % d.get("kept", "")))
        return 0
    except ErpError as e:
        print(str(e), file=sys.stderr)
        return e.code


if __name__ == "__main__":
    sys.exit(main())
