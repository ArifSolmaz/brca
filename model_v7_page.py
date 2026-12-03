"""Model-details page, top section: the model the calculator uses now (v7). Aggregate numbers only, no patient data."""
import math

import pandas as pd
import streamlit as st

import core_v7 as calc

M7 = calc.M
VAL = M7["validation_v7_full_1284"]
VAL_B = M7["validation_v7_breast_1078"]
SG = VAL["subgroups"]
LANES = VAL["lanes"]

COEF_LABELS = {
    "age": ("Tanı yaşı (her yıl)", "Age at diagnosis (per year)"),
    "fdr_breast_lt40": ("1. derece akraba, meme kanseri < 40 yaş (kişi başına)", "1st-degree relative, breast cancer < 40 (per person)"),
    "fdr_breast_ge40": ("1. derece akraba, meme kanseri ≥ 40 yaş", "1st-degree relative, breast cancer ≥ 40"),
    "sdr_breast_lt40": ("2. derece akraba, meme kanseri < 40 yaş", "2nd-degree relative, breast cancer < 40"),
    "sdr_breast_ge40": ("2. derece akraba, meme kanseri ≥ 40 yaş", "2nd-degree relative, breast cancer ≥ 40"),
    "tdr_breast": ("3.–4. derece akraba, meme kanseri", "3rd–4th-degree relative, breast cancer"),
    "fdr_ovary": ("1. derece akraba, over kanseri", "1st-degree relative, ovarian cancer"),
    "sdr_ovary": ("2.–4. derece akraba, over kanseri", "2nd–4th-degree relative, ovarian cancer"),
    "fdr_other": ("1. derece akraba, başka kanser", "1st-degree relative, other cancer"),
    "tnbc": ("Üçlü negatif tümör", "Triple-negative tumour"),
    "dx=bilateral": ("Tanı: bilateral meme", "Diagnosis: bilateral breast"),
    "dx=breast_ovary": ("Tanı: meme + over", "Diagnosis: breast + ovarian"),
    "dx=male": ("Tanı: erkek meme", "Diagnosis: male breast"),
    "dx=ovarian": ("Tanı: yalnız over", "Diagnosis: ovarian only"),
    "grade=g1": ("Grade 1", "Grade 1"),
    "grade=g3": ("Grade 3", "Grade 3"),
    "region=black_sea": ("Köken: Karadeniz", "Origin: Black Sea"),
    "region=eastern_anatolia": ("Köken: Doğu Anadolu", "Origin: Eastern Anatolia"),
    "region=middle_anatolia": ("Köken: İç Anadolu", "Origin: Central Anatolia"),
    "region=balkans": ("Köken: Balkanlar", "Origin: Balkans"),
    "region=southeastern_anatolia": ("Köken: Güneydoğu Anadolu", "Origin: Southeastern Anatolia"),
    "region=aegean": ("Köken: Ege", "Origin: Aegean"),
    "region=mediterranean": ("Köken: Akdeniz", "Origin: Mediterranean"),
}


def _pct(x, d=0, lang="tr"):
    s = f"{100 * x:.{d}f}"
    return ("%" + s.replace(".", ",")) if lang == "tr" else (s + "%")


def _num(x, d=2, lang="tr"):
    s = f"{x:.{d}f}"
    return s.replace(".", ",") if lang == "tr" else s


