"""Verified v7 calculation core for the BRCA priority app (v7-fixes branch, 2026-12-02).

RESEARCH PROTOTYPE — NOT FOR CLINICAL USE
ARAŞTIRMA PROTOTİPİ — KLİNİK KULLANIM İÇİN DEĞİLDİR

Pure functions wrapping `v7_core.py` + `model_v7.json` (aggregate coefficients &
marginalization distributions only — ZERO real patient data or patient IDs).

v7 fixes over v6.2:
  - Zero missingness-indicator variables (`age_missing`, `ki67_missing` removed).
  - Blank fields (`age`, `grade`, `tnbc`, `region`) marginalize over plausible
    training-fold cohort values and return a plausible range `p_range = (p_min, p_max)`
    (never artificially shifting upward!).
  - Proper `Sex` coding (`sex='M'` maps breast cancer to `dx='male'`, fixing 2 miscoded males).
  - Step 0 policy guarantees `>= PRIORITY` for epithelial ovarian cancer (`ovarian`,
    `breast_ovary`) and male breast cancer (`male`), retaining `urg_dec -> URGENT`
    and `urg_fam -> >= PRIORITY`.
  - Trained on cleaned cohort excluding 11 template-vector artefacts (n=1,284, 167 carriers)
    with strict inside-fold imputation, scaling, Platt calibration, and lane evaluation.
  - Strictly 3 priority lanes (0 Normal / 1 Priority / 2 Urgent): NO "can wait" or
    "do not test" lane.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, Tuple

import v7_core

HERE = os.path.dirname(os.path.abspath(__file__))
M_LEGACY = json.load(open(os.path.join(HERE, "model_full_embedded.json"), encoding="utf-8"))
M_V7 = v7_core.load_v7_model(Path(HERE) / "model_v7.json")
M = M_V7
SELFTEST = M_V7["selftest_vectors_v7"]
FAMILY = list(v7_core.FAMILY_KEYS)
RULES = ("A", "B")


def sig(z: float) -> float:
    return v7_core.sigmoid(z)


def predict(v: Dict[str, Any], m: Dict[str, Any] = M_V7) -> Dict[str, Any]:
    """Calibrated v7 carrier probability with blank-field marginalization and plausible range."""
    return v7_core.predict_v7(v, m=m)


def points(v: Dict[str, Any], m: Dict[str, Any] = M_V7):
    pts = v7_core.compute_points_v7(v, m=m)
    items = [
        {"key": it["key"], "tr": it["tr"], "en": it["en"], "x": it["count"], "c": it["subtotal"]}
        for it in pts["breakdown"]
    ]
    return pts["total"], items


def lane_points(total: int, m: Dict[str, Any] = M_V7) -> int:
    P = m["points"]["points_cuts"]
    return 2 if total >= P["rapid"] else 1 if total >= P["fast"] else 0


def lane_model(p: float, m: Dict[str, Any] = M_V7) -> int:
    P = m["points"]["model_cuts"]
    return 2 if p >= P["rapid"] else 1 if p >= P["fast"] else 0


def decide(v: Dict[str, Any], p_cal: float, rule: str = "A", m: Dict[str, Any] = M_V7) -> Dict[str, Any]:
    """Queue lane 0 normal / 1 priority / 2 urgent with v7 Step 0 overrides (ovarian & male >= PRIORITY)."""
    assert rule in RULES
    res = v7_core.decide_v7(v, rule=rule, m=m)
    ln = res["lanes"]
    total, items = points(v, m)
    raised_by = []
    if ln["final_lane"] > ln["model_lane"]:
        if rule == "A" and ln["points_lane"] > ln["model_lane"] and ln["points_lane"] == ln["final_lane"]:
            raised_by.append("card")
        if res["inputs"]["urg_dec"]:
            raised_by.append("urg_dec")
        if res["inputs"]["urg_fam"] and ln["final_lane"] >= 1:
            raised_by.append("urg_fam")
        if res["inputs"]["dx"] in ("ovarian", "breast_ovary"):
            raised_by.append("step0_ovarian")
        if res["inputs"]["dx"] == "male" or res["inputs"]["sex"] == "M":
            raised_by.append("step0_male")
    return dict(
        total=total,
        items=items,
        pl=ln["points_lane"],
        ml=ln["model_lane"],
        urg=ln["step0_lane"],
        lane=ln["final_lane"],
        rapid=ln["rapid_first_test"],
        raised_by=raised_by,
        step0_reasons_tr=ln["step0_reasons_tr"],
        step0_reasons_en=ln["step0_reasons_en"],
        brca2_warning=res["brca2_warning"],
        rule=rule,
    )


def one_in_n(p: float) -> int:
    return max(1, round(1.0 / max(p, 1e-9)))


def percentile(p: float, m: Dict[str, Any] = M_V7) -> int:
    q = m["score_percentiles"]
    i = 0
    while i < len(q) - 1 and q[i + 1] <= p:
        i += 1
    if i >= len(q) - 1:
        return 100
    f = (p - q[i]) / ((q[i + 1] - q[i]) or 1)
    return round((i + min(1, max(0, f))) * 5)


def selftest(m: Dict[str, Any] = M_V7, vectors=None, tol: float = 1e-9) -> Tuple[int, int]:
    if vectors is None:
        return v7_core.selftest_v7(m=m, tol=tol)
    ok = sum(abs(predict(c["inputs"], m)["p_cal"] - c["p_cal"]) < tol for c in vectors)
    return ok, len(vectors)


def summary(rule: str = "A") -> Dict[str, Any]:
    if rule not in RULES:
        raise ValueError("Unknown decision rule")
    val = M_V7["validation_v7_full_1284"]
    lanes = val["lanes"]
    pol_key = "lanes_combined_with_step0" if rule == "A" else "lanes_model_with_step0"
    pol = lanes[pol_key]
    mod = lanes["lanes_model_with_step0"]
    return dict(
        n=M_V7["n"],
        n_pos=M_V7["n_pos"],
        n_breast=M_V7["n_breast"],
        n_ovary=M_V7["n_ovary"],
        prevalence=M_V7["prevalence"],
        year_min=1988,
        year_max=2020,
        moved=pol["prioritised_share"]["mean"],
        covered=pol["carriers_prioritised"]["mean"],
        moved_model=mod["prioritised_share"]["mean"],
        covered_model=mod["carriers_prioritised"]["mean"],
        t_moved=M_LEGACY["points"]["combined"]["temporal"]["combined"]["prioritised_share"],
        t_covered=M_LEGACY["points"]["combined"]["temporal"]["combined"]["carriers_prioritised"],
        build="v7.0-fixes-2026-12-02",
    )
