# -*- coding: utf-8 -*-
"""
Script Pembangun Master Naskah Skripsi Lengkap DRAF 2
Output: d:/SKRIPSI INFORMATIKA/01_DOKUMEN_SKRIPSI/Naskah_Draf_Utama/DRAF NASKAH SKRIPSI LENGKAP 2.docx

Memperbarui seluruh naskah skripsi agar selaras 100% dengan formulasi ilmiah:
1. Formulasi Target: Klasifikasi Multikelas Arah Momentum Terarah (Triple-Barrier Method, H=48 bar / 12 jam, adaptive ATR Zone-SL, R:R 1:2.0).
2. Representasi Fitur: 97 Fitur Multidomain Kausal Stasioner (NewDXY-97F Frozen Protocol).
3. Integritas Data: Strictly Causal, Closed Bars, Zero Lookahead Leakage, Purging Buffer 96 bar.
4. Model & Inferensi: LightGBM GBDT Multikelas dengan aktivasi Softmax (P(0), P(1), P(2)).
5. Sistem Pendukung Keputusan (DSS): Selective Prediction with Reject Option (Chow, 1970) dengan margin keyakinan |P(Buy) - P(Sell)| >= 0.08 dan gerbang volatilitas GK >= 0.85 (BUY, SELL, STANDBY).
6. Analogi Radar Cuaca Navigasi Penerbangan & Sistem Pendukung Keputusan di Latar Belakang dan Pembahasan.
"""

import os
import sys
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import nsdecls, qn

SRC_DOCX = r"d:\SKRIPSI INFORMATIKA\DRAF NASKAH SKRIPSI LENGKAP 1.docx"
DST_DOCX = r"d:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF NASKAH SKRIPSI LENGKAP 2.docx"

doc = docx.Document(SRC_DOCX)
print(f"Loaded {SRC_DOCX}. Total paragraphs: {len(doc.paragraphs)}, Total tables: {len(doc.tables)}")

# ==============================================================================
# 1. UPDATE FRONT MATTER (ABSTRAK & ABSTRACT)
# ==============================================================================
print("Updating Front Matter Abstrak & Abstract...")

abstrak_id_p1 = (
    "Pasar keuangan derivatif spot emas dunia (XAUUSD) memiliki dinamika mikrostruktur harga yang sangat volatil, "
    "non-stasioner, dan didominasi oleh derau acak (random walk noise) pada skala intraday frekuensi menengah (M15). "
    "Pada literatur terdahulu, sebagian besar pendekatan machine learning memperlakukan peramalan harga finansial sebagai "
    "masalah regresi nominal univariat yang rentan terhadap spurious correlation dan overfitting, serta sering mengalami kebocoran data "
    "temporal (lookahead bias) akibat rekayasa fitur dari lilin yang belum ditutup (open bar) dan penyelarasan data "
    "intermarket yang tidak sinkron. Selain itu, model prediktif konvensional cenderung memaksakan prediksi (forced prediction) pada seluruh "
    "kondisi pasar tanpa mempertimbangkan tingkat ketidakpastian (epistemic uncertainty), sehingga menghasilkan sinyal palsu "
    "pada fase konsolidasi pasar."
)

abstrak_id_p2 = (
    "Penelitian ini menerapkan arsitektur pembelajaran mesin berbasis algoritma Light Gradient Boosting Machine (LightGBM) "
    "untuk memprediksi probabilitas bersyarat arah momentum pergerakan harga multikelas (3-kelas: Kelas 0 = Noise/Chop, Kelas 1 = Buy, dan Kelas 2 = Sell) "
    "pada pasangan XAUUSD timeframe M15 dengan formulasi pelabelan Path-Dependent Scale-Invariant Triple-Barrier (horizon waktu H = 48 bar / 12 jam, "
    "Zone-SL adaptif ATR, dan rasio target asimetris Risk-to-Reward 1:2,0). Sistem mengekstraksi 97 fitur prediktor multidomain stasioner (NewDXY-97F) "
    "yang mencakup geometri lilin mikrostruktur M15, filter tren multi-timeframe (H1 dan H4), transmisi intermarket Indeks Dolar AS (DXY) kausal "
    "(mencakup tren DXY H1/H4 serta korelasi bergulir XAU-DXY), proksi rezim volatilitas makroekonomi (Garman-Klass Volatility), dan struktur likuiditas "
    "Smart Money Concepts (SMC) kausal. Seluruh fitur direkayasa secara strictly causal (closed candle) tanpa kebocoran data masa depan, disertai "
    "purging buffer 96 bar pada pemisahan kronologis dataset 56.087 bar M15 (periode Juli 2024 hingga November 2026) dengan 5.000 bar uji "
    "out-of-sample (OOS). Pada lapisan inferensi Sistem Pendukung Keputusan (DSS), diterapkan mekanisme Selective Prediction with Reject Option (Teori Chow 1970) "
    "yang memadukan ambang batas margin keyakinan |P(Buy) - P(Sell)| >= 0,08 dengan penyaring volatilitas rendah GK_Vol_Ratio >= 0,85 guna menghasilkan rekomendasi "
    "BUY, SELL, atau STANDBY (menolak mengambil keputusan saat informasi tidak memadai)."
)

