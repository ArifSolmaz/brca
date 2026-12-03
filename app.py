"""BRCA1/2 Test Öncelik Hesaplayıcı — research app (calculator model v7, 2026-12-03). Research use only.

Look: a dark product-style landing band over a light, high-legibility clinical calculator (designs 3 + 4 of the canvas).
Patient probabilities use model v7 (core_v7.py); the research, model and capacity pages document the approved v6.2 model (brca_core.py). Historical rule-A audit records are kept separate
from the aggregate capacity evidence in evidence/. Nothing typed in is stored.
RUN: streamlit run app.py        Rule B preview: add ?kural=B to the address.
"""
import json, os, hmac, time
import streamlit as st
import brca_core as core
import core_v7 as calc
import model_v7_page
from calculator_help import input_help
import importlib
import capacity_explorer
import research_overview
import model_teaching
import model_teaching_content
import model_guide
# Cloud hot deployments can rerun app.py while retaining an imported presentation
# module. Reload this stateless UI module so headings, body and downloads agree.
importlib.reload(research_overview)
importlib.reload(capacity_explorer)
importlib.reload(model_teaching_content)
importlib.reload(model_teaching)
importlib.reload(model_guide)
from capacity_explorer import render_capacity_explorer
from research_overview import render_research_overview, calculator_evidence_note, calculator_update_requirements, calculator_audit_body

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "verification.json"), encoding="utf-8") as fh:
    V = json.load(fh)
M = core.M          # approved v6.2 model: research / model / capacity pages
M7 = calc.M         # v7 model: calculator

st.set_page_config(page_title="BRCA Öncelik Hesaplayıcı", page_icon=os.path.join(HERE, "assets", "icon.png") if os.path.exists(os.path.join(HERE, "assets", "icon.png")) else None,
                   layout="wide", initial_sidebar_state="collapsed")

