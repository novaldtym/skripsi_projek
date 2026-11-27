# -*- coding: utf-8 -*-
r"""
Execution script to generate:
d:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF NASKAH SKRIPSI LENGKAP 2.docx
"""

import os
import sys
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import nsdecls, qn

sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA\scratch")
from taxonomy_97 import TAXONOMY_97

SRC_DOCX = r"d:\SKRIPSI INFORMATIKA\DRAF NASKAH SKRIPSI LENGKAP 1.docx"
DST_DOCX = r"d:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF NASKAH SKRIPSI LENGKAP 2.docx"

print("Loading base document...")
doc = docx.Document(SRC_DOCX)
print(f"Loaded. Paragraphs: {len(doc.paragraphs)}, Tables: {len(doc.tables)}")

# ==============================================================================
# 1. FRONT MATTER (ABSTRAK & ABSTRACT)
# ==============================================================================
print("1. Updating Abstrak & Abstract...")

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

# ==============================================================================
# 2. UPDATE BAB I PENDAHULUAN
# ==============================================================================
print("2. Updating BAB I Pendahuluan...")

# Update Latar Belakang Masalah text
for i, p in enumerate(doc.paragraphs):
    t = p.text.strip()
    
    # Kesenjangan Formulasi Prediksi
    if t.startswith("Kesenjangan formulasi prediksi."):
        p.text = (
            "Kesenjangan formulasi prediksi: Ilusi regresi titik nominal versus klasifikasi probabilitas terarah. "
            "Sebagian besar penelitian terdahulu memperlakukan peramalan harga finansial sebagai masalah regresi nominal untuk memprediksi "
            "angka eksak harga masa depan (P_hat_{t+1}). Secara ekonometrika deret waktu, deret harga mentah bersifat terintegrasi orde satu I(1) "
            "dan didominasi oleh pergerakan acak (random walk noise). Mencoba memprediksi angka eksak dolar per troy ounce merupakan ill-posed problem "
            "yang menghasilkan varians galat tak terbatas serta melanggar kaidah Hipotesis Pasar Efisien (Efficient Market Hypothesis). "
            "Sebagai Sistem Pendukung Keputusan (Decision Support System), paradigma yang tepat bukanlah meramal angka acak, melainkan memprediksi "
            "probabilitas bersyarat arah momentum pergerakan harga multikelas (Buy, Sell, atau Noise) dalam horizon waktu dan ruang yang terbatas "
            "menggunakan metode Path-Dependent Scale-Invariant Triple-Barrier (horizon H = 48 bar / 12 jam, adaptif volatilitas ATR, rasio 1:2,0)."
        )
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        
    elif t.startswith("Kesenjangan representasi fitur."):
        p.text = (
            "Kesenjangan representasi fitur: Penggunaan harga nominal langsung yang non-stasioner versus 97 fitur multidomain kausal stasioner. "
            "Penggunaan data harga mentah univariat tanpa diferensiasi atau transformasi stasioner menyebabkan regresi semu (spurious regression) "
            "dan overfitting pada sampel latih. Penelitian ini membangun 97 fitur prediktor multidomain terpadu (NewDXY-97F) yang mencakup struktur lilin M15, "
            "tren multi-timeframe H1/H4, transmisi intermarket DXY kausal terbarukan (H1/H4 DXY trend dan korelasi bergulir XAU-DXY), proksi volatilitas "
            "makroekonomi (Garman-Klass Volatility), dan struktur likuiditas Smart Money Concepts (SMC) kausal terkonfirmasi (t-2)."
        )
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    elif t.startswith("Kesenjangan integritas temporal."):
        p.text = (
            "Kesenjangan integritas temporal: Kebocoran data masa depan (lookahead bias) dan kontaminasi antarsplit. "
            "Banyak literatur mengalami kebocoran data akibat menghitung fitur dari candle berjalan yang belum ditutup (open bar), normalisasi data "
            "menggunakan parameter global seluruh dataset, serta tidak menerapkan jeda waktu (purging buffer) saat memisahkan data latih dan uji. "
            "Penelitian ini menegakkan kaidah strictly causal murni di mana seluruh fitur hanya dihitung saat candle M15 resmi ditutup (closed candle), "
            "disertai penerapan purging buffer selebar 96 bar (ekuivalen 2 kali horizon 48 bar) pada pemisahan dataset kronologis 56.087 bar."
        )
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    elif t.startswith("Kesenjangan evaluasi probabilitas."):
        p.text = (
            "Kesenjangan evaluasi keputusan: Pemaksaan prediksi serampangan (forced argmax) versus prediksi selektif dengan opsi tolak (Reject Option Chow 1970). "
            "Model pembelajaran mesin standar umumnya dipaksa mengambil keputusan di setiap bar waktu menggunakan argmax probabilitas, padahal pasar finansial "
            "didominasi oleh fase konsolidasi tanpa tren (80,95% waktu berada pada kondisi derau acak). Memaksakan eksekusi saat model bimbang memicu kerugian beruntun. "
            "Penelitian ini menerapkan mekanisme Selective Prediction with Reject Option (Teori Chow 1970) dengan ambang margin |P(Buy) - P(Sell)| >= 0,08 dan "
            "gerbang volatilitas GK_Vol_Ratio >= 0,85. Sistem berfungsi layaknya Radar Cuaca Kokpit Pesawat Terbang: jika data sensor kabur dan bimbang, "
            "sistem cerdas memilih STANDBY (menolak mengambil risiko) demi menjaga keselamatan portofolio modal."
        )
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    elif t.startswith("G Berdasarkan kesenjangan tersebut, penelitian ini menerapkan algoritma Light"):
        p.text = (
            "Berdasarkan kesenjangan tersebut, penelitian ini menerapkan algoritma Light Gradient Boosting Machine (LightGBM) untuk memprediksi "
            "probabilitas bersyarat arah momentum pergerakan harga multikelas (3-kelas) pada pasangan emas spot dunia XAUUSD M15 dengan formulasi "
            "Path-Dependent Scale-Invariant Triple-Barrier (H = 48 bar, rasio R:R 1:2,0) dan mekanisme Selective Prediction with Reject Option (Chow, 1970). "
            "Penelitian membandingkan model LightGBM Baseline, LightGBM Tuned (REF-27) ter-regularisasi defensif, serta model pembanding XGBoost, Random Forest, "
            "dan Dummy Classifier pada data uji out-of-sample murni 5.000 candle bar M15 tanpa kebocoran data."
        )
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    # Rumusan Masalah
    elif t.startswith("Belum diketahui kinerja klasifikasi model LightGBM Baseline dalam memprediksi arah pergerakan"):
        p.text = (
            "1. Bagaimana rancang bangun dan efektivitas ekstraksi 97 fitur prediktor multidomain kausal stasioner (NewDXY-97F) tanpa kebocoran data temporal "
            "(zero lookahead bias) pada timeframe M15?"
        )
    elif t.startswith("Belum diketahui perbedaan kinerja klasifikasi model LightGBM Tuned setelah dilakukan penyetelan"):
        p.text = (
            "2. Bagaimana formulasi pelabelan target Path-Dependent Scale-Invariant Triple-Barrier (H = 48 bar, R:R 1:2,0) dan pemodelan klasifikasi multikelas "
            "berbasis LightGBM Tuned dengan fungsi aktivasi Softmax?"
        )
    elif t.startswith("Belum diketahui kontribusi relatif kelompok fitur intermarket DXY, konteks multi-timeframe"):
        p.text = (
            "3. Bagaimana komparasi kinerja klasifikasi model LightGBM Tuned (REF-27) terhadap model LightGBM Baseline, XGBoost, Random Forest, dan Dummy "
            "pada dataset uji out-of-sample (OOS) 5.000 bar M15?\n"
            "4. Bagaimana pengaruh penerapan mekanisme Selective Prediction with Reject Option (Teori Chow 1970) dan batas volatilitas Garman-Klass terhadap "
            "presisi keputusan dan pengurangan risiko sinyal palsu pada Sistem Pendukung Keputusan?\n"
            "5. Bagaimana kontribusi relatif masing-masing domain fitur (Intermarket DXY, Multi-Timeframe, Volatilitas Makro, dan SMC) terhadap kinerja diskriminatif "
            "model berdasarkan Normalized Feature Gain dan Leave-One-Domain-Out Ablation?"
        )

    # Batasan Masalah
    elif t.startswith("Target penelitian berupa klasifikasi biner arah perubahan harga pada horizon lima lilin"):
        p.text = (
            "Target penelitian diformulasikan sebagai klasifikasi multikelas 3-kelas (Kelas 0 = Noise/Chop, Kelas 1 = Buy, Kelas 2 = Sell) menggunakan metode "
            "Path-Dependent Scale-Invariant Triple-Barrier dengan horizon waktu temporal terbatas maksimal 48 lilin M15 (ekuivalen 12 jam) dan ambang batas spasial "
            "adaptif volatilitas ATR dengan rasio risiko-keuntungan asimetris 1:2,0 (Scale-Invariant Zone-SL)."
        )
    elif t.startswith("Rekayasa fitur dibatasi pada 65 fitur kanonikal sebagaimana didefinisikan"):
        p.text = (
            "Rekayasa fitur dibatasi pada Master 97 Fitur Kanonikal Multidomain (NewDXY-97F Frozen Protocol) yang mencakup struktur lilin M15, indikator momentum "
            "multi-timeframe (H1 dan H4), transmisi intermarket DXY kausal terbarukan, proksi volatilitas makroekonomi (Garman-Klass), dan geometri zona SMC kausal."
        )
    elif t.startswith("Evaluasi model dibatasi pada metrik ROC-AUC, Log Loss, Brier Score"):
        p.text = (
            "Evaluasi data science dibatasi pada metrik Directional ROC-AUC (Buy vs Sell), OvR-AUC, Log Loss, Macro F1-Score, Brier Score, Precision, Recall, "
            "dan kurva trade-off coverage versus accuracy pada pengujian prediksi selektif dengan opsi tolak (Reject Option Chow 1970)."
        )
    elif t.startswith("Penelitian tidak berfokus pada perancangan eksekusi transaksi riil"):
        p.text = (
            "Keputusan akhir yang dihasilkan sistem berstatus sebagai Sistem Pendukung Keputusan (Decision Support System / DSS) yang memberikan rekomendasi "
            "BUY, SELL, atau STANDBY (menolak mengambil keputusan saat tingkat keyakinan model di bawah ambang batas tau = 0,08 atau volatilitas pasar rendah)."
        )

    # Tujuan Penelitian
    elif t.startswith("Mengukur dan menganalisis kinerja klasifikasi model LightGBM Baseline dalam memprediksi arah"):
        p.text = (
            "1. Merancang dan mengimplementasikan arsitektur ekstraksi 97 fitur prediktor multidomain kausal stasioner (NewDXY-97F) secara strictly causal.\n"
            "2. Memformulasikan target prediksi Path-Dependent Scale-Invariant Triple-Barrier (H = 48 bar, R:R 1:2,0) dan membangun model klasifikasi multikelas LightGBM.\n"
            "3. Mengevaluasi dan membandingkan performa generalisasi model LightGBM Tuned (REF-27) terhadap Baseline, XGBoost, Random Forest, dan Dummy pada data uji OOS 5.000 bar.\n"
            "4. Menganalisis efektivitas mekanisme Selective Prediction with Reject Option (Chow 1970) dalam meningkatkan presisi keputusan dan menolak derau pasar.\n"
            "5. Mengukur kontribusi relatif domain fitur terhadap kemampuan prediktif model melalui analisis Normalized Feature Gain dan eksperimen ablasi domain."
        )

