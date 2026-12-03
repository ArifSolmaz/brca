"""Build the one-page Turkish v7 paper card (assets/BRCA_Oncelik_Algoritmasi_v7_TR.pdf) from model_v7.json."""
import json, os
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pdfmetrics.registerFont(TTFont("DV", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DVB", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DVB", italic="DV", boldItalic="DVB")
M = json.load(open(os.path.join(HERE, "model_v7.json"), encoding="utf-8"))
L = M["validation_v7_full_1284"]["lanes"]["lanes_combined_with_step0"]
pc = lambda x: f"%{round(100 * x)}"
ti = lambda n: f"{n:,}".replace(",", ".")
P = {it["key"]: it["points"] for it in M["points"]["items"]}

h1 = ParagraphStyle("h1", fontName="DVB", fontSize=15, leading=18)
sub = ParagraphStyle("sub", fontName="DV", fontSize=7.8, leading=10, textColor=colors.HexColor("#4C5966"))
h2 = ParagraphStyle("h2", fontName="DVB", fontSize=10, leading=13, spaceBefore=6)
b = ParagraphStyle("b", fontName="DV", fontSize=8.6, leading=11.2)
sm = ParagraphStyle("sm", fontName="DV", fontSize=7.6, leading=9.8, textColor=colors.HexColor("#333333"))
cell = ParagraphStyle("c", fontName="DV", fontSize=8.4, leading=10.4)
cellb = ParagraphStyle("cb", fontName="DVB", fontSize=8.4, leading=10.4)

def pts(rows):
    return [[Paragraph(a, cell), Paragraph(f"+{p}" if p else "0", cellb)] for a, p in rows]

card = [[Paragraph("Bulgu", cellb), Paragraph("Puan", cellb)],
        [Paragraph("<b>Tanı — birini seçin</b>", cell), ""]] + pts([
    ("Tek taraflı kadın meme kanseri", 0), ("Bilateral meme kanseri", P["bilateral"]), ("Meme + over kanseri (aynı hasta)", P["breast_ovary"]),
    ("Yalnız over kanseri", P["ovarian"]), ("Erkek meme kanseri", P["male"])]) + [
        [Paragraph("<b>Tümör</b> (üçlü negatiflik yalnız meme tümöründe)", cell), ""]] + pts([
    ("Üçlü negatif tümör", P["tnbc"]), ("Grade 3", P["grade3"])]) + [
        [Paragraph("<b>Aile öyküsü</b> — kişi başına, her satırda en çok 2 kişi", cell), ""]] + pts([
    ("1. derece, meme kanseri < 40 yaş", P["fdr_breast_lt40"]), ("1. derece, meme kanseri ≥ 40 yaş", P["fdr_breast_ge40"]),
    ("2. derece, meme kanseri", P["sdr_breast"]), ("3.–4. derece, meme kanseri", P["tdr_breast"]),
    ("1. derece, over kanseri", P["fdr_ovary"]), ("2.–4. derece, over kanseri", P["sdr_ovary"])])
t_card = Table(card, colWidths=[72 * mm, 14 * mm])
t_card.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D9DEE3")), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EEF0F3")),
                            ("SPAN", (0, 1), (1, 1)), ("SPAN", (0, 7), (1, 7)), ("SPAN", (0, 10), (1, 10)),
                            ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#F7F8FA")), ("BACKGROUND", (0, 7), (-1, 7), colors.HexColor("#F7F8FA")),
                            ("BACKGROUND", (0, 10), (-1, 10), colors.HexColor("#F7F8FA")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("ALIGN", (1, 0), (1, -1), "CENTER")]))

lanes = Table([[Paragraph("<b>ACİL</b> · ≥ 5 puan", cell), Paragraph("Tam test* hemen; paralel hızlı ilk test: BRCA1 MLPA + c.5266dupC", cell)],
               [Paragraph("<b>ÖNCELİKLİ</b> · 4 puan", cell), Paragraph("Tam test* sıranın önüne", cell)],
               [Paragraph("<b>NORMAL</b> · 0–3 puan", cell), Paragraph("Tam test* olağan sırada", cell)]], colWidths=[34 * mm, 52 * mm])
