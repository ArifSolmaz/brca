"""Pure-Python BRCA1/2 v7 Pre-Test Carrier Probability & Triage Engine.

RESEARCH PROTOTYPE — NOT FOR CLINICAL USE
ARAŞTIRMA PROTOTİPİ — KLİNİK KULLANIM İÇİN DEĞİLDİR

Key v7 improvements over v6.2:
  1. ZERO missingness-indicator variables (`age_missing`, `ki67_missing` removed).
  2. Blank-field marginalization: when `age`, `grade`, `tnbc`, or `region` is left
     blank (`None` / `"unknown"`), computes the weighted average calibrated probability
     over plausible cohort values AND returns the plausible range `[p_min, p_max]`.
     Leaving a field blank NEVER artificially shifts the score upward!
  3. Proper `Sex` handling: `sex == "M"` always maps breast cancer to `dx == "male"`
     (fixing the v6.2 bug where 2/15 male breast cancer patients were miscoded as female).
  4. Step 0 clinical policy:
       - Treatment / surgery decision waiting -> URGENT (lane 2)
       - Documented familial P/LP variant (not VUS) -> at least PRIORITY (lane >= 1)
       - Epithelial ovarian cancer (`ovarian`, `breast_ovary`) -> at least PRIORITY (lane >= 1)
       - Male breast cancer (`male` / `sex == "M"`) -> at least PRIORITY (lane >= 1)
  5. Hard clinical safety invariant: NO "can wait" / "do not test" / "skip test" lane.
     Every eligible patient receives full NGS + large deletion/duplication analysis.
"""

from __future__ import annotations

import itertools
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


PROTOTYPE_BANNER_EN = "RESEARCH PROTOTYPE — NOT FOR CLINICAL USE"
PROTOTYPE_BANNER_TR = "ARAŞTIRMA PROTOTİPİ — KLİNİK KULLANIM İÇİN DEĞİLDİR"
PROTOTYPE_BANNER_BILINGUAL = f"{PROTOTYPE_BANNER_EN} / {PROTOTYPE_BANNER_TR}"

HERE = Path(__file__).resolve().parent
MODEL_CANDIDATES = [
    HERE / "model_v7.json",
    HERE.parent / "v7_outputs" / "model_v7.json",
]

FAMILY_KEYS = [
    "fdr_breast_lt40",
    "fdr_breast_ge40",
    "sdr_breast_lt40",
    "sdr_breast_ge40",
    "tdr_breast",
    "fdr_ovary",
    "sdr_ovary",
    "fdr_other",
]

LANE_META = {
    0: {
        "code": "normal",
        "color": "blue",
        "tr_title": "NORMAL SIRA — Standart Tam Test",
        "en_title": "NORMAL QUEUE — Standard Full Test",
        "tr_action": (
            "Tam genetik test (BRCA1/2 dizileme + büyük delesyon/duplikasyon analizi) olağan sırada yapılır. "
            "Bu şerit ASLA 'test etmeyin' veya 'bekleyebilir' anlamına gelmez."
        ),
        "en_action": (
            "Full genetic testing (BRCA1/2 sequencing + large deletion/duplication analysis) proceeds on the "
            "standard queue. This lane NEVER means 'do not test' or 'can wait'."
        ),
    },
    1: {
        "code": "priority",
        "color": "orange",
        "tr_title": "ÖNCELİKLİ — Hızlı Şerit",
        "en_title": "PRIORITY — Fast Lane",
        "tr_action": (
            "Tam genetik test (BRCA1/2 dizileme + büyük delesyon/duplikasyon analizi) sıranın önüne alınır."
        ),
        "en_action": (
            "Full genetic testing (BRCA1/2 sequencing + large deletion/duplication analysis) moves to the front of the queue."
        ),
    },
    2: {
        "code": "urgent",
        "color": "red",
        "tr_title": "ACİL — Hızlı Şerit + Hızlı İlk Test",
        "en_title": "URGENT — Fast Lane + Rapid First Test",
        "tr_action": (
            "Tam genetik test (NGS + MLPA/del-dup) hemen istenir; paralel hızlı ilk test "
            "(BRCA1 MLPA + c.5266dupC) başlatılır. Hızlı test negatifse hiçbir şey dışlanmaz; tam test sürer."
        ),
        "en_action": (
            "Full genetic testing (NGS + MLPA/del-dup) is requested immediately; a parallel rapid first test "
            "(BRCA1 MLPA + c.5266dupC) is initiated. A negative rapid test NEVER rules out BRCA1/2; full testing continues."
        ),
    },
}


def load_v7_model(path: Optional[Path] = None) -> Dict[str, Any]:
    if path is not None:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    for cand in MODEL_CANDIDATES:
        if cand.exists():
            return json.loads(cand.read_text(encoding="utf-8"))
    raise FileNotFoundError(
        "model_v7.json not found. Run `python scripts/train_and_compare_v7.py` first."
    )


