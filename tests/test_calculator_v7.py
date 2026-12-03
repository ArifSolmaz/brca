"""Calculator page with model v7: inputs, blank fields, Step 0 rules, paper card."""
from pathlib import Path
import unittest

from streamlit.testing.v1 import AppTest

import core_v7 as calc

APP = Path(__file__).resolve().parents[1] / 'app.py'


def html(at):
    return '\n'.join(n.value for n in at if n.type == 'html')


def result(at):
    return next(n.value for n in at if n.type == 'html' and "id='sonuc'" in n.value)


class CoreV7Tests(unittest.TestCase):
    def test_selftest(self):
        self.assertEqual(calc.selftest(), (47, 47))

    def test_age_required(self):
        with self.assertRaises(ValueError):
            calc.predict(dict(age=None, dx='breast'))

    def test_blank_fields_average_not_raise(self):
        known = [calc.predict(dict(age=62, dx='breast', grade=g, tnbc=0, region='marmara'))['p_cal'] for g in ('g1', 'g2', 'g3')]
        blank = calc.predict(dict(age=62, dx='breast', grade=None, tnbc=0, region='marmara'))
        self.assertTrue(min(known) <= blank['p_cal'] <= max(known))
        self.assertAlmostEqual(blank['p_range'][0], min(known), places=12)
        self.assertAlmostEqual(blank['p_range'][1], max(known), places=12)
        self.assertEqual(blank['blank_fields'], ['grade'])

    def test_grade_order(self):
        p = [calc.predict(dict(age=50, dx='breast', grade=g, tnbc=0, region='marmara'))['p_cal'] for g in ('g1', 'g2', 'g3')]
        self.assertLess(p[0], p[1]); self.assertLess(p[1], p[2])

    def test_step0_ovarian_and_male_at_least_priority(self):
        for dx in ('ovarian', 'breast_ovary', 'male'):
            d = calc.decide(dict(age=80, dx=dx, grade='g1', tnbc=0, region='mediterranean'))
            self.assertGreaterEqual(d['lane'], 1, dx)

    def test_never_a_skip_lane(self):
        d = calc.decide(dict(age=90, dx='breast', grade='g1', tnbc=0, region='mediterranean'))
        self.assertEqual(d['lane'], 0)

    def test_summary_is_v7(self):
        s = calc.summary('A')
        self.assertEqual((s['n'], s['n_pos']), (1284, 167))


class CalculatorPageV7Tests(unittest.TestCase):
    def start(self, lang='en'):
        at = AppTest.from_file(str(APP), default_timeout=30)
        at.session_state['auth'] = True
        at.session_state['lang_sel'] = lang
        at.run()
        self.assertFalse(at.exception, [e.message for e in at.exception])
        return at

    def test_no_result_without_age_and_no_ki67(self):
        for lang in ('tr', 'en'):
            at = self.start(lang)
            self.assertNotIn("data-testid='pcal'", html(at))
            self.assertNotIn('ki67', [w.key for w in at.number_input])

    def test_blank_fields_show_range(self):
        at = self.start()
        at.number_input(key='age').set_value(62).run()
        r = result(at)
        self.assertIn("data-testid='pcal'", r)
        self.assertIn('could be', r)
        at.segmented_control(key='grade').set_value('g2').run()
        at.segmented_control(key='tnbc').set_value('no').run()
        at.selectbox(key='region').set_value('marmara').run()
        self.assertFalse(at.exception)
        self.assertNotIn('could be', result(at))

    def test_example_matches_core(self):
        at = self.start()
        at.button(key='btn_example').click().run()
        p = calc.predict(dict(age=38, dx='breast', grade='g3', tnbc=1, region='marmara', fdr_breast_lt40=1))['p_cal']
        self.assertIn(f"{100 * p:.1f}%", result(at))
        self.assertIn('URGENT', result(at))

    def test_ovarian_and_male_priority_on_page(self):
        for dx, why in (('ovarian', 'Ovarian cancer (Step 0)'), ('male', 'Male breast cancer (Step 0)')):
            at = self.start()
            at.number_input(key='age').set_value(85).run()
            at.pills(key='dx').set_value(dx).run()
            self.assertFalse(at.exception)
            r = result(at)
            self.assertIn('PRIORITY', r)
            self.assertIn(why, r)

    def test_paper_card_is_v7(self):
        pdf = Path(__file__).resolve().parents[1] / 'assets' / 'BRCA_Oncelik_Algoritmasi_v7_TR.pdf'
        self.assertTrue(pdf.exists())
        at = self.start()
        self.assertIn('12 items', html(at))

    def test_family_guidance_box(self):
        for lang, h, key in (('tr', 'Sonuç pozitif çıkarsa', 'hedefli test'), ('en', 'If the result is positive', 'targeted test')):
            at = self.start(lang)
            at.number_input(key='age').set_value(45).run()
            exp = [e for e in at.expander if e.label.startswith(h)]
            self.assertEqual(len(exp), 1, lang)
            self.assertIn(key, ' '.join(m.value for m in exp[0].markdown))
            self.assertNotIn('%', ''.join(m.value for m in exp[0].markdown).replace('%50', '').replace('50%', ''))

    def test_model_page_shows_v7_first(self):
        at = AppTest.from_file(str(APP), default_timeout=60)
        at.session_state['auth'] = True
        at.session_state['lang_sel'] = 'en'
        at.session_state['app_view'] = 'model'
        at.run()
        self.assertFalse(at.exception)
        heads = [h.value for h in at.subheader]
        self.assertTrue(heads[0].startswith('The model the calculator uses now: v7'), heads[:3])
        self.assertIn('0.76', ' '.join(str(t.value) for t in at.table))

    def test_v62_pages_are_labelled(self):
        for view in ('research', 'guide'):
            at = AppTest.from_file(str(APP), default_timeout=30)
            at.session_state['auth'] = True
            at.session_state['lang_sel'] = 'en'
            at.session_state['app_view'] = view
            at.run()
            self.assertFalse(at.exception, view)
            self.assertTrue(any('approved v6.2 model' in i.value for i in at.info), view)


if __name__ == '__main__':
    unittest.main()