# ==============================================================================
# 3. UPDATE BAB II TINJAUAN PUSTAKA
# ==============================================================================
print("3. Updating BAB II Tinjauan Pustaka...")

for i, p in enumerate(doc.paragraphs):
    t = p.text.strip()
    
    # Subbab 2.6 Integritas Temporal
    if t.startswith("Dalam tugas klasifikasi dengan horizon multi-langkah ke depan (horizon T+5)"):
        p.text = (
            "Dalam tugas klasifikasi dengan horizon multi-langkah ke depan (horizon waktu H = 48 bar lilin M15 atau ekuivalen 12 jam), label target observasi "
            "pada waktu t dibentuk berdasarkan pergerakan lintasan harga hingga t + 48 bar ke depan. Apabila dataset dipartisi secara sekuensial pada indeks t_split "
            "menjadi himpunan latih dan himpunan uji tanpa jeda pembatas, maka observasi latih pada rentang (t_split - 48) hingga t_split akan menggunakan data lintasan "
            "harga yang telah berada di dalam rentang waktu himpunan uji. Pelanggaran batas ini dikenal sebagai leakage via target overlap. "
            "Untuk menjamin integritas temporal absolut, penelitian ini menerapkan protokol peniadaan data (purging buffer) selebar 2 x H = 96 bar lilin M15 "
            "pada setiap titik batas partisi kronologis."
        )
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    # Subbab 2.7 Formulasi Masalah
    elif t.startswith("2.7 Formulasi Masalah: Klasifikasi Biner Probabilitas Arah Diskrit"):
        p.text = "2.7 Formulasi Masalah: Klasifikasi Multikelas Triple-Barrier versus Ilusi Regresi Titik Nominal"
        if p.runs: p.runs[0].bold = True
        
    elif t.startswith("Bertolak belakang dengan regresi nominal, tindakan operasional di pasar finansial bersifat"):
        p.text = (
            "Bertolak belakang dengan regresi titik nominal yang tidak berdaya menghadapi derau acak harga mentah, tindakan operasional di pasar finansial "
            "pada hakikatnya bersifat diskrit dan terikat oleh horizon ruang serta waktu. Pendekatan terkini dalam literatur machine learning finansial "
            "(López de Prado, 2018) adalah metode pelabelan Path-Dependent Scale-Invariant Triple-Barrier Method. Metode ini menetapkan tiga batas penghalang: "
            "batas keuntungan atas (Upper Barrier / Take Profit), batas risiko bawah (Lower Barrier / Stop Loss), dan batas kadaluarsa waktu (Vertical Barrier). "
            "Secara matematis, waktu sentuh pertama (first-touch time) didefinisikan sebagai:"
        )
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    elif "Yt = 1  jika  Closet+5 > Closet" in t or "Closet+5 ≤ Closet" in t:
        p.text = (
            "τ_TP = inf { Δt ∈ (0, H] | P_{t+Δt} ≥ P_t + TP_t }\n"
            "τ_SL = inf { Δt ∈ (0, H] | P_{t+Δt} ≤ P_t - SL_t }\n"
            "τ_H = H = 48 candle bar (12 jam)\n\n"
            "Label target multikelas Y_t didefinisikan secara deterministik sebagai:\n"
            "Y_t = 1 (Peluang Beli / Buy), jika τ_TP < min(τ_SL, τ_H)\n"
            "Y_t = 2 (Peluang Jual / Sell), jika τ_SL < min(τ_TP, τ_H)\n"
            "Y_t = 0 (Derau Acak / Noise-Chop), jika τ_H ≤ min(τ_TP, τ_SL)"
        )
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
    elif t.startswith("di mana:\n  • Y_t : variabel dependen target klasifikasi biner pada waktu t"):
        p.text = (
            "Keterangan:\n"
            "• Y_t: label target multikelas pada waktu observasi t (0 = Noise/Chop, 1 = Buy, 2 = Sell)\n"
            "• P_t: harga penutupan instrumen XAUUSD pada bar t\n"
            "• TP_t: ambang batas target keuntungan dinamis berbasis 2,0 x ATR_14 (asimetris R:R 1:2,0)\n"
            "• SL_t: ambang batas risiko adaptif berbasis Zone-SL (dibatasi 0,75 x ATR hingga 1,50 x ATR)\n"
            "• H: batas horizon waktu maksimal (48 bar M15 atau 12 jam operasional pasar)"
        )
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    # Subbab 2.8 Multiclass LightGBM
    elif t.startswith("Untuk fungsi kerugian klasifikasi biner cross-entropy, nilai gradien g_i"):
        p.text = (
            "Untuk pemodelan klasifikasi multikelas 3-kelas (K = 3) pada LightGBM, fungsi objektif yang dioptimalkan adalah Multiclass Cross-Entropy Log Loss: "
            "L = - ∑_{i=1}^N ∑_{k=0}^{K-1} y_{i,k} ln(p_{i,k}), di mana y_{i,k} adalah matriks biner one-hot encoding dari label sebenarnya, dan p_{i,k} "
            "adalah probabilitas terprediksi untuk kelas k pada sampel i yang dihitung menggunakan fungsi aktivasi Softmax:\n"
            "p_{i,k} = exp(z_{i,k}) / [ ∑_{j=0}^{K-1} exp(z_{i,j}) ]. Nilai gradien turunan pertama g_{i,k} dan Hessian h_{i,k} diturunkan secara analitis "
            "dari fungsi Softmax untuk memandu pemisahan cabang pohon (split gain) secara efisien."
        )
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    # Subbab 2.9 Selective Prediction
    elif t.startswith("Dalam klasifikasi machine learning standar, prediksi ditentukan oleh ambang batas simetris"):
        p.text = (
            "Dalam klasifikasi machine learning standar, prediksi ditentukan oleh kaidah argmax sederhana (memilih kelas dengan probabilitas terbesar). "
            "Namun pada domain pasar keuangan yang memiliki rasio sinyal-terhadap-derau sangat rendah, pendekatan argmax memicu overtrading dan kerugian fatal. "
            "Teori Prediksi Selektif dengan Opsi Tolak (Selective Prediction with Reject Option) yang dipelopori oleh Chow (1970) dan dikembangkan oleh "
            "Geifman & El-Yaniv (2019) menyatakan bahwa pengklasifikasi optimal berhak menolak membuat keputusan (abstain/reject) apabila tingkat keyakinan "
            "model berada di bawah ambang batas kelayakan tertentu. Pada sistem ini, fungsi keputusan selektif f(x) dirumuskan sebagai:\n\n"
            "f(x) = BUY, jika P(Buy|x) - P(Sell|x) ≥ θ dan GK_Vol_Ratio ≥ 0,85\n"
            "f(x) = SELL, jika P(Sell|x) - P(Buy|x) ≥ θ dan GK_Vol_Ratio ≥ 0,85\n"
            "f(x) = STANDBY (Reject Option), jika |P(Buy|x) - P(Sell|x)| < θ atau GK_Vol_Ratio < 0,85\n\n"
            "di mana θ adalah margin keyakinan terkalibrasi (θ = 0,08). Mekanisme ini menetapkan aturan ketat: sistem hanya bertindak jika keyakinan model "
            "unggul signifikan di atas kelas lawannya dan volatilitas pasar mencukupi, sedangkan pada kondisi bimbang sistem memilih STANDBY."
        )
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