# ---------------------------------------------------------------- text (TR / EN)
TX = {
 "tr": dict(
  brand="BRCA Öncelik", research="Araştırma amaçlıdır · klinik karar destek aracı değildir · girilen bilgiler kaydedilmez",
  pill_ok="Olasılık öz-testi ✓ {ok}/{n} · özgün A kuralı denetimi: {prof} profil", pill_bad="Öz-test başarısız ({ok}/{n}) — hesaplama durduruldu",
  h1="Test kuyruğunu taşıyıcılara göre sırala.",
  lead="Tanı gününde bilinen bilgilerle BRCA1/2 taşıyıcılık olasılığını hesaplar ve hastayı test kuyruğunda normal, öncelikli ya da acil şeride koyar. Varsayılan kullanımda kimse testten çıkarılmaz, yalnız sıra değişir; test azaltma yalnız varsayımsal bir araştırma senaryosudur.",
  cta1="Nasıl doğrulandı ↓", cta2="Kâğıt kart (PDF)",
  s1="taşıyıcı öne alınır", s1b="hastaların %{m}'i öne alınarak",
  s2="sonraki dönemde", s2b="2015'e kadar kurulup 2016–2020 hastalarına uygulanınca",
  s3="fark", s3b="sayfa, Python ve basılı kart arasında, {prof} girdi kombinasyonunda",
  s4="hasta", s4b="{pos} taşıyıcı · geliştirme grubu, tanı yılları {y0}–{y1}",
  calc_h="BRCA1/2 taşıyıcılık olasılığı ve test önceliği", calc_lead="Tanı yaşını girin; bilinmeyen isteğe bağlı alanları boş bırakın. Sonuç anında güncellenir.",
  scope="<b>Yalnız kanser tanısı almış hastalar için.</b> Sağlıklı kişiler ve hastanın akrabaları için kullanılmaz; onlara verdiği sayı anlamsızdır.",
  mode_lbl="Kullanım", mode_order="Öncelik sırası", mode_reduce="Test azaltma · araştırma",
  ro_h="Varsayımsal test azaltma · klinik talimat değildir",
  ro_b="Bu görünüm, seçilen kural uygulansaydı kimlerin test dışı kalacağını ve kaç taşıyıcının kaçabileceğini araştırır. Tam test önerisini değiştirmez. Kaydedilmiş sonuçlar keşifseldir; üretici betik ve bu politika için onay kaydı mevcut pakette yoktur. Dış doğrulama yapılmamıştır.",
  ro_line="Çizgi: taşıyıcılık olasılığı bunun altındaysa", ro_strict="45 yaş altını her zaman test et (daha güvenli)",
  ro_tab_h="Seçeneklerin bedeli", ro_tab_n="Hasta grubu: {n} hasta, {c} taşıyıcı. Her seçenek, model ve puan kartı her katlamada yeniden kurularak, görmediği hastalarda sayıldı (iç içe çapraz doğrulama, 5 tekrarın ortalaması). Son sütun: 2015'e kadar kurulup 2016–2020'ye uygulandığında ({tc} taşıyıcı).",
  ro_cols=["Çizgi", "45 yaş altı", "Test edilmeyen", "Kaçan taşıyıcı", "Test edilmeyenlerde taşıyıcı", "2016–2020'de kaçan"],
  ro_young=["test edilir", "kurala bağlı"], ro_excl="Her zaman test edilir: over kanseri (ve meme + over), erkek meme kanseri, üçlü negatif, ailede over kanseri, puan kartı ≥ 4, klinik aciliyet kutuları.",
  ro_ok_h="VARSAYIMSAL KURALA UYUYOR", ro_ok_k="araştırma senaryosu · test atlama önerisi değildir",
  ro_ok_b="Olasılık {p}, seçilen çizginin ({line}) altında ve dışlama ölçütü yok. Bu kurala uyan hasta grubunda {rate}.",
  ro_rate="yaklaşık {one} hastadan 1'i taşıyıcıydı (ortalama {k} / {n})", ro_zero="ortalama {k} / {n} taşıyıcı gözlendi; kaydedilmiş yaklaşık %95 aralığın üst sınırı {ub} (keşifsel; bağımsız doğrulama değildir)",
  ro_say="Bu senaryo tek bir hastada sıfır risk kanıtlamaz. Ana sonuçtaki tam test planı geçerlidir.",
  ro_act="Araştırma senaryosu tam test planını değiştirmez.",
  ro_no_h="VARSAYIMSAL KURALA UYMUYOR", ro_no_k="bu senaryoda da tam test grubunda",
  ro_reason=dict(line="Olasılık {p}, çizginin ({line}) üstünde", card="Puan kartı 4 puan veya üstü", ovarian="Over kanseri: her zaman test (ASCO 2020)",
                 male="Erkek meme kanseri", tnbc="Üçlü negatif tümör", ovfam="Ailede over kanseri", urgency="Klinik aciliyet kutusu işaretli",
                 young="Tanı yaşı 45'in altında (güvenli seçenek açık)"),
  example="Örnek hasta", clear="Temizle",
  step1="Hasta ve tümör", step2="Aile öyküsü", step3="Klinik aciliyet",
  age="Tanı yaşı", age_ph="yıl (18–95)", dx="Tanı", grade="Histolojik grade", grade_lbl={"g1": "1", "g2": "2 / bilinmiyor", "g3": "3"},
  tnbc="Üçlü negatif (ER−, PR−, HER2−)", tnbc_ov="Üçlü negatif — yalnız meme tümöründe", ki67="Ki-67 (%)", ki67_ph="bilinmiyor", ki67_ov="Ki-67 — yalnız meme tümöründe",
  region="Köken bölgesi", fam_help="Hasta dışındaki akrabalar; kişi sayısı.",
  fam={"fdr_breast_lt40": "1. derece · meme kanseri < 40 yaş", "fdr_breast_ge40": "1. derece · meme kanseri ≥ 40 yaş", "fdr_ovary": "1. derece · over kanseri",
       "sdr_breast_lt40": "2. derece · meme kanseri < 40 yaş", "sdr_breast_ge40": "2. derece · meme kanseri ≥ 40 yaş", "sdr_ovary": "2.–4. derece · over kanseri",
       "tdr_breast": "3.–4. derece · meme kanseri", "fdr_other": "1. derece · başka kanser"},
  fam_more="Diğer akrabalar", urg_help="Olasılığı değiştirmez, yalnız sırayı.",
  urg_dec="Ameliyat veya sistemik tedavi kararı bu sonuca bağlı", urg_fam="Ailede belgelenmiş P/LP BRCA1/2 varyantı var (VUS değil)",
  dx_lbl={"breast": "Tek taraflı meme", "bilateral": "Bilateral meme", "breast_ovary": "Meme + over", "ovarian": "Yalnız over", "male": "Erkek meme"},
  reg_lbl={"marmara": "Marmara / bilinmiyor", "balkans": "Balkanlar", "black_sea": "Karadeniz", "middle_anatolia": "İç Anadolu", "eastern_anatolia": "Doğu Anadolu",
           "southeastern_anatolia": "Güneydoğu Anadolu", "aegean": "Ege", "mediterranean": "Akdeniz"},
  wait_h="Sonuç burada görünecek", wait_b="Başlamak için tanı yaşını girin ya da <b>Örnek hasta</b> düğmesine basın.",
  lane_kicker="Önerilen şerit", lanes=["NORMAL SIRA", "ÖNCELİKLİ", "ACİL"],
  act=["Tam test olağan sırada. “Test etmeyin” anlamına gelmez.", "Tam test sıranın önüne alınır.", "Tam test hemen istenir."],
  rapid="Paralelde hızlı ilk test: BRCA1 MLPA + c.5266dupC. Hızlı test negatifse hiçbir şey dışlanmaz; tam test sürer.",
  famtest="Ailedeki varyant belgeli: önce o varyanta özgü hedefli test (gen ve varyant akrabanın raporundan).",
  fulltest="Tam test = dizileme + büyük delesyon/duplikasyon analizi.",
  prob="taşıyıcılık olasılığı", one_in="≈ {n} hastadan 1'i", one_in_half="her 2 hastadan 1'inden fazlası", pctl="{p}. yüzdelik", pctl_top="en üst %5",
  cohort="hasta grubu ortalaması {p}", card="Puan kartı", pts="puan", no_pts="puan yok", why="Neden bu şerit?",
  why_card="Puan kartı {t} puan → {l}", why_model="Model olasılığı {p} → {l}", why_urg_dec="Sonucu bekleyen tedavi/cerrahi kararı → acil",
  why_urg_fam="Ailede belgelenmiş P/LP varyant → en az öncelikli", why_card_b=" (kural B: yalnız açıklama, karara katılmaz)", why_rule_a="Karar = üçünün en yükseği (kural A, onaylı v6.2).",
  why_rule_b="Kural B (öneri, karar bekliyor): karar = model ve aciliyetin yükseği; kart yalnız açıklama içindir; hızlı ilk test model ≥ %20 ise.",
  lane_lc=["normal", "öncelikli", "acil"], counsel_h="Hastaya nasıl anlatılır",
  counsel_low="Bu profilde yaklaşık {f} BRCA1/2 varyantı taşır. Pozitif sonuç beklenmedik olur, ama olanaksız değildir.",
  counsel_mid="Bu profilde yaklaşık {f} BRCA1/2 varyantı taşır. Kalıtsal neden azınlıkta, ama dışlanamaz.",
  counsel_high="Bu profilde yaklaşık {f} BRCA1/2 varyantı taşır. Kanserin kalıtsal olma ihtimali gerçektir; sonuç gelmeden pozitif sonucun tedavi ve akrabalar için anlamını konuşmak yerindedir.",
  counsel_fam="Ailede belgelenmiş P/LP varyant var. Bu olasılık o bilgiyi içermez; danışma, hastanın ailedeki varyantı taşıyıp taşımadığı üzerinden yapılır.",
  not_h="Ne değildir", not_b="Tanı değildir; kanser riski de değildir. Tanı almış hastada genetik testin pozitif çıkma olasılığıdır. Normal sırada da taşıyıcı vardır (çoğu BRCA2); bu yüzden herkes tam testini olur.",
  ev_h="Ne kadar güvenilir?", ev1="Doğrulama", ev1b="Model ve kart her doğrulama katında yeniden kuruldu (iç içe çapraz doğrulama, 5 tekrar). Kural hastaların %{m}'ini öne alıp taşıyıcıların %{c}'ini kapsadı.",
  ev2="Hesap denetimi", ev2b="Özgün A kuralının tarihsel denetiminde {tests} test geçti; {prof} profilde sayfa, Python ve basılı kartın puanı ve şeridi eşleşti. Bu kayıt, yeni kapasite görünümü veya test azaltma için doğrulama değildir. Açılıştaki 47 sentetik öz-test yalnız olasılık hesabını sınar.",
  ev3="Sınırlar", ev3b="Tek merkez, geriye dönük veri ({y0}–{y1}). Dış ve ileriye dönük doğrulama planlandı. Klinik aciliyetin etkisi hasta grubunda ölçülemedi.",
  card_h="Kâğıt kart", card_b="Onaylı A kuralının kâğıt kartı: 14 madde, 0–3 normal, 4 öncelikli, ≥ 5 acil. B önizlemesi ve test azaltma senaryosunu kapsamaz. Kartın değeri elle kullanım ve açıklanabilirliktir; aynı iş yükünde modele ek üstünlük gösterilmedi.", card_dl="Tek sayfalık algoritmayı indir (PDF)",
  rule_b_badge="Kural B önizlemesi", foot="Prof. Dr. Hülya Yazıcı · Dr. Öğr. Üyesi Arif Solmaz · İstanbul Sağlık ve Teknoloji Üniversitesi (İSTÜN)", build="model {b} · özgün A denetimi: {tests} test",
  sticky_go="Sonuç ↓", age_needed="yaş girin",
  login_h="Bu sayfa şifre ile korunuyor", login_b="Araştırma prototipi; yalnız davet edilen katılımcılar içindir.", login_lbl="Şifre", login_btn="Giriş",
  login_bad="Şifre yanlış.", login_missing="Şifre tanımlanmamış. Yönetici: Streamlit → App settings → Secrets içine APP_PASSWORD ekleyin."),
 "en": dict(
  brand="BRCA Priority", research="Research use only · not a clinical decision-support tool · nothing you enter is stored",
  pill_ok="Probability self-test ✓ {ok}/{n} · original rule A audit: {prof} profiles", pill_bad="Self-test failed ({ok}/{n}) — calculation stopped",
  h1="Order the test queue by who is likely a carrier.",
  lead="From what is known on the day of diagnosis, the calculator estimates BRCA1/2 carrier probability and places the patient in the normal, priority or urgent lane of the test queue. By default nobody is removed from testing, only the order changes; test reduction is a hypothetical research scenario only.",
  cta1="How it was validated ↓", cta2="Paper card (PDF)",
  s1="of carriers moved forward", s1b="by moving {m}% of patients forward",
  s2="in a later period", s2b="built on diagnoses up to 2015, applied to 2016–2020",
  s3="mismatches", s3b="between page, Python and the printed card on {prof} input combinations",
  s4="patients", s4b="{pos} carriers · development cohort, diagnosed {y0}–{y1}",
  calc_h="BRCA1/2 carrier probability and test priority", calc_lead="Enter age at diagnosis; leave unknown optional fields empty. The result updates instantly.",
  scope="<b>Only for patients already diagnosed with cancer.</b> Not for healthy people or a patient's relatives; any number it gives them is meaningless.",
  mode_lbl="Use", mode_order="Priority order", mode_reduce="Test reduction · research",
  ro_h="Hypothetical test reduction · not a clinical instruction",
  ro_b="Explore who would be left untested and how many carriers could be missed under a hypothetical rule. The full-test recommendation is unchanged. These stored results are exploratory: the generating script and a policy approval record are absent from this package. No external validation has been completed.",
  ro_line="Line: carrier probability below", ro_strict="Always test patients under 45 (safer)",
  ro_tab_h="The price of each option", ro_tab_n="Cohort of {n} patients, {c} carriers. Each option was counted on patients the model had not seen, with the model and the points card rebuilt in every fold (nested cross-validation, mean of 5 repeats). Last column: built on diagnoses up to 2015, applied to 2016–2020 ({tc} carriers).",
  ro_cols=["Line", "Under 45", "Not tested", "Carriers missed", "Carriers among untested", "Missed in 2016–2020"],
  ro_young=["tested", "rule applies"], ro_excl="Always tested: ovarian cancer (and breast + ovarian), male breast cancer, triple-negative, a relative with ovarian cancer, points card ≥ 4, the clinical-urgency boxes.",
  ro_ok_h="MEETS THE HYPOTHETICAL RULE", ro_ok_k="research scenario · not advice to skip testing",
  ro_ok_b="Probability {p} is below the {line} line and no exclusion applies. Among cohort patients who met this rule, {rate}.",
  ro_rate="about 1 in {one} was a carrier (mean {k} / {n})", ro_zero="mean {k} / {n} carriers were observed; the stored approximate 95% interval has an upper bound of {ub} (exploratory, not independent validation)",
  ro_say="This scenario does not establish zero risk for an individual. The full-test plan in the main result still applies.",
  ro_act="The research scenario does not change the full-test plan.",
  ro_no_h="DOES NOT MEET THE HYPOTHETICAL RULE", ro_no_k="remains in the full-test group in this scenario",
  ro_reason=dict(line="Probability {p} is at or above the line ({line})", card="Points card 4 or more", ovarian="Ovarian cancer: always tested (ASCO 2020)",
                 male="Male breast cancer", tnbc="Triple-negative tumour", ovfam="A relative with ovarian cancer", urgency="A clinical-urgency box is ticked",
                 young="Age at diagnosis under 45 (safer option on)"),
  example="Example patient", clear="Clear",
  step1="Patient and tumour", step2="Family history", step3="Clinical urgency",
  age="Age at diagnosis", age_ph="years (18–95)", dx="Diagnosis", grade="Histological grade", grade_lbl={"g1": "1", "g2": "2 / unknown", "g3": "3"},
  tnbc="Triple-negative (ER−, PR−, HER2−)", tnbc_ov="Triple-negative — breast tumours only", ki67="Ki-67 (%)", ki67_ph="unknown", ki67_ov="Ki-67 — breast tumours only",
  region="Region of origin", fam_help="Relatives other than the patient; number of people.",
  fam={"fdr_breast_lt40": "1st degree · breast cancer < 40", "fdr_breast_ge40": "1st degree · breast cancer ≥ 40", "fdr_ovary": "1st degree · ovarian cancer",
       "sdr_breast_lt40": "2nd degree · breast cancer < 40", "sdr_breast_ge40": "2nd degree · breast cancer ≥ 40", "sdr_ovary": "2nd–4th degree · ovarian cancer",
       "tdr_breast": "3rd–4th degree · breast cancer", "fdr_other": "1st degree · other cancer"},
  fam_more="Other relatives", urg_help="Does not change the probability, only the order.",
  urg_dec="A surgery or systemic-treatment decision depends on this result", urg_fam="Documented P/LP BRCA1/2 variant in the family (not a VUS)",
  dx_lbl={"breast": "Unilateral breast", "bilateral": "Bilateral breast", "breast_ovary": "Breast + ovary", "ovarian": "Ovarian only", "male": "Male breast"},
  reg_lbl={"marmara": "Marmara / unknown", "balkans": "Balkans", "black_sea": "Black Sea", "middle_anatolia": "Central Anatolia", "eastern_anatolia": "Eastern Anatolia",
           "southeastern_anatolia": "South-eastern Anatolia", "aegean": "Aegean", "mediterranean": "Mediterranean"},
  wait_h="The result will appear here", wait_b="Enter the age at diagnosis, or press <b>Example patient</b>.",
  lane_kicker="Recommended lane", lanes=["NORMAL QUEUE", "PRIORITY", "URGENT"],
  act=["Full test in the usual order. This does not mean “do not test”.", "Full test moves to the front of the queue.", "Request the full test now."],
  rapid="In parallel, a rapid first test: BRCA1 MLPA + c.5266dupC. A negative rapid test rules nothing out; the full test continues.",
  famtest="Documented familial variant: first a targeted test for that variant (gene and variant from the relative's report).",
  fulltest="Full test = sequencing + large deletion/duplication analysis.",
  prob="carrier probability", one_in="≈ 1 in {n} patients", one_in_half="more than 1 in 2 patients", pctl="{p}th percentile", pctl_top="top 5%",
  cohort="cohort average {p}", card="Points card", pts="points", no_pts="no points", why="Why this lane?",
  why_card="Points card {t} points → {l}", why_model="Model probability {p} → {l}", why_urg_dec="Treatment/surgery decision waiting → urgent",
  why_urg_fam="Documented familial P/LP variant → at least priority", why_card_b=" (rule B: explanation only, not part of the decision)", why_rule_a="Decision = the highest of the three (rule A, approved v6.2).",
  why_rule_b="Rule B (proposal, decision pending): decision = the higher of model and urgency; the card only explains; rapid first test if model ≥ 20%.",
  lane_lc=["normal", "priority", "urgent"], counsel_h="How to explain it to the patient",
  counsel_low="About {f} with this profile carries a BRCA1/2 variant. A positive result would be unexpected, but not impossible.",
  counsel_mid="About {f} with this profile carries a BRCA1/2 variant. A hereditary cause is the minority, but cannot be ruled out.",
  counsel_high="About {f} with this profile carries a BRCA1/2 variant. A hereditary cause is a real possibility; it is worth discussing what a positive result would mean for treatment and relatives before it arrives.",
  counsel_fam="A documented familial P/LP variant: this probability does not include that information; counselling is about whether the patient carries the family's variant.",
  not_h="What it is not", not_b="Not a diagnosis and not a cancer risk. It is the probability that genetic testing is positive in a patient already diagnosed. Carriers also occur in the normal queue (mostly BRCA2), which is why everybody gets the full test.",
  ev_h="How far can it be trusted?", ev1="Validation", ev1b="Model and card were refitted inside every validation fold (nested cross-validation, 5 repeats). The rule moved {m}% of patients forward and covered {c}% of carriers.",
  ev2="Calculation audit", ev2b="The historical audit of original rule A passed {tests} checks and matched page, Python and paper-card points and lanes on {prof} profiles. This record does not validate the new capacity view or test reduction. The 47 synthetic startup checks test probability calculations only.",
  ev3="Limits", ev3b="Single centre, retrospective data ({y0}–{y1}). External and prospective validation is planned. The effect of clinical urgency could not be measured in the cohort.",
  card_h="Paper card", card_b="Paper card for approved rule A: 14 items; 0–3 normal, 4 priority, ≥ 5 urgent. It does not describe the B preview or test-reduction scenario. Its value is manual use and explanation; no added advantage over the model was demonstrated at equal workload.", card_dl="Download the one-page algorithm (PDF, Turkish)",
  rule_b_badge="Rule B preview", foot="Prof. Dr. Hülya Yazıcı · Dr. Arif Solmaz · Istanbul Health and Technology University (İSTÜN)", build="model {b} · original A audit: {tests} tests",
  sticky_go="Result ↓", age_needed="enter age",
  login_h="This page is password protected", login_b="Research prototype; for invited participants only.", login_lbl="Password", login_btn="Sign in",
  login_bad="Wrong password.", login_missing="No password is set. Admin: Streamlit → App settings → Secrets, add APP_PASSWORD."),
}
TX["tr"].update(
    s3b="özgün A kuralının sayfa, Python ve basılı kart denetiminde, {prof} profilde",
    ro_interval="Kaydedilmiş yaklaşık %95 aralık üst sınırı: {ub}. Tekrarlanan ÇD özeti keşifseldir; bağımsız bir güvenlik garantisi değildir.",
    family_result="Aile varyantına özgü değerlendirme",
    family_model_note=" (ailedeki belgelenmiş varyantı içermez; kişisel olasılık olarak yorumlanmaz)",
    policy_evidence="Gösterilen kuyruk performansı: kural {rule}. Aciliyet kutuları hasta grubunda kayıtlı değildi; bu rakamlar onların etkisini içermez. B önerisi karar bekliyor. Test azaltma sonuçları ayrı ve keşifseldir.",
)
TX["en"].update(
    s3b="in the original rule A audit of page, Python and paper card on {prof} profiles",
    ro_interval="Stored approximate 95% interval upper bound: {ub}. This repeated-CV summary is exploratory, not an independent safety guarantee.",
    family_result="Familial-variant assessment",
    family_model_note=" (excludes the documented familial variant; not interpreted as personal probability)",
    policy_evidence="Queue performance shown: rule {rule}. Urgency boxes were not recorded in the cohort; these figures exclude their effect. B remains a proposal awaiting a decision. Test-reduction results are separate and exploratory.",
)
TX["tr"].update(
    v7_note="Hesaplayıcı 3 Aralık 2026'dan beri model v7'yi kullanıyor. v6.2'den farkları: boş bırakılan alan skoru artık yükseltmiyor (olası aralık gösteriliyor); Ki-67 kullanılmıyor; iki erkek hastanın kodlaması düzeltildi ve 11 hatalı laboratuvar kaydı eğitimden çıkarıldı; over ve erkek meme kanseri skordan bağımsız en az öncelikli. Model aynı {n} hastalık gruptan öğrendi; yeni kayıtlarla eğitilmedi ve dış doğrulaması henüz yok.".format(n="1.284"),
    audit_exp="Güncelleme denetimi (24 Ekim 2026, v6.2): 51 temkinli / 91 arşiv adayı",
    pill_ok="Olasılık öz-testi ✓ {ok}/{n} · model v7",
    lead="Tanı gününde bilinen bilgilerle BRCA1/2 taşıyıcılık olasılığını hesaplar ve hastayı test kuyruğunda normal, öncelikli ya da acil şeride koyar. Kimse testten çıkarılmaz, yalnız sıra değişir.",
    calc_lead="Tanı yaşını girin. Diğer patoloji bilgileri bilinmiyorsa “bilinmiyor” olarak bırakın; skor yükselmez, olası aralık gösterilir.",
    grade_lbl7={"unknown": "Bilinmiyor", "g1": "1", "g2": "2", "g3": "3"},
    grade_help7="Patoloji raporundaki tümör derecesi (grade); kanser evresi değildir. Bilinmiyorsa “Bilinmiyor” bırakın: model olası derecelerin ortalamasını alır.",
    yn_lbl={"unknown": "Bilinmiyor", "no": "Hayır", "yes": "Evet"},
    tnbc_help7="Üçlü negatif: ER, PR ve HER2 negatif. Bilinmiyorsa “Bilinmiyor” bırakın. Yalnız over kanserinde kullanılmaz.",
    reg_lbl7={"unknown": "Bilinmiyor", "marmara": "Marmara", "balkans": "Balkanlar", "black_sea": "Karadeniz", "middle_anatolia": "İç Anadolu", "eastern_anatolia": "Doğu Anadolu",
              "southeastern_anatolia": "Güneydoğu Anadolu", "aegean": "Ege", "mediterranean": "Akdeniz"},
    region_help7="Çalışmada kaydedilen aile köken bölgesi; bugün yaşanan şehir değildir. Bilinmiyorsa “Bilinmiyor” bırakın.",
    blank_lbl={"grade": "grade", "tnbc": "üçlü negatiflik", "region": "köken bölgesi", "age": "yaş"},
    range_note="Bilinmeyen bilgi ({f}) için gösterilen değer ortalamadır; gerçek değerine göre sonuç {lo} – {hi} arasında olabilir.",
    ovarian_note="Over kanserinde model hastaları iyi ayıramıyor (over hastaları için kayıtlı aile öyküsü ve grade verisi yok). Bu yüzden şerit, skordan bağımsız en az öncelikli.",
    why_ovarian="Over kanseri (Adım 0) → en az öncelikli", why_male="Erkek meme kanseri (Adım 0) → en az öncelikli",
    why_rule_a="Karar = puan kartı, model ve Adım 0 kurallarının en yükseği (kural A).",
    why_rule_b="Kural B (öneri, karar bekliyor): karar = model ve Adım 0 kurallarının yükseği; kart yalnız açıklama içindir; hızlı ilk test model ≥ %20 ise.",
    s2_7="ayırt etme gücü (AUC)", s2b_7="modelin görmediği hastalarda, iç içe çapraz doğrulama (5 tekrar)",
    s3_7="öz-test", s3b_7="her açılışta sentetik hasta profillerinde olasılık hesabı denetlenir",
    ev2b_7="Her açılışta {ok}/{n} sentetik profilde olasılık hesabı denetlenir. v7 kodu ayrıca otomatik testlerden geçti. v6.2 için yapılan 6,6 milyon profillik kâğıt kart denetimi v7 kartı için tekrarlanmadı.",
    ev3b_7="Tek merkez, geriye dönük veri ({y0}–{y1}). Dış ve ileriye dönük doğrulama planlandı. Ki-67 ve over hastalarının aile öyküsü/grade verisi modelde yok. Klinik aciliyetin etkisi hasta grubunda ölçülemedi.",
    policy_evidence="Gösterilen kuyruk performansı: kural {rule}, model v7 (Adım 0 kuralları dahil). Aciliyet kutuları hasta grubunda kayıtlı değildi; bu rakamlar onların etkisini içermez. B önerisi karar bekliyor.",
    capacity_v62="Aşağıdaki kapasite bölümü onaylı v6.2 modeliyle hesaplandı; henüz v7 için yeniden hesaplanmadı. Yukarıdaki hesaplayıcı sonucu bu bölümden etkilenmez.",
    card_b="v7 kâğıt kartı: 12 madde (Ki-67 ve yaş maddeleri çıkarıldı); 0–3 normal, 4 öncelikli, ≥ 5 acil. Over ve erkek meme kanseri her zaman en az öncelikli. Kartın değeri elle kullanım ve açıklanabilirliktir.",
    v62_page="Bu sayfa onaylı v6.2 modelini (Ki-67 dahil, 1.295 hasta) anlatır. Hesaplayıcı 3 Aralık 2026'dan beri v7'yi kullanıyor; farklar hesaplayıcı sayfasının başında yazıyor.",
    build_7="model {b}",
    family_h="Sonuç pozitif çıkarsa: aile için ne yapılır?",
    family_b=("- **Kime test önerilir?** Hastada patojenik veya olası patojenik (P/LP) BRCA1/2 varyantı bulunursa, 18 yaş üstü **birinci derece akrabalarına** (anne, baba, kardeşler, çocuklar) genetik danışmanlık ve **yalnız bu varyanta yönelik hedefli test** önerilir. Her birinin varyantı taşıma olasılığı %50'dir. Taşıyıcı bulunan akrabanın kendi birinci derece akrabalarına aynı yol izlenir.\n"
              "- **Erkek akrabalar da** varyantı taşıyabilir ve çocuklarına aktarabilir; testten dışlanmamalıdır.\n"
              "- **Hedefli testi negatif çıkan akraba** ailedeki BRCA varyantını taşımaz; bu varyant nedeniyle yüksek riskli takibe gerek yoktur ve genel tarama programına döner. Aile öyküsü başka nedenlerle güçlüyse ayrıca değerlendirilir.\n"
              "- **Taşıyıcı akraba** yüksek riskli takip (meme MR'ı dahil) ve koruyucu seçenekler için genetik danışmanlık ve ilgili uzmanlara yönlendirilir.\n"
              "- **VUS (önemi belirsiz varyant)** aile testine temel alınmaz ve tek başına takip kararını değiştirmez.\n"
              "- Bu hesaplayıcı sağlıklı akrabalar için kullanılmaz; onlara verdiği sayı anlamsızdır."),
    family_src="Genel kılavuz bilgisidir (NCCN Genetic/Familial High-Risk Assessment: Breast, Ovarian, Pancreatic and Prostate; NICE CG164). Kişiye özel karar genetik danışmanlıkla verilir.",
)
TX["en"].update(
    v7_note="Since 3 December 2026 the calculator uses model v7. Changes from v6.2: a blank field no longer raises the score (a possible range is shown); Ki-67 is not used; the coding of two male patients was corrected and 11 faulty laboratory records were excluded from training; ovarian and male breast cancer are at least priority regardless of score. The model learned from the same {n}-patient cohort; it was not trained on new records and has no external validation yet.".format(n="1,284"),
    audit_exp="Update audit (24 October 2026, v6.2): 51 conservative / 91 archival candidates",
    pill_ok="Probability self-test ✓ {ok}/{n} · model v7",
    lead="From what is known on the day of diagnosis, the calculator estimates BRCA1/2 carrier probability and places the patient in the normal, priority or urgent lane of the test queue. Nobody is removed from testing; only the order changes.",
    calc_lead="Enter age at diagnosis. Leave other pathology fields as “unknown” if not known; the score is not raised and a possible range is shown.",
    grade_lbl7={"unknown": "Unknown", "g1": "1", "g2": "2", "g3": "3"},
    grade_help7="Tumour grade from the pathology report; not cancer stage. If unknown, leave “Unknown”: the model averages over possible grades.",
    yn_lbl={"unknown": "Unknown", "no": "No", "yes": "Yes"},
    tnbc_help7="Triple-negative: ER, PR and HER2 all negative. If unknown, leave “Unknown”. Not used for ovarian-only cancer.",
    reg_lbl7={"unknown": "Unknown", "marmara": "Marmara", "balkans": "Balkans", "black_sea": "Black Sea", "middle_anatolia": "Central Anatolia", "eastern_anatolia": "Eastern Anatolia",
              "southeastern_anatolia": "Southeastern Anatolia", "aegean": "Aegean", "mediterranean": "Mediterranean"},
    region_help7="Family region of origin as recorded in the study, not current residence. If unknown, leave “Unknown”.",
    blank_lbl={"grade": "grade", "tnbc": "triple-negative status", "region": "region of origin", "age": "age"},
    range_note="For the unknown information ({f}) the value shown is an average; depending on the true values the result could be {lo} – {hi}.",
    ovarian_note="The model separates ovarian cancer patients poorly (no family-history or grade data recorded for them). The lane is therefore at least priority regardless of score.",
    why_ovarian="Ovarian cancer (Step 0) → at least priority", why_male="Male breast cancer (Step 0) → at least priority",
    why_rule_a="Decision = the highest of points card, model and Step 0 rules (rule A).",
    why_rule_b="Rule B (proposal, decision pending): decision = the higher of model and Step 0 rules; the card only explains; rapid first test if model ≥ 20%.",
    s2_7="discrimination (AUC)", s2b_7="in patients the model had not seen, nested cross-validation (5 repeats)",
    s3_7="self-test", s3b_7="probability calculation checked on synthetic patient profiles at every start",
    ev2b_7="At every start the probability calculation is checked on {ok}/{n} synthetic profiles. The v7 code also passed automated tests. The 6.6-million-profile paper-card audit done for v6.2 has not been repeated for the v7 card.",
    ev3b_7="Single centre, retrospective data ({y0}–{y1}). External and prospective validation is planned. Ki-67 and ovarian patients' family history/grade are not in the model. The effect of clinical urgency could not be measured in the cohort.",
    policy_evidence="Queue performance shown: rule {rule}, model v7 (including Step 0 rules). Urgency boxes were not recorded in the cohort; these figures exclude their effect. B remains a proposal awaiting a decision.",
    capacity_v62="The capacity section below was computed with the approved v6.2 model and has not yet been recomputed for v7. It does not affect the calculator result above.",
    card_b="v7 paper card: 12 items (Ki-67 and age items removed); 0–3 normal, 4 priority, ≥ 5 urgent. Ovarian and male breast cancer are always at least priority. Its value is manual use and explanation.",
    v62_page="This page describes the approved v6.2 model (with Ki-67, 1,295 patients). Since 3 December 2026 the calculator uses v7; the differences are listed at the top of the calculator page.",
    build_7="model {b}",
    family_h="If the result is positive: what to do for the family?",
    family_b=("- **Who is offered testing?** If a pathogenic or likely pathogenic (P/LP) BRCA1/2 variant is found, the patient's adult **first-degree relatives** (mother, father, siblings, children) are offered genetic counselling and a **targeted test for that variant only**. Each has a 50% chance of carrying it. For every relative found to carry it, the same is offered to their own first-degree relatives.\n"
              "- **Male relatives** can also carry the variant and pass it to their children; they should not be left out.\n"
              "- **A relative whose targeted test is negative** does not carry the family's BRCA variant: no high-risk follow-up is needed because of it, and they return to the general screening programme. A strong family history for other reasons is assessed separately.\n"
              "- **A relative who carries the variant** is referred for genetic counselling and to the relevant specialists for high-risk follow-up (including breast MRI) and risk-reducing options.\n"
              "- **A VUS (variant of uncertain significance)** is not used for family testing and does not by itself change follow-up.\n"
              "- This calculator is not for healthy relatives; any number it gives them is meaningless."),
    family_src="General guideline information (NCCN Genetic/Familial High-Risk Assessment: Breast, Ovarian, Pancreatic and Prostate; NICE CG164). Individual decisions are made in genetic counselling.",
)
LANE_BG = ["#00703C", "#FFB81C", "#D5281B"]; LANE_FG = ["#FFFFFF", "#1B2128", "#FFFFFF"]