def render_model_v7(lang):
    tr = lang == "tr"
    t = lambda a, b: a if tr else b
    P = lambda x, d=0: _pct(x, d, lang)
    N = lambda x, d=2: _num(x, d, lang)

    st.subheader(t("Hesaplayıcıdaki güncel model: v7 (3 Aralık 2026)", "The model the calculator uses now: v7 (3 December 2026)"))
    st.markdown(t(
        f"v7, onaylı v6.2 ile **aynı hasta grubundan** öğrenildi ({M7['n']:,} hasta, {M7['n_pos']} taşıyıcı; 11 hatalı laboratuvar kaydı çıkarıldı). Yeni hasta eklenmedi. Değişen şey, modelin eksik bilgiyi ve birkaç kodlama hatasını nasıl ele aldığıdır.".replace(f"{M7['n']:,}", f"{M7['n']:,}".replace(",", ".")),
        f"v7 learned from the **same patient group** as the approved v6.2 ({M7['n']:,} patients, {M7['n_pos']} carriers; 11 faulty laboratory records removed). No new patients were added. What changed is how the model handles missing information and a few coding errors."))
    st.markdown(t(
        "- **Eksik bilgi skoru yükseltmiyor.** v6.2'de “bilgi yok” göstergeleri vardı: boş Ki-67 yüksek Ki-67 gibi sayılıyor, eksik yaş skoru yükseltiyordu (eski kayıtların bir özelliği, biyoloji değil). v7'de bu göstergeler yok.\n"
        "- **Ki-67 kullanılmıyor.** Kimliksizleştirilmiş arşivde yoktu; v6.2'de de katkısı istatistiksel olarak anlamlı değildi (p = 0,195).\n"
        "- **Grade sırası düzeldi.** Bilinmeyen grade artık “grade 2” sayılmıyor; grade 1 < 2 < 3 sırası tıbben doğru.\n"
        "- **İki erkek hasta** doğru kodlandı (cinsiyet sütunu kullanıldı).\n"
        "- **Adım 0'a iki kural eklendi:** over kanseri (meme + over dahil) ve erkek meme kanseri skordan bağımsız en az öncelikli.",
        "- **Missing information does not raise the score.** v6.2 had “information missing” indicators: blank Ki-67 counted like high Ki-67 and missing age raised the score (a feature of old records, not biology). v7 has no such indicators.\n"
        "- **Ki-67 is not used.** It was absent from the de-identified archive; in v6.2 its contribution was not statistically significant (p = 0.195).\n"
        "- **Grade order fixed.** Unknown grade is no longer counted as grade 2; the order grade 1 < 2 < 3 is now medically correct.\n"
        "- **Two male patients** are coded correctly (the sex column is used).\n"
        "- **Two rules added to Step 0:** ovarian cancer (including breast + ovarian) and male breast cancer are at least priority regardless of score."))

    st.markdown(t("**Doğrulama: v7, modelin görmediği hastalarda**", "**Validation: v7 on patients the model had not seen**"))
    A, B = LANES["lanes_combined_with_step0"], LANES["lanes_model_with_step0"]
    rows = [
        (t("Ayırt etme gücü (AUC), tüm hastalar", "Discrimination (AUC), all patients"), N(VAL["auc_per_repeat_mean"]) + f" ({N(VAL['auc_per_repeat_range'][0])}–{N(VAL['auc_per_repeat_range'][1])})"),
        (t("AUC, yalnız meme kanseri", "AUC, breast cancer only"), N(VAL_B["auc_per_repeat_mean"])),
        (t("AUC, BRCA1 taşıyıcıları / BRCA2 taşıyıcıları", "AUC, BRCA1 carriers / BRCA2 carriers"), f"{N(VAL['brca1_vs_noncarriers_auc'])} / {N(VAL['brca2_vs_noncarriers_auc'])}"),
        (t("AUC, yalnız over kanseri", "AUC, ovarian cancer only"), N(SG["ovarian"]["auc_mean_rep"]["mean"])),
        (t("Kalibrasyon eğimi, tüm hastalar (1 = ideal)", "Calibration slope, all patients (1 = ideal)"), N(SG["overall"]["cal_slope_mean_rep"]["mean"])),
        (t("Kural A: öne alınan hasta → kapsanan taşıyıcı", "Rule A: patients moved forward → carriers covered"), f"{P(A['prioritised_share']['mean'])} → {P(A['carriers_prioritised']['mean'])}"),
        (t("Kural A: acil şeritteki hasta → taşıyıcı", "Rule A: patients in urgent lane → carriers"), f"{P(A['urgent_share']['mean'])} → {P(A['carriers_in_urgent']['mean'])}"),
        (t("Kural B (öneri): öne alınan → kapsanan", "Rule B (proposal): moved forward → covered"), f"{P(B['prioritised_share']['mean'])} → {P(B['carriers_prioritised']['mean'])}"),
    ]
    st.table(pd.DataFrame(rows, columns=[t("Ölçü", "Measure"), t("Değer", "Value")]).set_index(t("Ölçü", "Measure")))
    st.caption(t(
        "İç içe çapraz doğrulama, 5 tekrar ortalaması (aralık: en düşük–en yüksek tekrar). Aynı hasta grubunda v6.2 ile ayırt etme gücü aynıdır (tüm hastalar 0,763, meme 0,776); düzeltmeler doğruluğu artırmadı, yanlılığı kaldırdı. Dış doğrulama henüz yok.",
        "Nested cross-validation, mean of 5 repeats (range: lowest–highest repeat). On the same patients, discrimination equals v6.2 (all patients 0.763, breast 0.776); the fixes removed bias rather than adding accuracy. No external validation yet."))
    st.warning(t(
        f"**Zayıf noktalar.** Over kanserinde model hastaları ayıramıyor (AUC {N(SG['ovarian']['auc_mean_rep']['mean'])}; over hastaları için aile öyküsü ve grade verisi arşivde yok). Bu yüzden over kanseri Adım 0 ile en az öncelikli. BRCA2 taşıyıcıları sıradan meme kanserinden zayıf ayrılıyor (AUC {N(VAL['brca2_vs_noncarriers_auc'])}); düşük skor “test etmeyin” demek değildir. Üçlü negatif tümörlerde model olasılığı biraz düşük tahmin ediyor (kalibrasyon eğimi {N(SG['tnbc']['cal_slope_mean_rep']['mean'], 1)}); bu hastalar zaten çoğunlukla öncelikli/acil şeritte.",
        f"**Weak points.** For ovarian cancer the model cannot separate patients (AUC {N(SG['ovarian']['auc_mean_rep']['mean'])}; family history and grade for ovarian patients are not in the archive). That is why ovarian cancer is at least priority via Step 0. BRCA2 carriers are poorly separated from ordinary breast cancer (AUC {N(VAL['brca2_vs_noncarriers_auc'])}); a low score does not mean “do not test”. For triple-negative tumours the model slightly under-predicts (calibration slope {N(SG['tnbc']['cal_slope_mean_rep']['mean'], 1)}); these patients are mostly in the priority/urgent lanes anyway."))

    st.markdown(t("**Hesap nasıl yapılıyor?**", "**How is the result calculated?**"))
    st.markdown(t(
        "1. Her bilgi bir katsayıyla çarpılıp toplanır: **z = sabit + Σ katsayı × bilgi**.\n"
        "2. z olasılığa çevrilir ve önceden öğrenilmiş düzeltme (Platt kalibrasyonu) uygulanır: **p = 1 / (1 + e^−(a + b·z))**.\n"
        "3. Bilinmeyen grade, üçlü negatiflik veya köken bölgesi varsa, hesap o bilginin hasta grubundaki her olası değeri için yapılır ve bu değerlerin sıklığıyla ağırlıklı ortalaması alınır. Ekranda ortalama ve olası en düşük–en yüksek sonuç gösterilir. Yaş zorunludur.",
        "1. Each item is multiplied by a coefficient and summed: **z = intercept + Σ coefficient × input**.\n"
        "2. z is turned into a probability and the stored correction (Platt calibration) is applied: **p = 1 / (1 + e^−(a + b·z))**.\n"
        "3. If grade, triple-negative status or region is unknown, the calculation is done for every possible value of that item in the patient group and averaged, weighted by how often each occurs. The screen shows the average and the lowest–highest possible result. Age is required."))
    ex = dict(age=38, dx="breast", grade="g3", tnbc=1, region="marmara", fdr_breast_lt40=1)
    r = calc.predict(ex)
    a, b = M7["platt"]["a"], M7["platt"]["b"]
    st.markdown(t("Sentetik örnek: 38 yaş, tek taraflı meme, grade 3, üçlü negatif, Marmara, 40 yaş altı meme kanserli bir kız kardeş.",
                  "Synthetic example: age 38, unilateral breast, grade 3, triple-negative, Marmara, one sister with breast cancer under 40."))
    st.markdown(f"$z = {M7['intercept']:.3f} + 38\\times({M7['coef']['age']:.4f}) + {M7['coef']['grade=g3']:.3f} + {M7['coef']['tnbc']:.3f} + {M7['coef']['fdr_breast_lt40']:.3f} = {r['z']:.3f}$")
    st.markdown(f"$p = 1/(1+e^{{-({a:.3f} + {b:.3f}\\times {r['z']:.3f})}}) = {r['p_cal']:.3f} \\approx {100 * r['p_cal']:.1f}\\%$")
    st.caption(t("Ekrandaki “Örnek hasta” düğmesi bu hastayı yükler; sonuç aynıdır.", "The “Example patient” button on the calculator loads this patient; the result is the same."))

    with st.expander(t("v7 katsayıları (tümü)", "v7 coefficients (all)")):
        crow = [(t("Sabit (intercept)", "Intercept"), M7["intercept"], "")]
        for k, v in M7["coef"].items():
            crow.append((COEF_LABELS[k][0 if tr else 1], v, f"× {math.exp(v):.2f}"))
        df = pd.DataFrame(crow, columns=[t("Bilgi", "Input"), t("Katsayı", "Coefficient"), t("Olasılık oranı (yaklaşık)", "Odds ratio (approx.)")])
        df[t("Katsayı", "Coefficient")] = df[t("Katsayı", "Coefficient")].map(lambda x: N(x, 3))
        st.table(df.set_index(t("Bilgi", "Input")))
        st.caption(t(f"Referanslar: tek taraflı meme, grade 2, Marmara. Kalibrasyon: a = {N(a, 3)}, b = {N(b, 3)}. Olasılık oranı sütunu, kalibrasyon öncesi ölçekte e^katsayı'dır; nedensel etki değildir.",
                     f"References: unilateral breast, grade 2, Marmara. Calibration: a = {a:.3f}, b = {b:.3f}. The odds-ratio column is e^coefficient on the pre-calibration scale; not a causal effect."))

    st.markdown(t("**Puan kartı (v7) ve şeritler**", "**Points card (v7) and lanes**"))
    st.markdown(t(
        "Kart, modelden ayrı, elle sayılabilen 12 maddelik bir özettir (v6.2'deki yaş < 40 ve Ki-67 maddeleri çıktı). 0–3 normal, 4 öncelikli, ≥ 5 acil. Kural A: şerit = Adım 0, kart ve modelin (≥ %10 öncelikli, ≥ %20 acil) en yükseği. Basılı kart hesaplayıcı sayfasından indirilebilir.",
        "The card is a separate, hand-countable 12-item summary (the age < 40 and Ki-67 items of v6.2 were removed). 0–3 normal, 4 priority, ≥ 5 urgent. Rule A: lane = the highest of Step 0, card and model (≥ 10% priority, ≥ 20% urgent). The printable card can be downloaded from the calculator page."))
    st.divider()
    st.markdown(t("#### Aşağıdaki bölüm: modelin nasıl kurulduğu, adım adım (onaylı v6.2)", "#### Below: how the model was built, step by step (approved v6.2)"))
    st.caption(t("Aşağıdaki öğretim aracı ve rehberler v6.2'nin katsayılarıyla çalışır (Ki-67 dahil, 1.295 hasta). Yöntem v7 ile aynıdır; sayılar farklıdır.",
                 "The teaching tool and guides below use v6.2 coefficients (with Ki-67, 1,295 patients). The method is the same as v7; the numbers differ."))
