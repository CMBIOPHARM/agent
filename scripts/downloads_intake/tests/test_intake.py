# -*- coding: utf-8 -*-
"""cd scripts/downloads_intake && python -m unittest discover -s tests"""
import datetime as dt
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import intake  # noqa: E402

WHEN = dt.datetime(2026, 12, 4, 9, 0)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        r = self.tmp.name
        self.dl = os.path.join(r, "Downloads")
        self.my, self.sh = os.path.join(r, "my"), os.path.join(r, "shared")
        self.kb = os.path.join(self.sh, "kb")
        for d in (self.dl,
                  os.path.join(self.my, "10. 통장내역", "신한_100-038-399518_메인"),
                  os.path.join(self.my, "10. 통장내역", "카드_신한4230_법인"),
                  os.path.join(self.kb, "Analysis_Raw", "261130A"),
                  os.path.join(self.kb, "Analysis_Raw", "[기준 시료] NEOBONE")):
            os.makedirs(d)
        self.rules = intake.load_rules()
        self.rules["downloads"] = self.dl
        self.rules["roots"] = {"my": self.my, "shared": self.sh, "kb": self.kb}
        self.rules["min_age_minutes"] = 0

    def tearDown(self):
        self.tmp.cleanup()

    def put(self, name, text="x"):
        p = os.path.join(self.dl, name)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
        return p

    def cls(self, name, text="x"):
        return intake.classify(self.put(name, text), self.rules, WHEN)


class Classify(Base):
    def test_bank_statement_goes_to_account_folder_with_rule_name(self):
        d = self.cls("신한은행_거래내역조회_1.xls",
                     "<table>계좌번호 100-038-399518 조회기간 2026.10.06 ~ 2026.10.26 거래일자 잔액</table>")
        self.assertEqual(d.category, "재무-통장내역")
        self.assertTrue(d.dest_dir.endswith("신한_100-038-399518_메인"))
        self.assertEqual(d.new_name, "261204_신한_399518_메인_거래내역_261006-261026.xls")

    def test_unknown_account_goes_to_unsorted(self):
        d = self.cls("거래내역조회.xls", "계좌번호 999-888-777666 거래일자")
        self.assertTrue(d.dest_dir.endswith("_미분류"))
        self.assertIn("폴더 없음", d.note)

    def test_card_statement(self):
        d = self.cls("법인이용내역(전체)_회계양식.xls", "카드번호 결제계좌번호 승인번호 4902-98**-****-4230")
        self.assertEqual(d.category, "재무-카드내역")
        self.assertTrue(d.dest_dir.endswith("카드_신한4230_법인"))

    def test_html_chat_page_mentioning_accounts_is_not_bank(self):
        self.assertIsNone(self.cls("투자 시너지 - Claude.html", "계좌번호 거래내역 잔액 입금"))

    def test_hometax(self):
        self.assertEqual(self.cls("NTS_eTaxInvoice (3).html").category, "재무-홈택스")
        d = self.cls("매입전자세금계산서목록(1~15).xls")
        self.assertEqual(d.new_name, "261204_홈택스_매입전자세금계산서목록(1~15).xls")

    def test_invoice_and_quote(self):
        self.assertEqual(self.cls("거래명세서 (20261201).pdf").category, "재무-계산서·명세서")
        self.assertEqual(self.cls("견적서(씨엠바이오팜)_TJ261117.pdf").category, "재무-구매증빙")

    def test_batch_raw_triggers_sim(self):
        d = self.cls("261130A_PSA.xlsx")
        self.assertEqual(d.category, "R&D-분석원자료")
        self.assertTrue(d.dest_dir.endswith("261130A"))
        self.assertTrue(d.sim)

    def test_quote_number_is_not_a_batch(self):
        d = self.cls("자료_TJ261117(KZ25).pdf")
        self.assertIsNone(d)

    def test_batch_pdf_without_folder_stays(self):
        self.assertIsNone(self.cls("270101Z.pdf"))

    def test_reference_sample(self):
        d = self.cls("neobone_PSA.xlsx")
        self.assertTrue(d.dest_dir.endswith("[기준 시료] NEOBONE"))

    def test_kicet_bundle_and_elicit(self):
        self.assertEqual(self.cls("261127_CMBIOPHARM (ICP-OES 5건 재분석).pdf").category,
                         "R&D-외부분석결과(KICET)")
        self.assertEqual(self.cls("Elicit - Spray Drying.xlsx").category, "R&D-Elicit")

    def test_plain_file_falls_back(self):
        self.assertIsNone(self.cls("회의메모.txt"))


