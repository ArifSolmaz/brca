"""Calculator core for model v7 (2026-12-02). Pure functions, no Streamlit.

The calculator page uses this module. The research, model-details, model-guide and
capacity pages keep using brca_core.py (frozen, approved v6.2) because their evidence
files and audits were produced with that model.

v7 differences from v6.2 (details: antigravity_v7_2026-12/V7_CHANGELOG.md on Drive):
- no missing-value indicator variables; Ki-67 is not used;
- blank grade / triple-negative / region are averaged over their cohort distribution,
  and the range of possible values is returned;
- male patients coded from the Sex column; 11 template-artefact samples excluded (n = 1,284);
- Step 0: ovarian (incl. breast + ovarian) and male breast cancer -> at least priority.
"""
import os
from pathlib import Path

import v7_core

HERE = os.path.dirname(os.path.abspath(__file__))
M = v7_core.load_v7_model(Path(HERE) / "model_v7.json")
FAMILY = list(v7_core.FAMILY_KEYS)
RULES = ("A", "B")
BUILD = "v7.0 · 2026-12-02"


def predict(v):
    """v: age (required, years), dx, grade|None, tnbc 0/1|None, region|None, family counts, urg_dec, urg_fam."""
    if v.get("age") is None:
        raise ValueError("age is required")
    return v7_core.predict_v7(v, m=M)


def decide(v, rule="A"):
    """Lane 0 normal / 1 priority / 2 urgent; same decision logic as v6.2 rule A/B plus the v7 Step 0 rules."""
    if rule not in RULES:
        raise ValueError("Unknown decision rule")
    r = v7_core.decide_v7(v, rule=rule, m=M)
    ln, vin = r["lanes"], r["inputs"]
    items = [{"key": it["key"], "tr": it["tr"], "en": it["en"], "x": it["count"], "c": it["subtotal"]}
             for it in r["points"]["breakdown"]]
    step0 = []
    if vin["urg_dec"]:
        step0.append("urg_dec")
    if vin["urg_fam"]:
        step0.append("urg_fam")
    if vin["dx"] in ("ovarian", "breast_ovary"):
        step0.append("ovarian")
    if vin["dx"] == "male":
        step0.append("male")
    return dict(total=r["points"]["total"], items=items, pl=ln["points_lane"], ml=ln["model_lane"],
                step0_lane=ln["step0_lane"], step0=step0, lane=ln["final_lane"], rapid=ln["rapid_first_test"], rule=rule)


def one_in_n(p):
    return max(1, round(1 / max(p, 1e-9)))


def percentile(p):
    q = M["score_percentiles"]; i = 0
    while i < len(q) - 1 and q[i + 1] <= p:
        i += 1
    if i >= len(q) - 1:
        return 100
    f = (p - q[i]) / ((q[i + 1] - q[i]) or 1)
    return round((i + min(1, max(0, f))) * 5)


def selftest(tol=1e-9):
    return v7_core.selftest_v7(m=M, tol=tol)


def summary(rule="A"):
    """Aggregate nested-CV numbers for the page (all from model_v7.json)."""
    if rule not in RULES:
        raise ValueError("Unknown decision rule")
    val = M["validation_v7_full_1284"]
    pol = val["lanes"]["lanes_combined_with_step0" if rule == "A" else "lanes_model_with_step0"]
    return dict(n=M["n"], n_pos=M["n_pos"], n_breast=M["n_breast"], n_ovary=M["n_ovary"], prevalence=M["prevalence"],
                year_min=1988, year_max=2020, moved=pol["prioritised_share"]["mean"], covered=pol["carriers_prioritised"]["mean"],
                auc=val["auc_per_repeat_mean"], build=BUILD)