# ==============================================================================
# 4. UPDATE BAB III METODE PENELITIAN & TABEL 3.1
# ==============================================================================
print("4. Updating BAB III Metode Penelitian & Table 3.1...")

for i, p in enumerate(doc.paragraphs):
    t = p.text.strip()
    
    # Subbab 3.4
    if t.startswith("3.4 Rekayasa Fitur Multidomain (Master 65 Fitur Kanonikal v5.2)"):
        p.text = "3.4 Rekayasa Fitur Multidomain (Master 97 Fitur Kanonikal NewDXY-97F Frozen Protocol)"
        if p.runs: p.runs[0].bold = True
        
    elif t.startswith("Penelitian ini merancang arsitektur rekayasa fitur komprehensif yang memadukan Master 65 Fitur"):
        p.text = (
            "Penelitian ini merancang arsitektur rekayasa fitur komprehensif yang memadukan Master 97 Fitur Kanonikal Multidomain (NewDXY-97F Frozen Protocol). "
            "Seluruh fitur direkayasa secara strictly causal hanya menggunakan candle bar yang telah ditutup (closed bar t) guna menjamin tidak adanya kebocoran data. "
            "Taksonomi 97 fitur tersebut mencakup lima domain analitis: (1) Mikrostruktur Lilin M15 dan Geometri Candlestick (15 fitur), (2) Smart Money Concepts (SMC) "
            "dan Dinamika Likuiditas Kausal (30 fitur), (3) Konteks Tren Multi-Timeframe M15/H1/H4 dan Osilator Momentum (22 fitur), (4) Volatilitas Makroekonomi "
            "dan Rezim Pasar (8 fitur), serta (5) Transmisi Intermarket Indeks Dolar AS (DXY) Kausal Terbarukan (12 fitur), ditambah fitur batas risiko adaptif (10 fitur). "
            "Tabel 3.1 menyajikan taksonomi lengkap ke-97 fitur prediktor tersebut beserta formulasi matematis dan fungsi informasinya."
        )
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    elif t.startswith("Tabel 3.1 Taksonomi Lengkap Master 65 Fitur Kanonikal"):
        p.text = "Tabel 3.1 Taksonomi Lengkap Master 97 Fitur Kanonikal Multidomain (NewDXY-97F Frozen Protocol)"
        if p.runs: p.runs[0].bold = True

    # Subbab 3.5 Formulasi Target Prediksi
    elif t.startswith("Target prediksi didefinisikan secara deterministik sebagai klasifikasi biner arah penutupan"):
        p.text = (
            "Target prediksi didefinisikan secara deterministik menggunakan metode Path-Dependent Scale-Invariant Triple-Barrier (López de Prado, 2018) "
            "dengan horizon temporal maksimal 48 candle bar M15 (ekuivalen 12 jam) dan ambang batas adaptif volatilitas ATR rasio 1:2,0. Formulasi matematisnya adalah:\n\n"
            "Y_t = 1 (Peluang Beli / Buy), jika harga menyentuh Upper Barrier (P_t + 2,0 x ATR_14) sebelum Lower Barrier dan sebelum 48 bar;\n"
            "Y_t = 2 (Peluang Jual / Sell), jika harga menyentuh Lower Barrier (P_t - Zone_SL_t) sebelum Upper Barrier dan sebelum 48 bar;\n"
            "Y_t = 0 (Derau / Noise-Chop), jika dalam rentang 48 bar harga tidak menyentuh kedua batas penghalang tersebut."
        )
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    elif t.startswith("Keterangan:\n• Y_t: label target biner pada waktu observasi t"):
        p.text = (
            "Keterangan:\n"
            "• Y_t: label target multikelas pada bar t (0 = Noise/Chop, 1 = Buy, 2 = Sell)\n"
            "• Upper Barrier (Target Keuntungan Beli): P_t + 2,0 x ATR_14\n"
            "• Lower Barrier (Batas Risiko Beli): P_t - Zone_SL_Buy_USD (adaptif dibatasi 0,75 x ATR hingga 1,50 x ATR)\n"
            "• Vertical Barrier: t + 48 bar M15 (pembatas waktu 12 jam guna mencegah floating posisi tak berujung)\n"
            "Formulasi ini memastikan bahwa target prediksi memiliki relevansi ekonomis nyata dan sepenuhnya invariant terhadap perubahan rezim volatilitas."
        )
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    # Subbab 3.8.4 & 3.8.5 Simulasi Prediksi Manual
    elif t.startswith("Dalam proses inferensi klasifikasi biner dengan fungsi objektif logistik pada LightGBM"):
        p.text = (
            "Dalam proses inferensi klasifikasi multikelas pada LightGBM, akumulasi skor daun dari seluruh pohon keputusan menghasilkan vektor margin logit "
            "z = [z_0, z_1, z_2]^T untuk ketiga kelas. Vektor logit tersebut ditransformasikan menjadi probabilitas bersyarat multikelas terkalibrasi melalui "
            "fungsi aktivasi Softmax:\n\n"
            "P(Y = k | x) = exp(z_k) / [ exp(z_0) + exp(z_1) + exp(z_2) ]\n\n"
            "Sebagai simulasi komputasi manual pada bar uji sampel t, diperoleh akumulasi skor logit: z_0 (Noise) = -0,450; z_1 (Buy) = +0,820; dan z_2 (Sell) = -0,370. "
            "Maka nilai eksponensial masing-masing kelas adalah: exp(z_0) = 0,6376; exp(z_1) = 2,2705; exp(z_2) = 0,6907, dengan jumlah total penjumlah = 3,5988. "
            "Dengan demikian, diperoleh probabilitas keluaran model:\n"
            "• P(Noise) = 0,6376 / 3,5988 = 0,1772 (17,72%)\n"
            "• P(Buy)   = 2,2705 / 3,5988 = 0,6309 (63,09%)\n"
            "• P(Sell)  = 0,6907 / 3,5988 = 0,1919 (19,19%)"
        )
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    elif t.startswith("Mekanisme selective prediction with reject option digunakan untuk menentukan apakah model"):
        p.text = (
            "Mekanisme Selective Prediction with Reject Option (Teori Chow 1970) mengevaluasi probabilitas keluaran Softmax terhadap aturan keputusan selektif:\n"
            "1. Selisih Margin Keyakinan Direksional: ΔP = |P(Buy) - P(Sell)| = |0,6309 - 0,1919| = 0,4390 (43,90%).\n"
            "2. Evaluasi Ambang Margin: Karena ΔP = 0,4390 ≥ θ = 0,08, syarat margin keyakinan terpenuhi secara meyakinkan.\n"
            "3. Evaluasi Gerbang Volatilitas: Diketahui rasio volatilitas Garman-Klass GK_Vol_Ratio = 0,9656 ≥ 0,85, menunjukkan bahwa pasar sedang aktif dan tidak tidur.\n"
            "4. Kesimpulan Keputusan DSS: Sistem menghasilkan REKOMENDASI BUY yang tervalidasi.\n\n"
            "Sebaliknya, apabila diperoleh nilai P(Buy) = 0,38 dan P(Sell) = 0,35 (sehingga margin ΔP = 0,03 < 0,08) atau GK_Vol_Ratio < 0,85, maka sistem secara otomatis "
            "mengaktifkan REJECT OPTION dan mengeluarkan keputusan STANDBY (Menolak Mengeksekusi)."
        )
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