# ---------------------------------------------------------------- state
DEFAULTS = dict(age=None, dx="breast", grade="unknown", tnbc="unknown", region="unknown", urg_dec=False, urg_fam=False, **{k: 0 for k in calc.FAMILY})
EXAMPLE = dict(DEFAULTS, age=38, grade="g3", tnbc="yes", region="marmara", fdr_breast_lt40=1)
for k, v in DEFAULTS.items():
    st.session_state.setdefault(k, v)
def load(d):
    for k, v in d.items(): st.session_state[k] = v
rule = str(st.query_params.get("kural", st.query_params.get("rule", "A"))).upper()
rule = rule if rule in core.RULES else "A"
S = calc.summary(rule)

# A teaching deep link may select its language without altering calculator inputs.
_teaching_dil = st.query_params.get("dil") if st.query_params.get("sayfa") in ("model", "rehber") else None
if _teaching_dil in ("tr", "en") and st.session_state.get("_teaching_dil_seen") != _teaching_dil:
    st.session_state["lang_sel"] = _teaching_dil
    st.session_state["_teaching_dil_seen"] = _teaching_dil
L = st.session_state.get("lang_sel") or "tr"; T = TX[L]   # the language switch widget is the only source of truth
def num(x, d=1):
    s = f"{x:,.{d}f}"; return s.replace(",", "X").replace(".", ",").replace("X", ".") if L == "tr" else s
