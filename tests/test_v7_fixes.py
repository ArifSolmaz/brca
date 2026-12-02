"""Automated tests for the `v7-fixes` branch of the `brca` Streamlit app."""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import brca_core as core


def _node_html(n) -> str:
    try:
        return str(n.value)
    except AttributeError:
        return str(getattr(n.proto, "body", ""))


def _html(at) -> str:
    return "\n".join(_node_html(n) for n in at if n.type == "html")


def _result(at) -> str:
    return next(_node_html(n) for n in at if n.type == "html" and "id='sonuc'" in _node_html(n))


class TestV7FixesBranch(unittest.TestCase):
    def _start(self, lang: str = "en", rule: str = "A"):
        at = AppTest.from_file(str(REPO / "app.py"), default_timeout=30)
        at.session_state["auth"] = True
        at.session_state["lang_sel"] = lang
        at.query_params["rule"] = rule
        at.run()
        self.assertFalse(at.exception, [e.message for e in at.exception])
        return at

    def test_v7_selftest_47_and_no_missingness_indicators(self):
        ok, total = core.selftest()
        self.assertEqual((ok, total), (47, 47))
        for k in core.M["coef"]:
            self.assertNotIn("missing", k.lower())
        self.assertLess(core.M["coef"]["grade=g1"], 0.0)
        self.assertGreater(core.M["coef"]["grade=g3"], 0.0)

    def test_blank_fields_marginalize_and_show_range_without_upward_shift(self):
        base = {"sex": "F", "dx": "breast", "age": 50, "grade": "g2", "tnbc": 0, "region": "marmara"}
        p_g1 = core.predict({**base, "grade": "g1"})["p_cal"]
        p_g3 = core.predict({**base, "grade": "g3"})["p_cal"]
        r_blank = core.predict({**base, "grade": None})
        self.assertTrue(r_blank["has_blank_fields"])
        self.assertGreater(r_blank["p_cal"], p_g1)
        self.assertLess(r_blank["p_cal"], p_g3)

        at = self._start("en")
        res = _result(at)
        self.assertIn("Plausible range for blank field(s)", res)
        self.assertIn("data-testid='pcal'", res)
        self.assertNotIn("TEST CAN BE SKIPPED", _html(at))

    def test_male_breast_cancer_step0_priority_in_app(self):
        at = self._start("en")
        at.segmented_control(key="sex").set_value("M").run()
        self.assertFalse(at.exception)
        res = _result(at)
        self.assertIn("PRIORITY", res)
        self.assertIn("Male breast cancer (Step 0 rule)", res)
        self.assertIn("BRCA2 LIMITATION WARNING", res)

    def test_ovarian_cancer_step0_priority_in_app(self):
        at = self._start("en")
        at.pills(key="dx").set_value("ovarian").run()
        self.assertFalse(at.exception)
        res = _result(at)
        self.assertIn("PRIORITY", res)
        self.assertIn("Epithelial ovarian cancer (Step 0 rule)", res)

    def test_password_gate_preserved(self):
        with patch.dict(os.environ, {"BRCA_NO_PASSWORD": "", "BRCA_APP_PASSWORD": "synthetic-test-password"}):
            at = AppTest.from_file(str(REPO / "app.py"), default_timeout=30).run()
        self.assertFalse(at.exception)
        self.assertEqual(len(at.dataframe), 0)


if __name__ == "__main__":
    unittest.main()