class Move(Base):
    def test_run_moves_logs_and_requests_nothing_destructive(self):
        self.put("261130A_XRD.txt", "2theta")
        self.put("아무거나.pdf")
        rows, sim = intake.run(self.rules, out=lambda *_: None)
        self.assertTrue(os.path.isfile(os.path.join(self.kb, "Analysis_Raw", "261130A", "261130A_XRD.txt")))
        self.assertTrue(os.path.isfile(os.path.join(self.dl, "01_PDF", "아무거나.pdf")))
        self.assertEqual(len(sim), 1)
        self.assertTrue(os.path.isfile(os.path.join(self.dl, intake.LOG_NAME)))

    def test_same_content_is_parked_not_duplicated(self):
        dest = os.path.join(self.kb, "Analysis_Raw", "261130A")
        with open(os.path.join(dest, "다른이름.txt"), "w", encoding="utf-8") as f:
            f.write("same")
        self.put("261130A_XRD.txt", "same")
        rows, sim = intake.run(self.rules, out=lambda *_: None)
        self.assertEqual(rows[0][3], "중복")
        self.assertEqual(os.listdir(dest), ["다른이름.txt"])
        self.assertEqual(os.listdir(os.path.join(self.dl, intake.DUP_DIR)), ["261130A_XRD.txt"])
        self.assertFalse(sim)

    def test_name_clash_with_different_content_keeps_both(self):
        dest = os.path.join(self.kb, "Analysis_Raw", "261130A")
        with open(os.path.join(dest, "261130A_XRD.txt"), "w", encoding="utf-8") as f:
            f.write("old")
        self.put("261130A_XRD.txt", "new")
        intake.run(self.rules, out=lambda *_: None)
        self.assertEqual(sorted(os.listdir(dest)), ["261130A_XRD.txt", "261130A_XRD_2.txt"])

    def test_skips_partial_downloads_reserved_and_fresh(self):
        self.put("받는중.crdownload")
        self.put("_메모.txt")
        os.makedirs(os.path.join(self.dl, "01_PDF"))
        self.rules["min_age_minutes"] = 60
        self.put("방금.pdf")
        rows, _ = intake.run(self.rules, out=lambda *_: None)
        self.assertEqual(rows, [])
        self.assertTrue(os.path.exists(os.path.join(self.dl, "방금.pdf")))

    def test_dry_run_moves_nothing(self):
        self.put("261130A_XRD.txt")
        intake.run(self.rules, dry_run=True, out=lambda *_: None)
        self.assertTrue(os.path.exists(os.path.join(self.dl, "261130A_XRD.txt")))

    def test_undo(self):
        self.put("261130A_XRD.txt")
        intake.run(self.rules, out=lambda *_: None)
        self.assertEqual(intake.undo(self.rules, 5, out=lambda *_: None), 1)
        self.assertTrue(os.path.exists(os.path.join(self.dl, "261130A_XRD.txt")))


if __name__ == "__main__":
    unittest.main()


class Inboxes(Base):
    def test_call_recording_goes_to_its_own_folder(self):
        p = self.put("통화 녹음 세무사 실장님_261201_134857.txt", "통화 내용")
        self.assertIsNone(intake.classify(p, self.rules, WHEN))
        self.assertTrue(intake.fallback_dir(self.rules, p).endswith("11_통화녹음"))

    def test_kakao_inbox_sorted_with_own_log(self):
        kakao = os.path.join(self.tmp.name, "카카오톡 받은 파일")
        os.makedirs(kakao)
        with open(os.path.join(kakao, "261130A_PSA.xlsx"), "w") as f:
            f.write("x")
        with open(os.path.join(kakao, "메모.docx"), "w") as f:
            f.write("y")
        rows, sim = intake.run(dict(self.rules, downloads=kakao), out=lambda *a: None)
        self.assertTrue(os.path.exists(os.path.join(self.kb, "Analysis_Raw", "261130A", "261130A_PSA.xlsx")))
        self.assertTrue(os.path.exists(os.path.join(kakao, "02_한글_워드", "메모.docx")))
        self.assertTrue(os.path.exists(os.path.join(kakao, intake.LOG_NAME)))
        self.assertFalse(os.path.exists(os.path.join(self.dl, intake.LOG_NAME)))
        self.assertTrue(sim)

    def test_load_rules_lists_downloads_first(self):
        r = intake.load_rules()
        self.assertEqual(r["inboxes"][0], r["downloads"])
        self.assertTrue(any(x.endswith("카카오톡 받은 파일") for x in r["inboxes"]))