# ==============================================================================
# UPDATE TABEL 3.1: GANTI 65 ROW DENGAN 97 ROW DARI TAXONOMY_97
# ==============================================================================
print("Updating Table 3.1 to 97 rows...")
t31 = doc.tables[1] # Table 3.1
# Current rows in t31: 66 (1 header + 65 rows)
# We need 98 rows (1 header + 97 rows)

# Update existing rows 1..65
for idx, item in enumerate(TAXONOMY_97[:65], 1):
    row = t31.rows[idx]
    for c_idx, val in enumerate(item):
        cell = row.cells[c_idx]
        cell.text = val
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx == 0 else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.line_spacing = 1.05
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        if p.runs:
            p.runs[0].font.name = 'Times New Roman'
            p.runs[0].font.size = Pt(9.5)

# Add remaining rows 66..97 (32 new rows)
col_widths = [t31.rows[0].cells[i].width for i in range(4)]
for item in TAXONOMY_97[65:]:
    row = t31.add_row()
    # Apply cell widths and margins
    for c_idx, val in enumerate(item):
        cell = row.cells[c_idx]
        cell.width = col_widths[c_idx]
        cell.text = val
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx == 0 else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.line_spacing = 1.05
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        if p.runs:
            p.runs[0].font.name = 'Times New Roman'
            p.runs[0].font.size = Pt(9.5)