lanes.setStyle(TableStyle([("BACKGROUND", (0, 0), (0, 0), colors.HexColor("#F6C9C4")), ("BACKGROUND", (0, 1), (0, 1), colors.HexColor("#FFE7B3")),
                           ("BACKGROUND", (0, 2), (0, 2), colors.HexColor("#C9E8D6")), ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D9DEE3")),
                           ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))

left = [Paragraph("Akış (her hasta için, tanı/biyopsi günü)", h2),
        Paragraph("<b>Adım 0 · Kurallar.</b> Ameliyat veya sistemik tedavi kararı bu sonuca bağlıysa → <b>ACİL</b>. "
                  "Ailede belgelenmiş P/LP BRCA1/2 varyantı varsa (VUS değil) → en az <b>ÖNCELİKLİ</b>; önce o varyanta özgü hedefli test. "
                  "<b>Over kanseri</b> (meme + over dahil) ve <b>erkek meme kanseri</b> → puandan bağımsız en az <b>ÖNCELİKLİ</b>.", b), Spacer(1, 4),
        Paragraph("<b>Adım 1 · Puan kartı.</b> Yandaki tabloyu topla. Hesaplayıcı varsa model olasılığına da bak: ≥ %10 → öncelikli, ≥ %20 → acil.", b), Spacer(1, 4),
        Paragraph("<b>Adım 2 · Şerit</b> = Adım 0, puan kartı ve modelin en yükseği.", b), Spacer(1, 6), lanes, Spacer(1, 4),
        Paragraph("Herkes tam test olur; şerit yalnız sırayı değiştirir. Hızlı test negatifse hiçbir şey dışlanmaz.<br/>"
                  "* Tam test = dizileme + büyük delesyon/duplikasyon analizi.", sm),
        Paragraph("Kural ne yapıyor?", h2),
        Paragraph(f"İç içe çapraz doğrulama, 5 tekrar ortalaması ({ti(M['n'])} hasta, {M['n_pos']} taşıyıcı). Kart + model + Adım 0 kuralı:", b),
        Paragraph(f"• öne alınan hasta payı <b>{pc(L['prioritised_share']['mean'])}</b> · kapsanan taşıyıcı payı <b>{pc(L['carriers_prioritised']['mean'])}</b><br/>"
                  f"• acil şeritteki hasta payı {pc(L['urgent_share']['mean'])} · acil şeritteki taşıyıcı payı {pc(L['carriers_in_urgent']['mean'])}<br/>"
                  f"• model ayırt etme gücü (AUC) " + f"{M['validation_v7_full_1284']['auc_per_repeat_mean']:.2f}".replace(".", ","), b), Spacer(1, 3),
        Paragraph("Normal sırada da taşıyıcı vardır (çoğu BRCA2). Model BRCA2 taşıyıcılarını zayıf ayırır; düşük puan “test etmeyin” demek değildir.", sm)]
right = [Paragraph("Puan kartı", h2), t_card, Spacer(1, 4),
         Paragraph("Bilinmeyen bulgu puan almaz ama “yok” demek değildir. v6.2'deki “yaş < 40” ve “Ki-67 ≥ %30” maddeleri v7'de yoktur.", sm)]
body = Table([[left, right]], colWidths=[92 * mm, 90 * mm])
body.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (0, 0), 8)]))

out = os.path.join(HERE, "assets", "BRCA_Oncelik_Algoritmasi_v7_TR.pdf")
doc = SimpleDocTemplate(out, pagesize=A4, leftMargin=14 * mm, rightMargin=14 * mm, topMargin=12 * mm, bottomMargin=12 * mm,
                        title="BRCA1/2 Test Öncelik Algoritması v7", author="Prof. Dr. Hülya Yazıcı · Dr. Öğr. Üyesi Arif Solmaz")
doc.build([Paragraph("BRCA1/2 Test Öncelik Algoritması · v7", h1),
           Paragraph(f"İÜ Onkoloji Enstitüsü kohortu · {ti(M['n'])} hasta ({ti(M['n_breast'])} meme + {M['n_ovary']} over), {M['n_pos']} taşıyıcı · "
                     "Prof. Dr. Hülya Yazıcı · Dr. Öğr. Üyesi Arif Solmaz (İSTÜN) · 3 Aralık 2026 · araştırma amaçlıdır, klinik onaylı değildir", sub),
           Spacer(1, 6), body,
           Spacer(1, 8), Paragraph("Tek merkez, geriye dönük veri; dış ve ileriye dönük doğrulama yapılmadı. Ki-67 ve over hastalarının aile öyküsü/grade verisi modelde yok. "
                                   "Klinik aciliyetin etkisi hasta grubunda ölçülemedi. Hesaplayıcı: brca-istun.streamlit.app", sm)])
print(out)