def sigmoid(z: float) -> float:
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    ez = math.exp(z)
    return ez / (1.0 + ez)


def normalize_v7_inputs(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize clinical inputs for v7, respecting explicit `sex` and preserving blank (`None`) fields."""
    sex_raw = str(raw.get("sex", "") or "").strip().upper()
    dx_raw = str(raw.get("dx", "breast") or "breast").strip().lower()

    if dx_raw not in ("breast", "bilateral", "breast_ovary", "male", "ovarian"):
        raise ValueError(f"Unsupported dx: {dx_raw}")

    # Proper Sex coding: male sex always routes breast diagnoses to dx='male'
    if sex_raw in ("M", "MALE", "ERKEK") and dx_raw in ("breast", "bilateral"):
        dx = "male"
        sex = "M"
    elif dx_raw == "male":
        dx = "male"
        sex = "M"
    else:
        dx = dx_raw
        sex = "F"

    is_ovarian = dx == "ovarian"

    # Age: allow None (blank -> marginalized!)
    age_raw = raw.get("age", None)
    if age_raw is None or str(age_raw).strip() == "":
        age: Optional[float] = None
    else:
        age = max(18.0, min(95.0, float(age_raw)))

    # Grade: allow None / 'unknown' (blank -> marginalized!)
    grade_raw = raw.get("grade", None)
    if grade_raw is None or str(grade_raw).strip().lower() in ("", "unknown", "none", "bilinmiyor"):
        grade: Optional[str] = None
    else:
        g_norm = str(grade_raw).strip().lower()
        if g_norm not in ("g1", "g2", "g3"):
            raise ValueError(f"Unsupported grade: {grade_raw}")
        grade = g_norm

    # TNBC: disabled (0) for ovarian; allow None / 'unknown' for breast (marginalized!)
    if is_ovarian:
        tnbc: Optional[int] = 0
    else:
        t_raw = raw.get("tnbc", None)
        if t_raw is None or str(t_raw).strip().lower() in ("", "unknown", "none", "bilinmiyor"):
            tnbc = None
        else:
            tnbc = int(bool(int(t_raw))) if isinstance(t_raw, (int, float)) else (1 if str(t_raw).lower() in ("1", "true", "yes", "tnbc") else 0)

    # Region: allow None / 'unknown' (blank -> marginalized over empirical regions!)
    reg_raw = raw.get("region", None)
    if reg_raw is None or str(reg_raw).strip().lower() in ("", "unknown", "none", "bilinmiyor", "unspecified"):
        region: Optional[str] = None
    else:
        region = str(reg_raw).strip().lower()

    fam = {k: max(0, min(10, int(raw.get(k, 0) or 0))) for k in FAMILY_KEYS}

    return {
        "sex": sex,
        "dx": dx,
        "age": age,
        "grade": grade,
        "tnbc": tnbc,
        "region": region,
        "urg_dec": bool(raw.get("urg_dec", False)),
        "urg_fam": bool(raw.get("urg_fam", False)),
        **fam,
    }


def _score_complete_profile(
    age: float,
    dx: str,
    grade: str,
    tnbc: int,
    region: str,
    fam: Dict[str, int],
    m: Dict[str, Any],
) -> Tuple[float, float, float]:
    """Exact raw linear score + calibrated probability for a complete (non-blank) v7 input profile."""
    coef = m["coef"]
    z = float(m["intercept"]) + coef["age"] * float(age)
    for k in FAMILY_KEYS:
        z += coef[k] * float(fam[k])
    z += coef["tnbc"] * float(0 if dx == "ovarian" else tnbc)
    z += coef.get(f"dx={dx}", 0.0)
    z += coef.get(f"grade={grade}", 0.0)
    z += coef.get(f"region={region}", 0.0)
    p_raw = sigmoid(z)
    p_cal = sigmoid(m["platt"]["a"] + m["platt"]["b"] * z)
    return z, p_raw, p_cal


def predict_v7(raw_inputs: Dict[str, Any], m: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Predict calibrated BRCA1/2 carrier probability with exact blank-field marginalization.

    When any of (`age`, `grade`, `tnbc`, `region`) is left blank (`None`), computes the
    weighted average probability over plausible cohort distributions learned from the training
    cohort, AND returns the plausible range `(p_min, p_max)`.
    """
    if m is None:
        m = load_v7_model()
    v = normalize_v7_inputs(raw_inputs)
    marg = m["marginalization"]
    fam = {k: v[k] for k in FAMILY_KEYS}
    blank_fields: List[str] = []

    if v["age"] is None:
        blank_fields.append("age")
        age_opts = [(float(it["age"]), float(it["weight"])) for it in marg["age_by_dx"][v["dx"]]]
    else:
        age_opts = [(float(v["age"]), 1.0)]

    if v["grade"] is None:
        blank_fields.append("grade")
        grade_opts = [(g, float(w)) for g, w in marg["grade_probs"].items() if float(w) > 0]
    else:
        grade_opts = [(v["grade"], 1.0)]

    if v["tnbc"] is None:
        blank_fields.append("tnbc")
        tnbc_opts = [(0, float(marg["tnbc_probs_breast"]["0"])), (1, float(marg["tnbc_probs_breast"]["1"]))]
    else:
        tnbc_opts = [(int(v["tnbc"]), 1.0)]

    if v["region"] is None:
        blank_fields.append("region")
        reg_opts = [(r, float(w)) for r, w in marg["region_probs"].items() if float(w) > 0]
    else:
        reg_opts = [(v["region"], 1.0)]

    total_w = 0.0
    weighted_p_cal = 0.0
    weighted_p_raw = 0.0
    weighted_z = 0.0
    p_cals: List[float] = []

    for (a_val, aw), (g_val, gw), (t_val, tw), (r_val, rw) in itertools.product(
        age_opts, grade_opts, tnbc_opts, reg_opts
    ):
        w = aw * gw * tw * rw
        if w <= 0:
            continue
        z, pr, pc = _score_complete_profile(a_val, v["dx"], g_val, t_val, r_val, fam, m)
        total_w += w
        weighted_p_cal += w * pc
        weighted_p_raw += w * pr
        weighted_z += w * z
        p_cals.append(pc)

    p_cal = weighted_p_cal / max(1e-12, total_w)
    p_raw = weighted_p_raw / max(1e-12, total_w)
    z_mean = weighted_z / max(1e-12, total_w)
    p_min = float(min(p_cals))
    p_max = float(max(p_cals))

    return {
        "normalized_inputs": v,
        "z": z_mean,
        "p_raw": p_raw,
        "p_cal": p_cal,
        "p_range": (p_min, p_max),
        "has_blank_fields": len(blank_fields) > 0,
        "blank_fields": blank_fields,
        "n_marginal_grid": len(p_cals),
    }


def compute_points_v7(raw_inputs: Dict[str, Any], m: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Hand-countable v7 points card (awards 0 for blank fields — never inflates unknown inputs)."""
    if m is None:
        m = load_v7_model()
    v = normalize_v7_inputs(raw_inputs)
    evals = {
        "age_lt40": 0 if v["age"] is None else int(v["age"] < 40),
        "age_40_49": 0 if v["age"] is None else int(40 <= v["age"] < 50),
        "age_ge60": 0 if v["age"] is None else int(v["age"] >= 60),
        "tnbc": 0 if v["tnbc"] is None else int(v["tnbc"] == 1),
        "grade3": 0 if v["grade"] is None else int(v["grade"] == "g3"),
        "fdr_breast_lt40": min(2, v["fdr_breast_lt40"]),
        "fdr_breast_ge40": min(2, v["fdr_breast_ge40"]),
        "sdr_breast": min(2, v["sdr_breast_lt40"] + v["sdr_breast_ge40"]),
        "tdr_breast": min(2, v["tdr_breast"]),
        "fdr_ovary": min(2, v["fdr_ovary"]),
        "sdr_ovary": min(2, v["sdr_ovary"]),
        "bilateral": int(v["dx"] == "bilateral"),
        "breast_ovary": int(v["dx"] == "breast_ovary"),
        "ovarian": int(v["dx"] == "ovarian"),
        "male": int(v["dx"] == "male"),
    }
    breakdown = []
    total = 0
    for it in m["points"]["items"]:
        x = evals.get(it["key"], 0)
        c = x * int(it["points"])
        total += c
        if c:
            breakdown.append({"key": it["key"], "count": x, "unit_points": int(it["points"]), "subtotal": c, "tr": it["tr"], "en": it["en"]})
    cuts = m["points"]["points_cuts"]
    pl = 2 if total >= cuts["rapid"] else 1 if total >= cuts["fast"] else 0
    return {"total": total, "points_lane": pl, "breakdown": breakdown}


def decide_v7(raw_inputs: Dict[str, Any], rule: str = "A", m: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """End-to-end v7 triage decision with Step 0 overrides (ovarian & male >= PRIORITY) and BRCA2 warning."""
    if m is None:
        m = load_v7_model()
    if rule not in ("A", "B"):
        raise ValueError(f"Unsupported rule: {rule}")

    pred = predict_v7(raw_inputs, m=m)
    v = pred["normalized_inputs"]
    p_cal = pred["p_cal"]
    pts = compute_points_v7(v, m=m)

    mcuts = m["points"]["model_cuts"]
    ml = 2 if p_cal >= mcuts["rapid"] else 1 if p_cal >= mcuts["fast"] else 0
    pl = pts["points_lane"]

    # Step 0 clinical rules (v7):
    # - urg_dec (surgery/systemic treatment decision waiting) -> URGENT (2)
    # - urg_fam (documented familial P/LP, not VUS) -> >= PRIORITY (1)
    # - dx in ('ovarian', 'breast_ovary') -> >= PRIORITY (1)
    # - dx == 'male' (or sex == 'M') -> >= PRIORITY (1)
    step0_lane = 0
    step0_reasons_tr: List[str] = []
    step0_reasons_en: List[str] = []

    if v["urg_dec"]:
        step0_lane = max(step0_lane, 2)
        step0_reasons_tr.append("Sonucu bekleyen ameliyat veya sistemik tedavi kararı → ACİL")
        step0_reasons_en.append("Pending surgery or systemic treatment decision → URGENT")
    if v["urg_fam"]:
        step0_lane = max(step0_lane, 1)
        step0_reasons_tr.append("Ailede belgelenmiş P/LP BRCA1/2 varyantı (VUS değil) → en az ÖNCELİKLİ + hedefli test")
        step0_reasons_en.append("Documented familial P/LP BRCA1/2 variant (not VUS) → at least PRIORITY + targeted test")
    if v["dx"] in ("ovarian", "breast_ovary"):
        step0_lane = max(step0_lane, 1)
        step0_reasons_tr.append("Epitelial over kanseri (Adım 0 kuralı) → skordan bağımsız en az ÖNCELİKLİ")
        step0_reasons_en.append("Epithelial ovarian cancer (Step 0 rule) → at least PRIORITY regardless of score")
    if v["dx"] == "male" or v["sex"] == "M":
        step0_lane = max(step0_lane, 1)
        step0_reasons_tr.append("Erkek meme kanseri (Adım 0 kuralı) → skordan bağımsız en az ÖNCELİKLİ")
        step0_reasons_en.append("Male breast cancer (Step 0 rule) → at least PRIORITY regardless of score")

    final_lane = max(pl, ml, step0_lane) if rule == "A" else max(ml, step0_lane)
    rapid_first_test = (final_lane == 2) if rule == "A" else (p_cal >= mcuts["rapid"])

    brca2_prominent = (
        v["dx"] == "male"
        or (v["dx"] in ("breast", "bilateral") and v["tnbc"] != 1)
        or final_lane == 0
        or p_cal < 0.10
    )
    brca2_warning = {
        "prominent": brca2_prominent,
        "tr": (
            "BRCA2 SINIRLILIĞI UYARISI: Bu model BRCA1 taşıyıcılarını iyi ayırır, ancak BRCA2 taşıyıcılarını zayıf ayırır "
            "(BRCA2-yalnız AUC ≈ 0.52–0.56). Düşük olasılık veya Normal Sıra ASLA 'test etmeyin' anlamına gelmez."
        ),
        "en": (
            "BRCA2 LIMITATION WARNING: This model separates BRCA1 well, but separates BRCA2 poorly "
            "(BRCA2-only AUC ≈ 0.52–0.56). A low probability or Normal Queue NEVER means 'do not test'."
        ),
    }

    lane_meta = LANE_META[final_lane]
    return {
        "prototype_disclaimer": PROTOTYPE_BANNER_BILINGUAL,
        "version": m.get("version", "v7.0-research"),
        "rule": rule,
        "inputs": v,
        "prediction": pred,
        "points": pts,
        "lanes": {
            "points_lane": pl,
            "model_lane": ml,
            "step0_lane": step0_lane,
            "final_lane": final_lane,
            "code": lane_meta["code"],
            "color": lane_meta["color"],
            "tr_title": lane_meta["tr_title"],
            "en_title": lane_meta["en_title"],
            "tr_action": lane_meta["tr_action"],
            "en_action": lane_meta["en_action"],
            "rapid_first_test": rapid_first_test,
            "step0_reasons_tr": step0_reasons_tr,
            "step0_reasons_en": step0_reasons_en,
        },
        "suppress_one_in_n": bool(v["urg_fam"]),
        "one_in_n": max(1, round(1.0 / max(p_cal, 1e-9))),
        "brca2_warning": brca2_warning,
    }


def selftest_v7(m: Optional[Dict[str, Any]] = None, tol: float = 1e-9) -> Tuple[int, int]:
    """Verify all 47 synthetic v7 self-test profiles match exact linear scoring to `< tol`."""
    if m is None:
        m = load_v7_model()
    vecs = m.get("selftest_vectors_v7", [])
    ok = 0
    for c in vecs:
        r = predict_v7(c["inputs"], m=m)
        if abs(r["p_cal"] - c["p_cal"]) < tol and abs(r["p_raw"] - c["p_raw"]) < tol:
            ok += 1
    return ok, len(vecs)
