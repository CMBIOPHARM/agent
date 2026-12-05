# -*- coding: utf-8 -*-
"""claude_login_check 시험 — claude CLI · 키체인 없이 돈다.  python3 -m unittest tests/test_claude_login_check.py"""
import datetime as dt
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import claude_login_check as c  # noqa: E402

KST = c.KST
ST = '{"loggedIn": true, "loginExpiresAt": "2026-12-10T19:01:06.057Z", "email": "x@y.z"}'   # = 12-11 04:01 KST


def at(day, hour=7):
    return dt.datetime(2026, 12, day, hour, 0, tzinfo=KST)


class Expiry(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.tok = os.path.join(self.d, "t.txt")
        self.exp = os.path.join(self.d, "t.expires")

    def items(self, now):
        return c.checks(now=now, status_json=ST, token_path=self.tok, expires_path=self.exp)

    def test_warn_from_three_days_before(self):
        self.assertEqual(c.banner(self.items(at(7)), False, now=at(7)), "")          # D-4: 조용
        b = c.banner(self.items(at(8)), False, now=at(8))                              # D-3: 경고
        self.assertIn("만료 D-3", b)
        self.assertIn("2026-12-11 04:01 KST", b)
        self.assertIn("claude auth login", b)
        self.assertIn("오늘 만료", c.banner(self.items(at(11, 2)), False, now=at(11, 2)))
        self.assertIn("만료됨", c.banner(self.items(at(11, 9)), False, now=at(11, 9)))
        self.assertIn("만료됨", c.banner(self.items(at(13)), False, now=at(13)))

    def test_no_personal_info(self):
        out = c.banner(self.items(at(9)), False, now=at(9)) + c.line(self.items(at(9)))
        self.assertNotIn("x@y.z", out)

    def test_token_file_estimate_and_sidecar(self):
        open(self.tok, "w").close()
        old = (at(1) - dt.timedelta(days=364)).timestamp()
        os.utime(self.tok, (old, old))                                                 # 저장 364일 전 → 12-02 만료 추정
        it = self.items(at(1))
        tok = [i for i in it if "토큰" in i[0]][0]
        self.assertTrue(tok[3])
        self.assertEqual(tok[1].date(), dt.date(2026, 12, 2))
        self.assertIn("(추정)", c.banner(it, True, now=at(1)))
        with open(self.exp, "w") as fh:
            fh.write("2027-12-01\n")
        tok = [i for i in self.items(at(1)) if "토큰" in i[0]][0]
        self.assertEqual((tok[1].date(), tok[3]), (dt.date(2027, 12, 1), False))

    def test_line_and_bad_status(self):
        self.assertIn("D-3", c.line(self.items(at(8))))
        self.assertEqual(c.checks(now=at(8), status_json="not json", token_path=self.tok, expires_path=self.exp), [])
        self.assertIn("확인 못 함", c.line([]))


if __name__ == "__main__":
    unittest.main()