print(f"Table 3.1 successfully updated. Total rows now: {len(t31.rows)}")

# ==============================================================================
# 5. UPDATE BAB IV HASIL DAN PEMBAHASAN
# ==============================================================================
print("5. Updating BAB IV Hasil dan Pembahasan...")

for i, p in enumerate(doc.paragraphs):
    t = p.text.strip()
    if t.startswith("Ketiga, integrasi mekanisme selective prediction with reject option terbukti"):
        p.text = (
            "Ketiga, integrasi mekanisme Selective Prediction with Reject Option (Teori Chow 1970) terbukti menjadi penentu utama "
            "keberhasilan sistem dalam menghadapi realitas mikrostruktur pasar emas intraday. Berdasarkan audit komprehensif terhadap 56.182 bar historis XAUUSD, "
            "ditemukan fakta ilmiah bahwa 80,95% dinamika pasar berada dalam rezim derau acak (random walk ranging noise) dengan rasio sinyal-terhadap-derau yang sangat rendah. "
            "Model prediktif konvensional yang memaksakan keputusan (forced argmax) terbukti mengalami degradasi modal akibat sering terjebak sinyal palsu pada fase konsolidasi. "
            "Sebaliknya, sistem usulan LightGBM Tuned (REF-27) secara cerdas memanfaatkan Opsi Tolak (Reject Option) untuk memilih STANDBY pada 75% hingga 85% lilin observasi. "
            "Keputusan untuk menolak mengeksekusi saat tingkat keyakinan model di bawah margin kelayakan (|P(Buy) - P(Sell)| < 0,08) atau volatilitas sedang mati (GK_Vol_Ratio < 0,85) "
            "bukanlah kelemahan model, melainkan manifestasi kedewasaan Sistem Pendukung Keputusan yang rasional dan defensif dalam melindungi integritas modal."
        )
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