def pct(p, d=1):
    return f"%{num(100 * p, d)}" if L == "tr" else f"{num(100 * p, d)}%"
def n_int(n):
    return f"{n:,}".replace(",", ".") if L == "tr" else f"{n:,}"
PROF = n_int(V["exhaustive_profiles"]) if L == "tr" else f"{V['exhaustive_profiles']/1e6:.1f} million"
if L == "tr": PROF = f"{V['exhaustive_profiles']/1e6:.1f}".replace(".", ",") + " milyon"
ST_OK, ST_N = calc.selftest()

# ---------------------------------------------------------------- style
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600;700&family=Geist+Mono:wght@400;500&display=swap');
:root{--ink:#1B2128;--muted:#4C5966;--line:#D9DEE3;--bg:#F4F6F8;--card:#FFFFFF;--accent:#6D5BD0;--dark:#0E0F13;--dark2:#16181D;--darkline:#2A2E38;--darkmuted:#A9AFB9;}
html, body, [data-testid="stAppViewContainer"]{background:var(--bg);}
[data-testid="stHeader"], #MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"]{display:none !important;}
.block-container{max-width:1120px; padding:0 24px 96px 24px !important;}
html, body, [class*="st-"], .stMarkdown, label, input, select, button, textarea{font-family:'Geist', system-ui, -apple-system, sans-serif;}
h1,h2,h3,.disp{font-family:'Geist', system-ui, sans-serif !important; letter-spacing:-0.02em;}
.mono{font-family:'Geist', system-ui, sans-serif; font-variant-numeric:tabular-nums; font-feature-settings:'zero' 0;}
[data-testid="stIconMaterial"], .material-symbols-rounded{font-family:'Material Symbols Rounded' !important;}
.topbar{display:flex; align-items:center; gap:10px; padding:14px 0 10px 0; font-family:'Geist',sans-serif; font-weight:600; color:var(--ink);}
.ver{font-family:'Geist Mono',monospace; font-size:12px; color:var(--muted); border:1px solid var(--line); border-radius:999px; padding:2px 8px; font-weight:400;}
.research{font-size:14px; color:var(--muted);}
.hero{background:var(--dark); color:#E8E9ED; border-radius:20px; padding:56px 48px 40px 48px; margin:6px 0 40px 0;}
.pill{display:inline-flex; align-items:center; gap:8px; border:1px solid var(--darkline); border-radius:999px; padding:6px 14px; font-size:14px; color:#C9CDD4;}
.dot{width:8px; height:8px; border-radius:50%; display:inline-block;}
.hero .hh{color:#F2F3F5; font-size:44px; letter-spacing:-0.02em; font-family:'Geist',sans-serif; font-weight:600; line-height:1.05; margin:22px 0 0 0; max-width:820px; font-weight:600;}
.hero p.lead{font-size:19px; line-height:1.55; color:#C9CDD4; max-width:680px; margin:18px 0 0 0;}
.ctas{display:flex; flex-wrap:wrap; gap:12px; margin-top:28px;}
.btn{display:inline-flex; align-items:center; min-height:48px; padding:0 22px; border-radius:10px; text-decoration:none !important; font-weight:700; font-size:16px;}
.btn.p{background:#8B7CF6; color:#0E0F13 !important;} .btn.s{border:1px solid var(--darkline); color:#E8E9ED !important;}
.stats{display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; margin-top:40px;}
.stat{border:1px solid var(--darkline); border-radius:14px; padding:18px; background:var(--dark2);}
.stat .v{font-family:'Geist',sans-serif; font-weight:600; font-variant-numeric:tabular-nums; font-size:32px; color:#F2F3F5;} .stat .k{font-size:15px; color:#E8E9ED; margin-top:4px;} .stat .d{font-size:13px; color:var(--darkmuted); margin-top:6px; line-height:1.45;}
.sec-h{font-size:34px; margin:0 0 6px 0; color:var(--ink);} .sec-h.top{font-size:42px; line-height:1.08;}
.pill-l{display:inline-flex; align-items:center; gap:8px; border:1px solid var(--line); background:var(--card); border-radius:999px; padding:6px 14px; font-size:14px; color:var(--muted);}
/* toggles: clearly visible in both states (the default off track is almost white) */
[data-testid='stCheckbox'] label > div:not([data-testid]){background:#8C96A3 !important; border:1px solid #6B7682 !important;}
[data-testid='stCheckbox'] label:has(input:checked) > div:not([data-testid]){background:var(--accent) !important; border-color:var(--accent) !important;}
[data-testid='stCheckbox'] label > div:not([data-testid]) > div{background:#FFFFFF !important; box-shadow:0 1px 3px rgba(0,0,0,.35);}
[data-testid='stCheckbox'] label:has(input:disabled){opacity:.55;} .sec-lead{font-size:18px; color:var(--muted); margin:0 0 18px 0;}
.scope{display:flex; gap:10px; align-items:flex-start; background:#FFF6E0; border:1px solid #F0D58A; border-left:4px solid #FFB81C; border-radius:10px; padding:10px 14px; margin:-6px 0 18px 0; font-size:15px; line-height:1.45; color:var(--ink); max-width:760px;}
.scope svg{flex:0 0 auto; margin-top:2px;}
.st-key-robox{background:#F7F5FF; border:1px solid #D9D2FF; border-radius:14px; padding:14px 16px 6px 16px; margin-bottom:6px;}
.ro-h{font-family:'Geist',sans-serif; font-weight:600; font-size:17px; color:var(--ink); margin:0 0 4px 0;} .ro-b{font-size:14px; color:var(--muted); line-height:1.45; margin:0 0 6px 0;}
.rot{width:100%; border-collapse:collapse; font-size:14px; font-variant-numeric:tabular-nums;} .rot th{text-align:left; font-weight:700; color:var(--muted); font-size:13px; padding:6px 6px; border-bottom:1px solid var(--line);}
.rot td{padding:6px; border-bottom:1px solid #EEF0F3; color:var(--ink);} .rot tr.sel td{background:#EDE9FF; font-weight:700;} .rot-wrap{overflow-x:auto;}
.rv{margin:16px 22px 0 22px; border-radius:12px; padding:12px 14px; font-size:15px; line-height:1.5; color:var(--ink);} .rv h5{margin:0; font-family:'Geist',sans-serif; font-size:19px; font-weight:700; letter-spacing:.01em;}
.rv .rk{font-size:13px; color:var(--muted); margin:0 0 6px 0;} .rv ul{margin:6px 0 0 0; padding-left:20px;} .rv p{margin:6px 0 0 0;}
.rv.ok{background:#E8F1FB; border:1px solid #9CC3EA; border-left:6px solid #1D70B8;} .rv.ok h5{color:#0B4F8A;}
.rv.no{background:#F4F6F8; border:1px solid var(--line); border-left:6px solid #4C5966;}
/* Small clickable information badges beside calculator inputs. */
[class*="st-key-calcinfo_"] [data-testid="stHorizontalBlock"]{flex-wrap:nowrap!important;gap:8px!important;}
[class*="st-key-calcinfo_"] [data-testid="stColumn"]{min-width:0!important;}
[class*="st-key-calcinfo_"] [data-testid="stColumn"]:first-child{flex:1 1 0!important;width:auto!important;}
[class*="st-key-calcinfo_"] [data-testid="stColumn"]:last-child{flex:0 0 24px!important;width:24px!important;}
[class*="st-key-calcinfo_"] [data-testid="stPopover"] button{
  width:20px!important;min-width:20px!important;height:20px!important;min-height:20px!important;
  padding:0!important;border:0!important;border-radius:50%;background:rgba(91,105,125,.09);
  color:rgba(53,66,86,.65);font-family:Georgia,serif;font-size:14px!important;
}
[class*="st-key-calcinfo_"] [data-testid="stPopover"] button [data-testid="stIconMaterial"]{display:none;}
[data-testid="stPopoverBody"]{max-width:calc(100vw - 24px)!important;overflow-wrap:anywhere;}

[data-testid="stTooltipContent"]{max-width:min(340px, calc(100vw - 32px))!important;white-space:normal!important;overflow-wrap:anywhere;}
[data-testid="stTooltipContent"] p{white-space:normal!important;}
.st-key-formcard [data-testid="stTooltipIcon"] button,
.st-key-robox [data-testid="stTooltipIcon"] button,
.st-key-calcmode [data-testid="stTooltipIcon"] button{
  width:20px!important;min-width:20px!important;height:20px!important;min-height:20px!important;
  padding:0!important;border:0!important;border-radius:50%;background:rgba(91,105,125,.09);
  color:rgba(53,66,86,.65);cursor:pointer;line-height:1;
}
.st-key-formcard [data-testid="stTooltipIcon"] button svg,
.st-key-robox [data-testid="stTooltipIcon"] button svg,
.st-key-calcmode [data-testid="stTooltipIcon"] button svg{display:none;}
.st-key-formcard [data-testid="stTooltipIcon"] button::after,
.st-key-robox [data-testid="stTooltipIcon"] button::after,
.st-key-calcmode [data-testid="stTooltipIcon"] button::after{
  content:"i";font-family:Georgia,serif;font-size:14px;font-weight:700;
}
.st-key-formcard [data-testid="stTooltipIcon"] button:hover,
.st-key-formcard [data-testid="stTooltipIcon"] button:focus-visible{color:#354256;background:rgba(91,105,125,.18);}

.st-key-formcard{background:var(--card); border-radius:18px; border:1px solid var(--line); padding:14px 16px 18px 16px;}
.st-key-resultcard{background:var(--card); border-radius:18px; border:1px solid var(--line); padding:0 0 14px 0; overflow:hidden; gap:0;}
.st-key-resultcard [data-testid='stExpander']{margin:0 16px; width:auto !important;}
.step{display:flex; align-items:center; gap:10px; font-family:'Geist',sans-serif; font-weight:600; font-size:19px; color:var(--ink); margin:6px 0 2px 0;}
.step b{display:inline-flex; align-items:center; justify-content:center; width:28px; height:28px; border-radius:50%; background:var(--accent); color:#fff; font-size:14px;}
.help{font-size:15px; color:var(--muted); margin:0 0 6px 0;}
[data-testid="stNumberInput"] input{font-size:19px; min-height:48px;}
[data-testid="stNumberInput"] button{min-width:44px;}
[data-baseweb="select"] > div{min-height:48px; font-size:17px;}
label p{font-size:16px !important; color:var(--ink) !important;}
.stButton button{min-height:48px; border-radius:10px; font-weight:700; font-size:16px; padding:0 18px;}
[data-testid="stPills"] button, [data-testid="stButtonGroup"] button{min-height:44px; font-size:16px;}
.res-wait{padding:28px; text-align:center; color:var(--muted); font-size:17px;} .res-wait h3{color:var(--ink); font-size:22px; margin:0 0 8px 0;}
.lane{padding:20px 24px;} .lane .k{font-size:15px; opacity:.9;} .lane .v{font-family:'Geist',sans-serif; font-weight:700; font-size:38px; letter-spacing:.01em;}
.res{padding:18px 22px 6px 22px; font-size:17px; line-height:1.55; color:var(--ink);}
.big{font-family:'Geist',sans-serif; font-weight:600; font-variant-numeric:tabular-nums; font-size:60px; line-height:1; letter-spacing:-0.03em; color:var(--ink);}
.sub{font-size:15px; color:var(--muted); margin-top:6px;}
.scale{position:relative; height:10px; border-radius:999px; background:#E6E9ED; margin:18px 0 4px 0;}
.scale .fill{position:absolute; left:0; top:0; height:10px; border-radius:999px; background:var(--accent);}
.scale .tick{position:absolute; top:-5px; width:2px; height:20px; background:var(--ink);}
.scale-l{position:relative; height:18px; font-family:'Geist',sans-serif; font-variant-numeric:tabular-nums; font-size:12px; color:var(--muted);}
.scale-l span{position:absolute;}
.box{border:1px solid var(--line); border-radius:12px; padding:14px 16px; margin-top:16px;}
.box h4{margin:0 0 8px 0; font-size:15px; color:var(--muted); font-weight:700; font-family:'Geist',sans-serif; letter-spacing:0;}
.row{display:flex; justify-content:space-between; gap:12px; padding:6px 0; border-top:1px solid #EEF0F3; font-size:16px;} .row:first-of-type{border-top:0;}
.row .c{font-family:'Geist',sans-serif; font-weight:700; font-variant-numeric:tabular-nums; color:var(--accent); white-space:nowrap;}
.why li{margin:4px 0;}
.badge{display:inline-block; font-size:13px; font-weight:700; padding:4px 10px; border-radius:999px; background:#EDE9FF; color:#3F2F9E;}
.ev{display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:14px;}
.evc{background:var(--card); border:1px solid var(--line); border-radius:16px; padding:22px;} .evc h3{font-size:20px; margin:0 0 8px 0; color:var(--ink);} .evc p{margin:0; font-size:16px; line-height:1.55; color:var(--ink);}
.foot{display:flex; flex-wrap:wrap; justify-content:space-between; gap:10px; border-top:1px solid var(--line); margin-top:40px; padding-top:16px; font-size:14px; color:var(--muted);}
.sticky{display:none;}

/* ---- force the light look even when Streamlit runs in its dark theme (phone/OS dark mode, or no .streamlit/config.toml) ---- */
:root, .stApp{color-scheme:light;}
.stApp, [data-testid="stMain"], [data-testid="stMainBlockContainer"]{background:var(--bg) !important; color:var(--ink) !important;}
.stApp [data-testid="stMarkdownContainer"] p, .stApp [data-testid="stMarkdownContainer"] li, .stApp [data-testid="stCaptionContainer"],
.stApp [data-testid="stWidgetLabel"] p, .stApp [data-testid="stExpander"] summary, .stApp [data-testid="stExpander"] summary p{color:var(--ink) !important;}
.stApp [data-testid="stCaptionContainer"]{color:var(--muted) !important;}
/* number inputs, text/password inputs, select boxes */
.stApp [data-testid="stNumberInputContainer"], .stApp [data-baseweb="input"], .stApp [data-testid="stTextInputRootElement"],
.stApp [data-testid="stSelectbox"] [role="group"]{background:#FFFFFF !important; border:1px solid #B8C0C9 !important; border-radius:10px !important;}
.stApp [data-testid="stNumberInputField"], .stApp [data-testid="stTextInput"] input, .stApp [data-testid="stSelectbox"] input{
  background:#FFFFFF !important; color:var(--ink) !important; -webkit-text-fill-color:var(--ink) !important;}
.stApp [data-testid="stNumberInputField"]::placeholder, .stApp [data-testid="stTextInput"] input::placeholder{color:#7A8591 !important; -webkit-text-fill-color:#7A8591 !important;}
.stApp [data-testid="stNumberInputStepDown"], .stApp [data-testid="stNumberInputStepUp"]{background:#F1F3F6 !important; color:var(--ink) !important; border-radius:8px !important;}
.stApp [data-testid="stNumberInputStepDown"]:disabled, .stApp [data-testid="stNumberInputStepUp"]:disabled{color:#A3ACB6 !important; opacity:1 !important;}
.stApp [data-testid="stNumberInputStepDown"] svg, .stApp [data-testid="stNumberInputStepUp"] svg, .stApp [data-testid="stNumberInputStepDown"] svg path, .stApp [data-testid="stNumberInputStepUp"] svg path{color:inherit !important; fill:currentColor !important; opacity:1 !important;}
.st-key-age [data-testid="stNumberInputStepDown"], .st-key-age [data-testid="stNumberInputStepUp"], .st-key-ki67 [data-testid="stNumberInputStepDown"], .st-key-ki67 [data-testid="stNumberInputStepUp"]{display:none !important;}
/* keep these pairs side by side on phones too */
.st-key-actions [data-testid="stHorizontalBlock"], .st-key-agerow [data-testid="stHorizontalBlock"]{flex-wrap:nowrap !important; gap:10px !important;}
.st-key-actions [data-testid="stColumn"], .st-key-agerow [data-testid="stColumn"]{min-width:0 !important; flex:1 1 0 !important; width:auto !important;}
.stApp [data-testid="stNumberInput"] input:disabled{background:#F1F3F6 !important;}
.stApp [data-testid="stSelectbox"] svg{fill:var(--ink) !important; color:var(--ink) !important;}
[role="listbox"], [role="listbox"] [role="option"]{background:#FFFFFF !important; color:var(--ink) !important;}
[role="listbox"] [role="option"][data-focused="true"], [role="listbox"] [role="option"]:hover{background:#EDE9FF !important;}
/* pills and segmented controls */
.stApp [data-testid="stButtonGroup"] button{background:#FFFFFF !important; color:var(--ink) !important; border:1px solid #B8C0C9 !important;}
.stApp [data-testid="stButtonGroup"] button p{color:inherit !important;}
.stApp [data-testid="stButtonGroup"] button[aria-checked="true"]{background:#EDE9FF !important; color:#3F2F9E !important; border:1.5px solid var(--accent) !important; font-weight:700;}
/* buttons */
.stApp [data-testid="stBaseButton-primary"], .stApp [data-testid="stBaseButton-primaryFormSubmit"]{background:var(--accent) !important; color:#FFFFFF !important; border:1px solid var(--accent) !important;}
.stApp [data-testid="stBaseButton-primary"] p, .stApp [data-testid="stBaseButton-primaryFormSubmit"] p{color:#FFFFFF !important;}
.stApp [data-testid="stBaseButton-secondary"], .stApp [data-testid="stBaseButton-secondaryFormSubmit"], .stApp [data-testid="stDownloadButton"] button{
  background:#FFFFFF !important; color:var(--ink) !important; border:1px solid #B8C0C9 !important;}
.stApp [data-testid="stBaseButton-secondary"] p, .stApp [data-testid="stDownloadButton"] button p{color:var(--ink) !important;}
/* expanders and the login form */
.stApp [data-testid="stExpander"] details{background:#FFFFFF !important; border:1px solid var(--line) !important; border-radius:12px !important;}
.stApp [data-testid="stForm"]{background:#FFFFFF !important; border:1px solid var(--line) !important;}
.stApp [data-testid="stIconMaterial"]{color:var(--ink) !important;}

@media (max-width: 760px){
  /* Let input labels grow vertically; keep help triggers in their own space. */
  :is(.st-key-formcard, .st-key-robox, .st-key-calcmode) [data-testid="stWidgetLabel"],
  :is(.st-key-formcard, .st-key-robox, .st-key-calcmode) [data-testid="stWidgetLabel"] > div,
  :is(.st-key-formcard, .st-key-robox, .st-key-calcmode) [data-testid="stWidgetLabel"] [data-testid="stMarkdownContainer"],
  :is(.st-key-formcard, .st-key-robox, .st-key-calcmode) [data-testid="stWidgetLabel"] p{
    white-space:normal!important;overflow:visible!important;text-overflow:clip!important;
    -webkit-line-clamp:unset!important;max-height:none!important;height:auto!important;
    overflow-wrap:anywhere;min-width:0;
  }
  :is(.st-key-formcard, .st-key-robox) [data-testid="stCheckbox"] label{width:100%;align-items:flex-start;}
  :is(.st-key-formcard, .st-key-robox) [data-testid="stCheckbox"] [data-testid="stWidgetLabel"]{flex:1 1 auto;}
  :is(.st-key-formcard, .st-key-robox) [data-testid="stCheckbox"] label > div:not([data-testid]){flex-shrink:0;}
  :is(.st-key-formcard, .st-key-robox, .st-key-calcmode) [data-testid="stTooltipIcon"]{flex-shrink:0;}

  .block-container{padding:0 14px 96px 14px !important;}
  .hero{padding:32px 22px 26px 22px; border-radius:16px;} .hero .hh{font-size:30px;} .sec-h.top{font-size:30px;} .hero p.lead{font-size:17px;}
  .stats{grid-template-columns:repeat(2,minmax(0,1fr));} .stat .v{font-size:26px;}
  .ev{grid-template-columns:1fr;} .sec-h{font-size:26px;} .big{font-size:46px;} .lane .v{font-size:30px;}
  .st-key-actions [data-testid="stColumn"]:nth-child(3){display:none !important;}
  .sticky{display:flex; position:fixed; left:12px; right:12px; bottom:calc(60px + env(safe-area-inset-bottom)); z-index:1000; align-items:center; justify-content:space-between; gap:10px;
          padding:10px 14px; border-radius:14px; box-shadow:0 6px 24px rgba(0,0,0,.25); font-weight:700; font-size:15px; line-height:1.2; text-decoration:none !important; white-space:nowrap; overflow:hidden;}
  .sticky span{overflow:hidden; text-overflow:ellipsis;} .sticky .go{flex:0 0 auto; font-size:18px;}
  .block-container{padding-bottom:150px !important;}
  .sticky .mono{font-family:'Geist',sans-serif; font-variant-numeric:tabular-nums;}
}
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------- password gate
# The password lives in Streamlit Secrets (APP_PASSWORD) or the BRCA_APP_PASSWORD environment variable, never in the code.
# With neither set the app stays closed, except locally with BRCA_NO_PASSWORD=1.
def _password():
    try:
        pw = st.secrets.get("APP_PASSWORD")
    except Exception:
        pw = None
    return pw or os.environ.get("BRCA_APP_PASSWORD")
if not st.session_state.get("auth"):
    PW = _password()
    if not PW and os.environ.get("BRCA_NO_PASSWORD") == "1":
        st.session_state.auth = True
    else:
        _, mid, _ = st.columns([1, 2, 1])
        with mid:
            st.html(f"""<div style='margin-top:12vh; text-align:center'>
<svg width='44' height='44' viewBox='0 0 24 24' fill='none' stroke='#6D5BD0' stroke-width='2' aria-hidden='true'><rect x='4' y='11' width='16' height='10' rx='2'/><path d='M8 11V7a4 4 0 0 1 8 0v4'/></svg>
<h1 class='disp' style='font-size:30px; margin:14px 0 6px 0; color:var(--ink)'>{T['brand']}</h1>
<p style='font-size:18px; margin:0; color:var(--ink)'>{T['login_h']}</p><p style='font-size:15px; color:var(--muted); margin:6px 0 0 0'>{T['login_b']}</p></div>""")
            if not PW:
                st.error(T["login_missing"]); st.stop()
            with st.form("login", border=True):
                pw_in = st.text_input(T["login_lbl"], type="password", key="pw_in")
                go = st.form_submit_button(T["login_btn"], type="primary", use_container_width=True)
            if go:
                if hmac.compare_digest(pw_in.encode("utf-8"), str(PW).encode("utf-8")):
                    st.session_state.auth = True; st.rerun()
                time.sleep(1.0); st.error(T["login_bad"])
            st.segmented_control("Dil / Language", ["tr", "en"], default="tr", format_func=lambda x: x.upper(), key="lang_sel", label_visibility="collapsed")
        st.stop()

# ---------------------------------------------------------------- top bar + language
tb1, tb2 = st.columns([5, 1], vertical_alignment="center")
with tb1:
    st.html(f"<div class='topbar'><svg width='20' height='20' viewBox='0 0 24 24' fill='none' stroke='#6D5BD0' stroke-width='2' aria-hidden='true'><path d='M7 3c0 6 10 6 10 12s-10 6-10 6'/><path d='M17 3c0 6-10 6-10 12s10 6 10 6'/></svg><span class='disp'>{T['brand']}</span><span class='ver'>{S['build']}</span>"
            + (f"<span class='badge'>{T['rule_b_badge']}</span>" if rule == "B" else "") + f"</div><div class='research'>{T['research']}</div>")
with tb2:
    st.segmented_control("Dil / Language", ["tr", "en"], default="tr", format_func=lambda x: x.upper(), key="lang_sel", label_visibility="collapsed")

# ---------------------------------------------------------------- self-test (before anything is calculated)
ok_all = ST_OK == ST_N
if not ok_all:
    st.error(T["pill_bad"].format(ok=ST_OK, n=ST_N)); st.stop()

# ---------------------------------------------------------------- research presentation / calculator navigation
st.session_state.setdefault("app_view", {"arastirma": "research", "model": "model", "rehber": "guide"}.get(st.query_params.get("sayfa"), "calculator"))
view = st.segmented_control(
    "Görünüm" if L == "tr" else "View", ["calculator", "research", "model", "guide"],
    format_func=lambda key: ({"calculator": "Hesaplayıcı", "research": "Araştırma özeti", "model": "Model ayrıntıları", "guide": "Model rehberi"} if L == "tr" else
                            {"calculator": "Calculator", "research": "Research overview", "model": "Model details", "guide": "Model guide"})[key],
    key="app_view", selection_mode="single", required=True)
previous_view = st.session_state.get("_active_view", "calculator")
if view != previous_view:
    if previous_view == "calculator":
        # Streamlit prunes hidden widgets. Keep their values across a presentation visit.
        keys = set(DEFAULTS) | {"capacity_period", "capacity_strategy",
                                "capacity_budget_cv", "capacity_budget_temporal"}
        st.session_state["_calculator_snapshot"] = {key: st.session_state[key] for key in keys if key in st.session_state}
    elif view == "calculator":
        for key, value in st.session_state.get("_calculator_snapshot", {}).items():
            st.session_state[key] = value
st.session_state["_active_view"] = view
if view == "guide":
    st.query_params["sayfa"] = "rehber"
    st.query_params["dil"] = L
    st.session_state["_teaching_dil_seen"] = L
    st.info(T["v62_page"])
    model_guide.render_model_guide(L)
    st.stop()
if view == "model":
    st.query_params["sayfa"] = "model"
    st.query_params["dil"] = L
    st.session_state["_teaching_dil_seen"] = L
    model_v7_page.render_model_v7(L)
    model_teaching.render_model_teaching(L)
    st.stop()
if view == "research":
    if st.query_params.get("sayfa") != "arastirma":
        st.query_params["sayfa"] = "arastirma"
    st.info(T["v62_page"])
    render_research_overview(L, M["n"])
    st.stop()
elif "sayfa" in st.query_params:
    del st.query_params["sayfa"]

def toggle_with_info(target, label, key, lang, **kwargs):
    # Keep the help trigger outside the toggle label: clicks on nested help
    # buttons otherwise bubble to the switch and change its value.
    with target.container(key="calcinfo_" + key):
        control, info = st.columns([12, 1], gap="small", vertical_alignment="center")
        control.toggle(label, key=key, **kwargs)
        with info.popover("i", key="info_" + key):
            st.markdown("**" + label + "**")
            st.write(input_help(lang, key))


# ---------------------------------------------------------------- calculator (model v7)
st.info(T["v7_note"])
with st.expander(T["audit_exp"]):
    st.html(calculator_audit_body(L))
    st.write(calculator_update_requirements(L))
st.html(f"<div id='hesapla'></div><p style='margin:18px 0 10px 0'><span class='pill-l'><span class='dot' style='background:#1E9E61'></span>{T['pill_ok'].format(ok=ST_OK, n=ST_N)}</span></p>"
        f"<h1 class='sec-h top'>{T['calc_h']}</h1><p class='sec-lead'>{T['calc_lead']}</p>"
        f"<div class='scope' role='note'><span>{T['scope']}</span></div>")
with st.container(key="actions"):
    b1, b2, _ = st.columns([1, 1, 3])
b1.button(T["example"], on_click=load, args=(EXAMPLE,), type="primary", use_container_width=True, key="btn_example")
b2.button(T["clear"], on_click=load, args=(DEFAULTS,), use_container_width=True, key="btn_clear")

left, right = st.columns([7, 5], gap="large")
with left:
    with st.container(key="formcard"):
        st.html(f"<div class='step'><b>1</b>{T['step1']}</div>")
        st.number_input(T["age"], min_value=18, max_value=95, step=1, placeholder=T["age_ph"], key="age", help=input_help(L, "age"))
        st.pills(T["dx"], ["breast", "bilateral", "breast_ovary", "ovarian", "male"], selection_mode="single", format_func=lambda x: T["dx_lbl"][x], key="dx", help=input_help(L, "dx"))
        dx = st.session_state.dx or "breast"; ovarian = dx == "ovarian"
        if ovarian:
            st.session_state.tnbc = "unknown"
        st.segmented_control(T["grade"], ["unknown", "g1", "g2", "g3"], format_func=lambda x: T["grade_lbl7"][x], key="grade", help=T["grade_help7"])
        st.segmented_control(T["tnbc_ov"] if ovarian else T["tnbc"], ["unknown", "no", "yes"], format_func=lambda x: T["yn_lbl"][x], key="tnbc",
                             help=T["tnbc_help7"], disabled=ovarian)
        st.selectbox(T["region"], ["unknown"] + M7["categorical"]["region"], format_func=lambda x: T["reg_lbl7"].get(x, x), key="region", help=T["region_help7"])
        st.html(f"<div class='step' style='margin-top:14px'><b>2</b>{T['step2']}</div><p class='help'>{T['fam_help']}</p>")
        f1, f2 = st.columns(2)
        for i, k in enumerate(["fdr_breast_lt40", "fdr_breast_ge40", "fdr_ovary", "sdr_breast_lt40"]):
            (f1 if i < 2 else f2).number_input(T["fam"][k], min_value=0, max_value=6, step=1, key=k, help=input_help(L, k))
        more = sum(st.session_state[k] for k in ["sdr_breast_ge40", "sdr_ovary", "tdr_breast", "fdr_other"])
        with st.expander(T["fam_more"] + (f" · {more}" if more else "")):
            g1, g2 = st.columns(2)
            for i, k in enumerate(["sdr_breast_ge40", "sdr_ovary", "tdr_breast", "fdr_other"]):
                (g1 if i < 2 else g2).number_input(T["fam"][k], min_value=0, max_value=6, step=1, key=k, help=input_help(L, k))
        st.html(f"<div class='step' style='margin-top:14px'><b>3</b>{T['step3']}</div><p class='help'>{T['urg_help']}</p>")
        toggle_with_info(st, T["urg_dec"], "urg_dec", L)
        toggle_with_info(st, T["urg_fam"], "urg_fam", L)

ss = st.session_state
with right:
    with st.container(key="resultcard"):
        if ss.age is None:
            st.html(f"<div class='res-wait'><h3>{T['wait_h']}</h3><p>{T['wait_b']}</p></div>")
            d = None
        else:
            v = dict(age=float(ss.age), dx=dx,
                     grade=None if ss.grade in (None, "unknown") else ss.grade,
                     tnbc=0 if ovarian else (None if ss.tnbc in (None, "unknown") else int(ss.tnbc == "yes")),
                     region=None if ss.region in (None, "unknown") else ss.region,
                     **{k: int(ss[k]) for k in calc.FAMILY}, urg_dec=bool(ss.urg_dec), urg_fam=bool(ss.urg_fam))
            r = calc.predict(v); p = r["p_cal"]; d = calc.decide(v, rule)
            act = T["act"][d["lane"]] + (" " + T["rapid"] if d["rapid"] else "") + (" " + T["famtest"] if ss.urg_fam else "")
            n = calc.one_in_n(p); frac = T["one_in"].format(n=n) if n >= 2 else T["one_in_half"]
            pc = calc.percentile(p); pc_txt = T["pctl_top"] if pc >= 100 else T["pctl"].format(p=pc)
            fill = min(100, p / 0.40 * 100)
            items = "".join(f"<div class='row'><span>{it[L]}{' ×' + str(it['x']) if it['x'] > 1 else ''}</span><span class='c'>+{it['c']}</span></div>" for it in d["items"]) \
                    or f"<div class='row'><span>{T['no_pts']}</span><span class='c'>0</span></div>"
            why = [T["why_card"].format(t=d["total"], l=T["lane_lc"][d["pl"]]) + ("" if rule == "A" else T["why_card_b"]),
                   T["why_model"].format(p=pct(p), l=T["lane_lc"][d["ml"]])]
            if ss.urg_dec: why.append(T["why_urg_dec"])
            if ss.urg_fam: why.append(T["why_urg_fam"])
            if "ovarian" in d["step0"]: why.append(T["why_ovarian"])
            if "male" in d["step0"]: why.append(T["why_male"])
            lvl = "low" if p < M7["triage_95_nested_mean_threshold"] else "mid" if p < 0.10 else "high"
            counsel = T["counsel_fam"] if ss.urg_fam else T["counsel_" + lvl].format(f=frac.replace("≈ ", ""))
            if ss.urg_fam:
                st.warning(T["counsel_fam"])
            notes = ""
            if r["has_blank_fields"]:
                lo, hi = r["p_range"]
                notes += f"<p class='help' style='margin:10px 0 0 0'>{T['range_note'].format(f=', '.join(T['blank_lbl'][b] for b in r['blank_fields']), lo=pct(lo), hi=pct(hi))}</p>"
            if dx in ("ovarian", "breast_ovary"):
                notes += f"<p class='help' style='margin:6px 0 0 0'>{T['ovarian_note']}</p>"
            probability_html = (
                f"<div class='big' style='font-size:24px'>{T['family_result']}</div><p>{T['counsel_fam']}</p>"
                if ss.urg_fam else
                f"<div class='big' data-testid='pcal'>{pct(p)}</div>"
                f"<div class='sub'>{T['prob']} · {frac} · {pc_txt} · {T['cohort'].format(p=pct(M7['prevalence']))}</div>"
                f"<div class='scale' role='img' aria-label='{pct(p)}'><div class='fill' style='width:{fill:.1f}%'></div><div class='tick' style='left:25%'></div><div class='tick' style='left:50%'></div></div>"
                f"<div class='scale-l'><span style='left:0'>0</span><span style='left:25%; transform:translateX(-50%)'>{pct(0.10, 0)}</span><span style='left:50%; transform:translateX(-50%)'>{pct(0.20, 0)}</span><span style='right:0'>{pct(0.40, 0)}+</span></div>"
                f"{notes}"
            )
            if ss.urg_fam:
                why[1] += T["family_model_note"]
            st.html(f"""
<div class='lane' id='sonuc' style='background:{LANE_BG[d['lane']]}; color:{LANE_FG[d['lane']]}'><div class='k'>{T['lane_kicker']}</div><div class='v'>{T['lanes'][d['lane']]}</div></div>
<div class='res'>
<p style='margin:0 0 16px 0'><b>{act}</b></p>
{probability_html}
<div class='box'><h4>{T['card']} · <span class='mono' style='color:var(--ink)'>{d['total']}</span> {T['pts']}</h4>{items}</div>
<div class='box'><h4>{T['why']}</h4><ul class='why' style='margin:0; padding-left:20px'>{''.join(f'<li>{w}</li>' for w in why)}</ul>
<p style='margin:8px 0 0 0; font-size:14px; color:var(--muted)'>{T['why_rule_a'] if rule == 'A' else T['why_rule_b']} {T['fulltest']}</p></div>
</div>""")
            with st.expander(T["counsel_h"], expanded=bool(ss.urg_fam)):
                st.write(counsel)
                st.caption(f"**{T['not_h']}.** {T['not_b']}")
            with st.expander(T["family_h"]):
                st.markdown(T["family_b"])
                st.caption(T["family_src"])

# mobile: a result bar fixed at the bottom of the screen
if d is not None:
    st.html(f"<a class='sticky' href='#sonuc' style='background:{LANE_BG[d['lane']]}; color:{LANE_FG[d['lane']]}'><span>{T['lanes'][d['lane']]}</span>"
            f"<span class='mono'>{T['family_result'] if ss.urg_fam else pct(p)} · {d['total']} {T['pts']}</span><span class='go' aria-label='{T['sticky_go']}'>↓</span></a>")

# ---------------------------------------------------------------- about band (was the hero; now below the calculator)
st.html(f"""<section class='hero' style='margin-top:56px'>
<h2 class='hh'>{T['h1']}</h2><p class='lead'>{T['lead']}</p>
<div class='ctas'><a class='btn p' href='#guven'>{T['cta1']}</a><a class='btn s' href='#kart'>{T['cta2']}</a></div>
<div class='stats'>
<div class='stat'><div class='v'>{pct(S['covered'], 0)}</div><div class='k'>{T['s1']}</div><div class='d'>{T['s1b'].format(m=round(100 * S['moved']))}</div></div>
<div class='stat'><div class='v'>{num(S['auc'], 2)}</div><div class='k'>{T['s2_7']}</div><div class='d'>{T['s2b_7']}</div></div>
<div class='stat'><div class='v'>{ST_OK}/{ST_N}</div><div class='k'>{T['s3_7']}</div><div class='d'>{T['s3b_7']}</div></div>
<div class='stat'><div class='v'>{n_int(S['n'])}</div><div class='k'>{T['s4']}</div><div class='d'>{T['s4b'].format(pos=S['n_pos'], y0=S['year_min'], y1=S['year_max'])}</div></div>
</div></section>""")

# ---------------------------------------------------------------- evidence
st.caption(T["policy_evidence"].format(rule=rule))
st.html(f"""<div id='guven'></div><h2 class='sec-h' style='margin-top:48px'>{T['ev_h']}</h2>
<div class='ev'>
<div class='evc'><h3>{T['ev1']}</h3><p>{T['ev1b'].format(m=round(100 * S['moved']), c=round(100 * S['covered']))}</p></div>
<div class='evc'><h3>{T['ev2']}</h3><p>{T['ev2b_7'].format(ok=ST_OK, n=ST_N)}</p></div>
<div class='evc'><h3>{T['ev3']}</h3><p>{T['ev3b_7'].format(y0=S['year_min'], y1=S['year_max'])}</p></div>
</div>""")

st.info(T["capacity_v62"])
render_capacity_explorer(core.M, L)

st.html(f"<div id='kart'></div><h2 class='sec-h' style='margin-top:40px'>{T['card_h']}</h2><p class='sec-lead'>{T['card_b']}</p>")
_pdf = os.path.join(HERE, "assets", "BRCA_Oncelik_Algoritmasi_v7_TR.pdf")
if os.path.exists(_pdf):
    with open(_pdf, "rb") as fh:
        st.download_button(T["card_dl"], fh.read(), file_name="BRCA_Oncelik_Algoritmasi_v7_TR.pdf", mime="application/pdf", key="dl_pdf")

st.html(f"<div class='foot'><span>{T['foot']}</span><span class='mono'>{T['build_7'].format(b=S['build'])}</span></div>")
