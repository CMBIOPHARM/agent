# -*- coding: utf-8 -*-
"""Agent 07 — 다운로드 수신 정리.

다운로드 폴더 맨 위의 파일·폴더를 내용으로 분류해 재무(내 드라이브)·R&D(공유 드라이브 KB)
보관 폴더로 옮긴다. 갈 곳을 모르는 파일은 다운로드 안의 종류별 폴더(01_PDF …)에 넣는다.
분석 원자료가 Analysis_Raw 에 들어가면 시뮬레이터 데이터 갱신(Agent 02)을 부른다.

  python intake.py                 실제 이동
  python intake.py --dry-run       옮기지 않고 분류 결과만
  python intake.py --all           받은 지 얼마 안 된 파일도 포함 (기본은 min_age_minutes 지난 것만)
  python intake.py --undo N        기록의 마지막 N건을 제자리로 되돌림

지우지 않는다. 덮어쓰지 않는다. 다른 드라이브로 옮길 때는 복사 → 해시 확인 → 원본 제거 순이다.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
LOG_NAME = "_자동정리_기록.csv"
DUP_DIR = "_중복(확인 후 삭제 가능)"
BATCH_RE = re.compile(r"(?<![0-9A-Za-z])(2[3-9][01]\d[0-3]\d[A-Za-z])(?![0-9A-Za-z])")
ACCOUNT_RE = re.compile(r"(?<!\d)(\d{3}-\d{2,6}-\d{2,6}(?:-\d{2,3})?)(?!\d)")
PERIOD_RE = re.compile(r"(20\d\d)[.\-/](\d\d)[.\-/](\d\d)\s*[~–]\s*(20\d\d)[.\-/](\d\d)[.\-/](\d\d)")


# ----------------------------------------------------------------- 설정 --

def load_rules(path=None):
    with open(path or os.path.join(HERE, "rules.json"), encoding="utf-8") as f:
        rules = json.load(f)
    rules["downloads"] = os.path.normpath(os.path.expanduser(rules["downloads"]))
    # 지켜볼 수신 폴더들(다운로드 + 카카오톡 받은 파일 등). 폴더마다 기록 · 중복 · 종류별 칸을 따로 둔다
    inboxes = [os.path.normpath(os.path.expanduser(x)) for x in rules.get("inboxes", [])]
    rules["inboxes"] = [rules["downloads"]] + [x for x in inboxes if x != rules["downloads"]]
    roots = {k: os.path.normpath(v) for k, v in rules["roots"].items()}
    rules["roots"] = roots
    return rules


def dest_path(rules, key, when):
    return os.path.normpath(rules["dest"][key].format(
        yyyy=when.strftime("%Y"), mm=when.strftime("%m"), **rules["roots"]))


# ------------------------------------------------------------ 내용 읽기 --

def _decode(b):
    for enc in ("utf-8", "cp949", "utf-16"):
        try:
            return b.decode(enc)
        except UnicodeDecodeError:
            continue
    return b.decode("utf-8", "replace")


def _strip_tags(t):
    t = re.sub(r"(?is)<(style|script)[^>]*>.*?</\1>", " ", t)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t))


def sniff_text(path, limit=20000):
    """분류에 쓸 앞부분 글자. 못 읽으면 빈 문자열(분류는 파일명만으로 간다)."""
    try:
        size = os.path.getsize(path)
        ext = os.path.splitext(path)[1].lower()
        if size == 0 or size > 60 * 1024 * 1024:
            return ""
        with open(path, "rb") as f:
            head = f.read(8)
        if head[:4] == b"%PDF":
            return _pdf_text(path, limit)
        if head[:2] == b"PK":
            return _zip_text(path, limit)
        if head[:4] == b"\xd0\xcf\x11\xe0":
            return _ole_text(path, limit) if ext in (".xls", ".xlt") else ""
        if ext in (".xls", ".html", ".htm", ".txt", ".csv", ".tsv", ".asc", ".md", ".xml"):
            with open(path, "rb") as f:
                return _strip_tags(_decode(f.read(400000)))[:limit]
    except Exception:
        return ""
    return ""


def _pdf_text(path, limit):
    try:
        import pymupdf
    except ImportError:
        try:
            import fitz as pymupdf  # 구버전 이름
        except ImportError:
            return ""
    out = []
    with pymupdf.open(path) as doc:
        for i, page in enumerate(doc):
            if i >= 2:
                break
            out.append(page.get_text())
    return re.sub(r"[ \t]+", " ", "\n".join(out))[:limit]


def _zip_text(path, limit):
    """xlsx·docx·pptx 는 안의 XML 글자를, 일반 zip 은 들어 있는 파일 이름을 돌려준다."""
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        picks = [n for n in names if n in ("xl/sharedStrings.xml", "word/document.xml",
                                            "xl/worksheets/sheet1.xml", "xl/worksheets/sheet.xml")
                 or n.startswith("ppt/slides/slide1.")]
        if not picks:
            fixed = []
            for info in z.infolist():
                n = info.filename
                if not info.flag_bits & 0x800:        # UTF-8 표시가 없으면 cp949 로 다시 푼다
                    try:
                        n = n.encode("cp437").decode("cp949")
                    except (UnicodeEncodeError, UnicodeDecodeError):
                        pass
                fixed.append(n)
            return ("ZIPNAMES " + " ".join(fixed))[:limit]
        out = []
        for n in picks:
            if z.getinfo(n).file_size > 30 * 1024 * 1024:
                continue
            out.append(_strip_tags(_decode(z.read(n))))
        return " ".join(out)[:limit]


def _ole_text(path, limit):
    try:
        import xlrd
        with open(path, "rb") as f:          # 파일을 바로 닫는다(열어 둔 채면 이동이 막힌다)
            data = f.read()
        wb = xlrd.open_workbook(file_contents=data)
        sh = wb.sheet_by_index(0)
        rows = []
        for r in range(min(sh.nrows, 25)):
            rows.append(" ".join(str(c) for c in sh.row_values(r) if str(c).strip()))
        return "\n".join(rows)[:limit]
    except Exception:
        return ""


# ---------------------------------------------------------------- 분류 --

class Decision:
    def __init__(self, category, dest_dir, new_name=None, note="", sim=False, dup_root=None):
        self.category, self.dest_dir, self.new_name = category, dest_dir, new_name
        self.note, self.sim = note, sim
        self.dup_root = dup_root or dest_dir      # 같은 내용이 이미 있는지 찾아볼 범위


def digits(s):
    return re.sub(r"\D", "", s)


def list_dirs(path):
    try:
        return [d for d in os.listdir(path) if os.path.isdir(os.path.join(path, d))]
    except OSError:
        return []


def match_account_folder(bank_root, accounts):
    """계좌번호(숫자만)가 폴더명 숫자에 들어 있는 폴더. 정확히 하나일 때만 돌려준다."""
    hits = []
    for d in list_dirs(bank_root):
        if d.startswith(("카드", "_")):
            continue
        dd = digits(d)
        if len(dd) < 6:
            continue
        for a in accounts:
            if dd and (dd in a or a in dd):
                hits.append(d)
                break
    return hits[0] if len(hits) == 1 else None


def match_card_folder(bank_root, text):
    hits = []
    for d in list_dirs(bank_root):
        if not d.startswith("카드"):
            continue
        m = re.search(r"(\d{4})", d)
        if m and re.search(r"(?<!\d)%s(?![\d,.])" % m.group(1), text):
            hits.append(d)
    return hits[0] if len(hits) == 1 else None


def bank_name(rules, bank_root, folder, account, text, when, ext, orig):
    """통장내역 README 규칙: YYMMDD_은행_끝6자리_용도_거래내역_시작-종료.ext"""
    m = PERIOD_RE.search(text)
    if not m:
        a = re.search(r"조회시작일자\s*:?\s*(20\d\d)-(\d\d)-(\d\d)", text)
        b = re.search(r"조회종료일자\s*:?\s*(20\d\d)-(\d\d)-(\d\d)", text)
        if a and b:
            m = re.match(r"(\d{4})(\d\d)(\d\d)(\d{4})(\d\d)(\d\d)", "".join(a.groups() + b.groups()))
    if not (folder and m):
        return None
    parts = folder.split("_")
    idx = next((i for i, p in enumerate(parts) if len(digits(p)) >= 6), len(parts))
    span = "%s%s%s-%s%s%s" % (m.group(1)[2:], m.group(2), m.group(3),
                              m.group(4)[2:], m.group(5), m.group(6))
    tail = digits(parts[idx])[-6:] if idx < len(parts) else digits(account)[-6:]
    bits = [when.strftime("%y%m%d")] + parts[:idx] + [tail] + parts[idx + 1:] + ["거래내역", span]
    return "_".join(bits) + ext


# --- 새 계좌(agent#32): 등록 안 된 계좌의 통장 파일은 '<은행>_<계좌번호>_<용도>' 폴더를 새로 만든다 -------
# 은행 이름 · 투자사 · 공공 낱말은 ERP finance_parse.js 와 같은 기준이다(고치면 같이 고친다)
BANKS = [(r"신한", "신한"), (r"국민|KB", "국민"), (r"우리", "우리"), (r"하나", "하나"), (r"기업은행|IBK", "기업"),
         (r"농협|NH", "농협"), (r"SC제일|제일은행", "SC제일"), (r"씨티", "씨티"), (r"카카오뱅크", "카카오뱅크"),
         (r"케이뱅크", "케이뱅크"), (r"토스뱅크", "토스뱅크"), (r"우체국", "우체국"), (r"새마을", "새마을금고"),
         (r"신협", "신협"), (r"수협", "수협"), (r"부산은행", "부산"), (r"iM뱅크|대구은행", "iM뱅크"),
         (r"경남은행", "경남"), (r"광주은행", "광주"), (r"전북은행", "전북"), (r"제주은행", "제주"), (r"산업은행|KDB", "산업")]
INVESTOR_RE = re.compile(r"벤처스|벤처캐피|인베스트|투자|파트너스|캐피탈|창업기획|액셀러레이터|엑셀러레이터|엔젤|홀딩스|"
                         r"ventures|invest|capital|partners", re.I)
SELF_RE = re.compile(r"씨엠바이오|CM\s*BIO", re.I)
PUBLIC_RE = re.compile(r"정부|국고|재단|진흥|공단|공사|과제|산학|테크노|센터|협회|연구원|연구소|기술원|세라믹기술|융합원|대학|"
                       r"RCMS|보조|지원|시청|도청|군청|구청|충청|충북|중진공|중소벤처기업|보증|대출|대부|이자|결산|세무서|국세|환급")
HOLDER_RE = re.compile(r"(?:예금주(?:명)?|고객명|성명)\s*[:：,\t]?\s*([^\s,:：<>\t][^,\t\n<>]{0,30}?)"
                       r"(?:\s{2,}|\s(?:계좌|조회|통화|상품|잔액|거래|기간|일자|출력)|[,\t\n<]|$)")


def bank_of(name, text):
    for rx, n in BANKS:
        if re.search(rx, text[:3000]) or re.search(rx, name):
            return n
    return "은행"


def _cell_num(v):
    try:
        return int(round(float(str(v).replace(",", "").replace("원", "").strip() or 0)))
    except ValueError:
        return 0


def _sheet_rows(path, text):
    """통장 표를 줄 목록으로(못 읽으면 []). xls 는 xlrd, xlsx 는 openpyxl(있을 때), csv · html 은 글자로."""
    ext = os.path.splitext(path)[1].lower()
    try:
        with open(path, "rb") as f:
            data = f.read()
        if data[:4] == b"\xd0\xcf\x11\xe0":
            import xlrd
            sh = xlrd.open_workbook(file_contents=data).sheet_by_index(0)
            return [sh.row_values(r) for r in range(min(sh.nrows, 2000))]
        if data[:2] == b"PK":
            import io
            import openpyxl
            ws = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True).worksheets[0]
            return [list(r) for r in ws.iter_rows(max_row=2000, values_only=True)]
        raw = _decode(data[:2000000])
        if "<tr" in raw.lower():
            return [[_strip_tags(c).strip() for c in re.findall(r"(?is)<t[dh][^>]*>(.*?)</t[dh]>", tr)]
                    for tr in re.findall(r"(?is)<tr[^>]*>(.*?)</tr>", raw)]
        if ext in (".csv", ".txt", ".tsv"):
            return [l.split("\t" if "\t" in l else ",") for l in raw.splitlines()]
    except Exception:
        return []
    return []


def guess_purpose(path, text):
    """새 계좌의 용도: 예금주가 회사가 아니면 '개인', 투자사 입금이거나 큰 입금(1천만 원 이상) 1~2건이 입금의 대부분이면 '투자금', 아니면 '신규'."""
    h = HOLDER_RE.search(text[:3000])
    if h and h.group(1).strip() and not SELF_RE.search(h.group(1)):
        return "개인"
    rows = _sheet_rows(path, text)
    hi = next((i for i, r in enumerate(rows[:60])
               if any(re.search(r"거래일|^일자$|^날짜$", re.sub(r"\s", "", str(c or ""))) for c in r)
               and any(re.search(r"입금|맡기신", re.sub(r"\s", "", str(c or ""))) for c in r)), -1)
    if hi < 0:          # 표를 못 읽으면 글자만: 투자사 이름이 보이면 투자금
        return "투자금" if INVESTOR_RE.search(text) and not PUBLIC_RE.search(text[:200]) else "신규"
    head = [re.sub(r"\s", "", str(c or "")) for c in rows[hi]]
    ci = next((i for i, h in enumerate(head) if re.search(r"입금|맡기신", h) and not re.search(r"코드|계좌|은행|인$", h)), -1)
    txt_cols = [i for i, h in enumerate(head) if re.search(r"^내용$|기재내용|거래내용|보낸분|받는분|상대|^적요$|거래구분|^메모$|비고", h)]
    body = [r for r in rows[hi + 1:] if any(str(c or "").strip() for c in r)]
    ins = []
    for r in body:
        amt = _cell_num(r[ci]) if 0 <= ci < len(r) else 0
        words = " ".join(str(r[i] or "") for i in txt_cols if i < len(r))
        if amt > 0 and not SELF_RE.search(words) and not PUBLIC_RE.search(words):
            ins.append((amt, words))
    if any(a >= 10000000 and INVESTOR_RE.search(w) for a, w in ins):
        return "투자금"
    big, tot = [a for a, _ in ins if a >= 10000000], sum(a for a, _ in ins)
    if 1 <= len(big) <= 2 and sum(big) >= 0.8 * tot and len(body) <= 40:
        return "투자금"
    return "신규"


def new_account_folder(name, text, path, account):
    """등록 안 된 계좌의 새 폴더 이름(기존 규칙 '신한_100-038-399518_메인'을 따른다)."""
    return "%s_%s_%s" % (bank_of(name, text), account, guess_purpose(path, text))


def reference_folder(analysis_root, name):
    """'[기준 시료] NEOBONE' 처럼 이름표가 붙은 폴더와 파일명 낱말이 맞는지."""
    flat = re.sub(r"[\s_\-]", "", name).lower()
    hits = []
    for d in list_dirs(analysis_root):
        m = re.match(r"\[기준 시료\]\s*(.+)", d)
        if not m:
            continue
        key = re.sub(r"[\s_\-]", "", m.group(1)).lower()
        if len(key) >= 4 and key in flat:
            hits.append(d)
    return hits[0] if len(hits) == 1 else None


def batch_folder(analysis_root, batch):
    for d in list_dirs(analysis_root):
        if d.lower() == batch.lower():
            return d
    return None


def classify(path, rules, when=None, text=None):
    """Decision 또는 None(= 종류별 폴더로)."""
    when = when or dt.datetime.fromtimestamp(os.path.getmtime(path))
    name = os.path.basename(path)
    stem, ext = os.path.splitext(name)
    ext = ext.lower()
    is_dir = os.path.isdir(path)
    if text is None:
        text = "" if is_dir else sniff_text(path)
    blob = name + "\n" + text
    ymd = when.strftime("%y%m%d")

    def dated(n):
        return n if re.match(r"^\d{6}[_ ]", n) else "%s_%s" % (ymd, n)

    # --- 재무: 은행 거래내역 ------------------------------------------------
    bank_root = dest_path(rules, "bank", when)
    if not is_dir and ext in (".xls", ".xlsx", ".csv"):
        is_card = (re.search(r"법인이용내역|카드이용내역|이용대금", name)
                   or re.search(r"카드번호.{0,200}승인|이용대금 상세내역", text, re.S))
        is_bank = (re.search(r"거래내역|grid_exceldata", name)
                   or (re.search(r"계좌번호", text) and re.search(r"거래일|거래후 잔액", text)))
        if is_card:
            folder = match_card_folder(bank_root, text)
            return Decision("재무-카드내역", os.path.join(bank_root, folder or "_미분류_카드"),
                            dated(name), "" if folder else "카드 끝 4자리가 폴더와 안 맞음",
                            dup_root=bank_root)
        if is_bank:
            found = ACCOUNT_RE.findall(text[:1500])
            acct = found[0] if found else ""
            folder = match_account_folder(bank_root, [digits(acct)]) if acct else None
            note = ""
            if acct and not folder:       # 등록 안 된 계좌: 새 계좌 폴더를 만들어 넣는다 → 맥 드라이브 반영이 ERP에 새 통장을 자동 등록
                folder = new_account_folder(name, text, path, acct)
                note = "새 계좌 폴더 만듦(%s) — ERP 새 통장은 맥 드라이브 반영이 자동 등록" % folder.split("_")[-1]
            new = bank_name(rules, bank_root, folder, acct, text, when, ext, name) or dated(name)
            if not acct:
                note = "계좌번호를 못 읽음"
            return Decision("재무-통장내역", os.path.join(bank_root, folder or "_미분류"), new, note,
                            dup_root=bank_root)

    # --- 재무: 홈택스 목록·전자세금계산서 ----------------------------------
    if not is_dir:
        if re.search(r"NTS_eTaxInvoice|(매입|매출)\s*전자\s*(세금)?\s*계산서\s*목록", name):
            return Decision("재무-홈택스", dest_path(rules, "hometax", when),
                            "%s_홈택스_%s" % (ymd, name))
        if re.search(r"세금계산서|거래명세서|거래명세표|계산서", name) or \
                (ext in (".pdf", ".html", ".htm") and re.search(r"전자\s*세금\s*계산서", text)
                 and re.search(r"승인번호|공급가액", text)):
            return Decision("재무-계산서·명세서", dest_path(rules, "invoice", when), dated(name))
        if re.search(r"견적서|발주서|사업자등록증|통장사본|계좌사본|법인통장", name) or \
                (ext == ".pdf" and re.search(r"견\s*적\s*서|QUOTATION", text[:600])):
            return Decision("재무-구매증빙", dest_path(rules, "purchase", when), dated(name),
                            "과제별 증빙 폴더 배정은 사람이")

    # --- R&D ---------------------------------------------------------------
    analysis_root = dest_path(rules, "analysis", when)
    if re.match(r"^Elicit - ", name):
        return Decision("R&D-Elicit", dest_path(rules, "elicit", when))
    if re.search(r"experiment note", name, re.I):
        return Decision("R&D-연구일지", dest_path(rules, "labnote", when))
    if re.search(r"^\d{6}_CMBIOPHARM|CMBIOPHARM\s*[-(]|CM[_ ]?bio?pharm.*(SEM|TEM|XRD|PSA|BET|FT-?IR|ICP|TGA|EDS)",
                 name, re.I):
        return Decision("R&D-외부분석결과(KICET)", dest_path(rules, "kicet_result", when), None,
                        "배치 폴더 배정은 사람이 (묶음 결과)")
    inst = ext in rules["instrument_ext"] or is_dir
    batches = sorted({b.upper() for b in BATCH_RE.findall(name)})
    if inst and len(batches) == 1:
        folder = batch_folder(analysis_root, batches[0])
        if folder or ext in rules["sim_trigger_ext"] or is_dir:
            return Decision("R&D-분석원자료", os.path.join(analysis_root, folder or batches[0]), None,
                            "" if folder else "배치 폴더 새로 만듦",
                            sim=ext in rules["sim_trigger_ext"] or is_dir)
    if inst and len(batches) > 1:
        return Decision("R&D-분석원자료", dest_path(rules, "analysis_inbox", when), None,
                        "배치 여러 개(%s) — 배정은 사람이" % "·".join(batches))
    if inst and not is_dir:
        ref = reference_folder(analysis_root, name)
        if ref:
            return Decision("R&D-분석원자료(기준 시료)", os.path.join(analysis_root, ref), None, "",
                            sim=ext in rules["sim_trigger_ext"])
    if ext == ".pdf" and re.search(r"(?i)\bdoi\b|doi\.org|\bISSN\b|journal homepage", text) and \
            re.search(r"(?i)\babstract\b|\bkeywords?\b|cite this article|\breferences\b", text):
        return Decision("R&D-논문 원문", dest_path(rules, "paper", when), None,
                        "주제 폴더 배정은 문헌 수집(Agent 05) 반입 때")
    return None


def fallback_dir(rules, path):
    name = os.path.basename(path)
    for folder, pattern in rules.get("fallback_name", {}).items():
        if re.search(pattern, name):
            return os.path.join(rules["downloads"], folder)
    ext = os.path.splitext(path)[1].lower()
    for folder, exts in rules["fallback"].items():
        if ext in exts or "*" in exts:
            return os.path.join(rules["downloads"], folder)
    return os.path.join(rules["downloads"], "10_기타")


# ---------------------------------------------------------------- 이동 --

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def tree_files(path):
    out = []
    for base, _, files in os.walk(path):
        for fn in files:
            full = os.path.join(base, fn)
            out.append((os.path.relpath(full, path), os.path.getsize(full)))
    return sorted(out)


def unique_target(dest_dir, name):
    target = os.path.join(dest_dir, name)
    if not os.path.exists(target):
        return target
    stem, ext = os.path.splitext(name)
    for i in range(2, 1000):
        cand = os.path.join(dest_dir, "%s_%d%s" % (stem, i, ext))
        if not os.path.exists(cand):
            return cand
    raise RuntimeError("이름을 정할 수 없다: %s" % name)


def find_same_file(src, root):
    """root 아래에 src 와 내용이 같은 파일이 있으면 그 경로."""
    size, want = os.path.getsize(src), None
    for base, _, files in os.walk(root):
        for fn in files:
            full = os.path.join(base, fn)
            try:
                if os.path.getsize(full) != size:
                    continue
                want = want or sha256(src)
                if sha256(full) == want:
                    return full
            except OSError:
                continue
    return None


def park_duplicate(src, downloads):
    dup = os.path.join(downloads, DUP_DIR)
    os.makedirs(dup, exist_ok=True)
    os.replace(src, unique_target(dup, os.path.basename(src)))


def safe_move(src, dest_dir, name, downloads, dup_root=None):
    """(상태, 최종경로). 같은 내용이 이미 보관돼 있으면 원본을 중복 폴더로 옮기고 '중복'."""
    is_dir = os.path.isdir(src)
    if not is_dir and os.path.isdir(dup_root or dest_dir):
        same = find_same_file(src, dup_root or dest_dir)
        if same:
            park_duplicate(src, downloads)
            return "중복", same
    target = os.path.join(dest_dir, name)
    if is_dir and os.path.isdir(target) and tree_files(src) == tree_files(target):
        park_duplicate(src, downloads)
        return "중복", target
    os.makedirs(dest_dir, exist_ok=True)
    target = unique_target(dest_dir, name)
    same_drive = os.path.splitdrive(os.path.abspath(src))[0].lower() == \
        os.path.splitdrive(os.path.abspath(target))[0].lower()
    if same_drive:
        os.replace(src, target)
        return "이동", target
    if is_dir:
        before = tree_files(src)
        shutil.copytree(src, target)
        if tree_files(target) != before:
            raise RuntimeError("폴더 복사 확인 실패 — 원본을 남긴다: %s" % src)
        shutil.rmtree(src)
    else:
        want = sha256(src)
        shutil.copy2(src, target)
        if sha256(target) != want:
            os.remove(target)
            raise RuntimeError("복사 확인 실패 — 원본을 남긴다: %s" % src)
        os.remove(src)
    return "이동", target


def append_log(downloads, rows):
    path = os.path.join(downloads, LOG_NAME)
    new = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["일시", "원래 이름", "분류", "상태", "옮긴 곳", "비고"])
        w.writerows(rows)


def should_skip(entry, rules, now, include_fresh):
    name = entry.name
    if name.startswith(("_", ".", "~$")) or name == "desktop.ini":
        return "예약 이름"
    if entry.is_dir() and re.match(r"^\d\d_", name):
        return "종류별 폴더"
    ext = os.path.splitext(name)[1].lower()
    if ext in rules["skip_ext"]:
        return "받는 중"
    age_min = (now - entry.stat().st_mtime) / 60.0
    if entry.is_dir():
        newest = entry.stat().st_mtime
        for base, _, files in os.walk(entry.path):
            for fn in files:
                if os.path.splitext(fn)[1].lower() in rules["skip_ext"]:
                    return "받는 중"
                try:
                    newest = max(newest, os.path.getmtime(os.path.join(base, fn)))
                except OSError:
                    pass
        age_min = (now - newest) / 60.0
    if not include_fresh and rules["min_age_minutes"] > 0 and age_min < rules["min_age_minutes"]:
        return "방금 받음"
    return None


def run(rules, dry_run=False, include_fresh=False, out=print):
    downloads = rules["downloads"]
    now = dt.datetime.now()
    rows, sim_dirs, summary = [], set(), {}
    drive_ok = {k: os.path.isdir(v) for k, v in rules["roots"].items()}
    for entry in sorted(os.scandir(downloads), key=lambda e: e.name):
        if should_skip(entry, rules, now.timestamp(), include_fresh):
            continue
        when = dt.datetime.fromtimestamp(entry.stat().st_mtime)
        try:
            d = classify(entry.path, rules, when)
        except Exception as e:           # 한 파일 때문에 전체가 멈추지 않게
            d, err = None, "분류 오류 %r" % (e,)
            rows.append([now.strftime("%Y-%m-%d %H:%M"), entry.name, "오류", "남김", "", err])
            continue
        if d is None:
            if entry.is_dir():
                continue                  # 모르는 폴더는 그대로 둔다
            d = Decision("기타(종류별)", fallback_dir(rules, entry.path))
        elif not all(drive_ok.values()) and not d.dest_dir.startswith(downloads):
            rows.append([now.strftime("%Y-%m-%d %H:%M"), entry.name, d.category, "남김", "",
                         "Google Drive 가 안 붙어 있음"])
            continue
        name = d.new_name or entry.name
        summary[d.category] = summary.get(d.category, 0) + 1
        if dry_run:
            if entry.is_file() and os.path.isdir(d.dup_root) and find_same_file(entry.path, d.dup_root):
                d.note = (d.note + " · " if d.note else "") + "이미 보관됨(중복)"
            out("%-22s %s\n    → %s%s" % (d.category, entry.name, os.path.join(d.dest_dir, name),
                                           ("   [%s]" % d.note) if d.note else ""))
            continue
        try:
            status, final = safe_move(entry.path, d.dest_dir, name, downloads, d.dup_root)
        except Exception as e:
            rows.append([now.strftime("%Y-%m-%d %H:%M"), entry.name, d.category, "실패", "", repr(e)])
            continue
        rows.append([now.strftime("%Y-%m-%d %H:%M"), entry.name, d.category, status, final, d.note])
        if d.sim and status == "이동":
            sim_dirs.add(d.dest_dir)
    if rows and not dry_run:
        append_log(downloads, rows)
    out("분류 결과: " + (", ".join("%s %d" % kv for kv in sorted(summary.items())) or "옮길 것 없음"))
    return rows, sim_dirs


# ------------------------------------------------------ 시뮬레이터 연결 --

def state_dir():
    d = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~/.cache"),
                     "CMBIOPHARM", "downloads-intake")
    os.makedirs(d, exist_ok=True)
    return d


def request_sim_refresh(sim_dirs):
    """갱신 요청을 적어 둔다. 실제 실행은 run_intake.ps1 이 sim_refresh.sh 로 한다."""
    path = os.path.join(state_dir(), "sim_pending.json")
    old = []
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                old = json.load(f).get("dirs", [])
        except (ValueError, OSError):
            old = []
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"requested": dt.datetime.now().isoformat(timespec="seconds"),
                   "dirs": sorted(set(old) | set(sim_dirs))}, f, ensure_ascii=False, indent=1)
    return path


def undo(rules, n, out=print):
    path = os.path.join(rules["downloads"], LOG_NAME)
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))[1:]
    done = 0
    for row in reversed(rows):
        if done >= n:
            break
        _, orig, _, status, final, _ = (row + [""] * 6)[:6]
        if status != "이동" or not final or not os.path.exists(final):
            continue
        back = unique_target(rules["downloads"], orig)
        shutil.move(final, back)
        out("되돌림: %s" % back)
        done += 1
    return done


def main(argv=None):
    ap = argparse.ArgumentParser(description="다운로드 수신 정리 (Agent 07)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--all", action="store_true", help="방금 받은 파일도 포함")
    ap.add_argument("--undo", type=int, metavar="N")
    ap.add_argument("--inbox", help="되돌릴 수신 폴더(기본: 다운로드)")
    ap.add_argument("--rules")
    args = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    rules = load_rules(args.rules)
    if args.undo:
        if args.inbox:
            rules = dict(rules, downloads=os.path.normpath(os.path.expanduser(args.inbox)))
        print("되돌린 건수: %d" % undo(rules, args.undo))
        return 0
    rows, sim_dirs = [], set()
    for inbox in rules["inboxes"]:
        if not os.path.isdir(inbox):
            print("수신 폴더 없음, 건너뜀: %s" % inbox)
            continue
        print("== %s" % inbox)
        r, s = run(dict(rules, downloads=inbox), dry_run=args.dry_run, include_fresh=args.all)
        rows += r
        sim_dirs |= s
    if sim_dirs and rules.get("sim_hook", {}).get("enabled"):
        print("시뮬레이터 갱신 요청: %s" % request_sim_refresh(sim_dirs))
    failed = [r for r in rows if r[3] == "실패"]
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