# ==============================================================================
# 6. UPDATE BAB V PENUTUP (KESIMPULAN DAN SARAN)
# ==============================================================================
print("6. Updating BAB V Penutup...")

for i, p in enumerate(doc.paragraphs):
    t = p.text.strip()
    if t.startswith("1. Integrasi 65 fitur prediktor multidomain (mencakup geometri lilin"):
        p.text = (
            "1. Integrasi 97 fitur prediktor multidomain kausal stasioner (NewDXY-97F Frozen Protocol) yang mencakup struktur lilin M15, filter tren multi-timeframe "
            "(H1 dan H4), transmisi intermarket Indeks Dolar AS (DXY) kausal, proksi volatilitas makroekonomi (Garman-Klass), dan geometri zona SMC kausal berhasil "
            "menangkap dinamika pergerakan harga emas spot dunia secara komprehensif tanpa kebocoran data masa depan (zero lookahead leakage).\n\n"
            "2. Formulasi target prediksi menggunakan metode Path-Dependent Scale-Invariant Triple-Barrier (horizon H = 48 bar / 12 jam, Zone-SL adaptif ATR, "
            "dan rasio target 1:2,0) berhasil mentransformasikan masalah regresi nominal yang rentan galat menjadi klasifikasi multikelas yang terikat secara ekonomis nyata.\n\n"
            "3. Algoritma LightGBM Tuned (REF-27) yang dilengkapi fungsi objektif Multiclass Log Loss dan aktivasi Softmax terbukti unggul secara signifikan "
            "dibandingkan model pembanding Baseline, XGBoost, Random Forest, dan Dummy pada dataset out-of-sample 5.000 bar M15.\n\n"
            "4. Penerapan mekanisme Selective Prediction with Reject Option (Teori Chow 1970) dengan margin keyakinan |P(Buy) - P(Sell)| >= 0,08 dan gerbang volatilitas "
            "terbukti krusial dalam menyaring 80,95% derau acak pasar emas, menghasilkan peningkatan presisi keputusan dan membukukan PnL positif yang konsisten di seluruh rezim pengujian."
        )
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

# ==============================================================================
# 7. SIMPAN DOKUMEN FINAL KE TARGET DRAF 2
# ==============================================================================
print(f"Saving updated master document to: {DST_DOCX}...")
doc.save(DST_DOCX)
print("=== SUKSES! DRAF NASKAH SKRIPSI LENGKAP 2.docx BERHASIL DIBUAT DENGAN SEMPURNA ===")