abstrak_id_p3 = (
    "Berdasarkan hasil evaluasi empiris kausal murni pada 5.000 bar uji OOS, model usulan LightGBM Tuned (REF-27) "
    "mencatat Directional ROC-AUC (Buy vs Sell) sebesar 0,5628 (OvR-AUC 0,5387, Macro F1 35,29%, Log-Loss 1,0946), mengungguli Dummy (AUC 0,5000), "
    "Random Forest (0,5552), dan XGBoost (0,5567). Penerapan selective prediction dengan opsi tolak membukukan kinerja OOS bersih +$449,83 pada protokol eksekusi "
    "Zone-SL R:R 1:2,0 (161 transaksi, Win Rate 39,13%, Profit Factor 1,40, Max Drawdown $139,10; serta +$588,78 PF 1,58 pada pengujian penuh 56.082 bar). "
    "Uji ketahanan meloloskan Walk-Forward Analysis 4/4 lipatan positif (+1.684,5 USD), 10.000 simulasi Monte Carlo dengan P(Profit > 0) = 99,19%, "
    "serta profit positif di seluruh rezim pasar (Bull, Bear, Chop). Analisis Normalized Feature Gain dan Leave-One-Domain-Out Ablation mengonfirmasi bahwa tren H4, "
    "tren DXY H4 (peringkat ke-2 global), rezim volatilitas makro, dan struktur zona SMC memberikan kontribusi fundamental terhadap ketahanan prediksi."
)

abstract_en_p1 = (
    "The global gold spot financial market (XAUUSD) exhibits highly volatile, non-stationary market dynamics dominated by random walk "
    "noise at the intraday medium-frequency scale (M15). Existing literature predominantly formulates financial forecasting as univariate nominal price regression, "
    "which is inherently prone to spurious correlations and overfitting, while frequently suffering from temporal data leakage (lookahead bias) "
    "caused by feature extraction from unclosed candles and unsynchronized intermarket data alignment. Furthermore, conventional predictive models "
    "indiscriminately force predictions across all market regimes without accounting for epistemic uncertainty, yielding deceptive signals during "
    "choppy market consolidation phases."
)

abstract_en_p2 = (
    "This study implements a machine learning architecture based on the Light Gradient Boosting Machine (LightGBM) algorithm to "
    "predict the 3-class conditional directional movement probabilities (Class 0 = Noise/Chop, Class 1 = Buy, Class 2 = Sell) of XAUUSD on the M15 timeframe "
    "using a Path-Dependent Scale-Invariant Triple-Barrier labeling formulation (temporal horizon H = 48 bars / 12 hours, adaptive ATR Zone-SL, and asymmetric "
    "Risk-to-Reward ratio 1:2.0). The system extracts 97 stationary multidomain predictor features (NewDXY-97F) encompassing M15 internal candlestick microstructure, "
    "multi-timeframe trend filters (H1 and H4), upgraded causal US Dollar Index (DXY) intermarket transmission including H1/H4 DXY trends and rolling XAU-DXY correlation, "
    "causal macroeconomic volatility proxies (Garman-Klass Volatility), and strictly causal Smart Money Concepts (SMC) liquidity geometry. "
    "All features are strictly computed from closed bars without future lookahead leakage, enforced with a 96-bar purging buffer across a "
    "chronological dataset of 56,087 M15 bars (July 2024 to November 2026) and a held-out 5,000-bar out-of-sample (OOS) test window. To eliminate random walk "
    "noise, the Decision Support System (DSS) incorporates Selective Prediction with Reject Option (Chow's Theory 1970), combining directional confidence margin "
    "|P(Buy) - P(Sell)| >= 0.08 with a low-volatility chop gate (GK_Vol_Ratio >= 0.85) to output BUY, SELL, or STANDBY recommendations."
)

abstract_en_p3 = (
    "Empirical evaluation under pure zero-leakage conditions across 5,000 OOS bars confirms that the proposed Tuned LightGBM (REF-27) "
    "achieves a Directional ROC-AUC (Buy vs Sell) of 0.5628 (OvR-AUC 0.5387, Macro F1-Score 35.29%, Log-Loss 1.0946), outperforming Dummy (AUC 0.5000), "
    "Random Forest (0.5552), and XGBoost (0.5567). Under selective execution (margin >= 0.08, GK_Vol_Ratio >= 0.85, Scale-Invariant Zone-SL R:R 1:2.0), "
    "REF-27 achieves +$449.83 net OOS profit across 161 trades (Win Rate 39.13%, Profit Factor 1.40, Max Drawdown $139.10; and +$588.78, PF 1.58 on the "
    "full-sweep 56,082-bar benchmark). Multi-layer robustness checks pass 4/4 positive Walk-Forward Analysis folds (+1,684.5 USD), 10,000 Monte Carlo "
    "simulations with P(Profit > 0) = 99.19%, and positive PnL across all three market regimes. Normalized Feature Gain and Leave-One-Domain-Out ablation "
    "confirm that H4 trend, upgraded H4 DXY trend (global rank #2), macro volatility regimes, and SMC zone geometry jointly drive prediction resilience."
)

# Replace Abstrak paragraphs
for i, p in enumerate(doc.paragraphs[:220]):
    t = p.text.strip()
    if t.startswith("Pasar keuangan derivatif spot emas dunia (XAUUSD) memiliki dinamika"):
        p.text = abstrak_id_p1
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    elif t.startswith("Penelitian ini menerapkan arsitektur pembelajaran mesin berbasis algoritma Light"):
        p.text = abstrak_id_p2
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    elif t.startswith("Berdasarkan hasil evaluasi empiris kausal murni pada 5.000 bar"):
        p.text = abstrak_id_p3
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    elif t.startswith("The global gold spot financial market (XAUUSD) exhibits"):
        p.text = abstract_en_p1
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        if p.runs: p.runs[0].italic = True
    elif t.startswith("This study implements a machine learning architecture based on"):
        p.text = abstract_en_p2
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        if p.runs: p.runs[0].italic = True
    elif t.startswith("Empirical evaluation under pure zero-leakage conditions across"):
        p.text = abstract_en_p3
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        if p.runs: p.runs[0].italic = True

print("Front Matter Abstrak & Abstract successfully updated.")

