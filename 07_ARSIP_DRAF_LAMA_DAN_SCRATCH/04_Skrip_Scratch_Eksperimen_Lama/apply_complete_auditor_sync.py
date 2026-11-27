# -*- coding: utf-8 -*-
"""
Master Synchronization Script for DRAF NASKAH SKRIPSI LENGKAP 2.docx
Implements ALL recommendations from Peneliti A (Independent Auditor).
"""

import docx
import os
import json
import shutil

doc_path = r'd:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF NASKAH SKRIPSI LENGKAP 2.docx'
backup_path = r'd:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF NASKAH SKRIPSI LENGKAP 2_BACKUP_AUDIT.docx'

shutil.copyfile(doc_path, backup_path)
print(f"Backup saved to: {backup_path}")

doc = docx.Document(doc_path)

# Load canonical JSON
json_path = r'd:\SKRIPSI INFORMATIKA\02_AUDIT_EKSPERIMEN_REF27\05_KELUARAN_LOG_DAN_TABEL_BAB_IV.json'
with open(json_path, 'r', encoding='utf-8') as jf:
    canon = json.load(jf)

# ==============================================================================
# 1. FRONT MATTER (ABSTRAK & ABSTRACT)
# ==============================================================================
abstrak_id_p2 = (
    "Penelitian ini menerapkan arsitektur pembelajaran mesin berbasis algoritma Light Gradient Boosting Machine (LightGBM) "
    "untuk memprediksi probabilitas bersyarat arah momentum pergerakan harga multikelas (3-kelas: Kelas 0 = Noise/Chop, Kelas 1 = Buy, dan Kelas 2 = Sell) "
    "pada pasangan XAUUSD timeframe M15 dengan formulasi pelabelan Path-Dependent Scale-Invariant Triple-Barrier (horizon waktu H = 48 bar / 12 jam, "
    "Zone-SL adaptif ATR, dan rasio target asimetris Risk-to-Reward 1:2,0). Sistem mengekstraksi 97 fitur prediktor multidomain stasioner (NewDXY-97F) "
    "yang mencakup geometri lilin mikrostruktur M15, filter tren multi-timeframe (H1 dan H4), transmisi intermarket Indeks Dolar AS (DXY) kausal "
    "(mencakup tren DXY H1/H4 serta korelasi bergulir XAU-DXY), proksi kalender dan rezim makroekonomi (Garman-Klass Volatility), serta struktur "
    "Smart Money Concepts (SMC) kausal. Seluruh fitur direkayasa secara strictly causal (closed candle t-1) tanpa kebocoran data masa depan, disertai "
    "purging buffer 96 bar pada pemisahan kronologis dataset 56.205 bar M15 (periode 2024 hingga 2026) yang terdiri atas 51.061 bar latih, 96 bar purging, "
    "5.000 bar uji out-of-sample (OOS), dan 48 bar forward buffer. Pada lapisan inferensi Sistem Pendukung Keputusan (DSS), diterapkan mekanisme "
    "Selective Prediction with Reject Option yang memadukan ambang batas margin keyakinan |P(Buy) - P(Sell)| >= 0,08 dengan penyaring volatilitas rendah "
    "GK_Vol_Ratio >= 0,85 guna menghasilkan rekomendasi BUY, SELL, atau STANDBY (menolak mengambil keputusan saat informasi tidak memadai)."
)

abstrak_id_p3 = (
    "Berdasarkan hasil evaluasi empiris kausal murni pada 5.000 bar uji OOS, konfigurasi usulan LightGBM Tuned (REF-27) mencatatkan "
    "Directional ROC-AUC (Buy vs Sell) tertinggi sebesar 0,5731 dan Akurasi tertinggi sebesar 37,20% (OvR-AUC 0,5454, Macro F1 36,08%, Log Loss 1,0934, "
    "dan Brier Score 0,6632), mengungguli Dummy Classifier (AUC 0,5000), Random Forest (0,5545), XGBoost (0,5665), dan LightGBM Baseline (0,5546). "
    "Meskipun demikian, kualitas estimasi probabilitas posterior menunjukkan bahwa Random Forest memiliki Log Loss (1,0919) dan Brier Score (0,6621) "
    "sedikit lebih baik, sementara LightGBM Baseline mencatatkan Macro F1 sedikit lebih tinggi (36,44%). Pada simulasi eksekusi selektif Konvensi B "
    "(154 transaksi, cakupan sinyal 13,78%, rasio konversi eksekusi 22,35%), model usulan membukukan Net PnL sebesar +$568,96 USD (@0,01 lot) "
    "dengan Win Rate 45,45% (70 menang, 84 kalah), Profit Factor 1,59, dan Maximum Drawdown terkendali $85,42. Analisis Normalized Relative Feature Gain "
    "dan pengujian ablasi Leave-One-Domain-Out (LODO) mengonfirmasi sensitivitas kinerja terhadap penghilangan domain, di mana domain multi-timeframe "
    "dan makroekonomi memberikan kontribusi struktural paling substansial terhadap ketahanan profitabilitas sistem."
)

abstract_en_p2 = (
    "This study implements a machine learning architecture based on the Light Gradient Boosting Machine (LightGBM) algorithm to "
    "predict the 3-class conditional directional movement probabilities (Class 0 = Noise/Chop, Class 1 = Buy, Class 2 = Sell) of XAUUSD on the M15 timeframe "
    "using a Path-Dependent Scale-Invariant Triple-Barrier labeling formulation (temporal horizon H = 48 bars / 12 hours, adaptive ATR Zone-SL, and asymmetric "
    "Risk-to-Reward ratio 1:2.0). The system extracts 97 stationary multidomain predictor features (NewDXY-97F) encompassing M15 internal candlestick microstructure, "
    "multi-timeframe trend filters (H1 and H4), upgraded causal US Dollar Index (DXY) intermarket transmission including H1/H4 DXY trends and rolling XAU-DXY correlation, "
    "causal macroeconomic volatility proxies (Garman-Klass Volatility), and strictly causal Smart Money Concepts (SMC) geometry. "
    "All features are strictly computed from closed bars (t-1) without future lookahead leakage, enforced with a 96-bar purging buffer across a "
    "chronological dataset of 56,205 M15 bars (2024 to 2026), partitioned into 51,061 training bars, 96 purging bars, a 5,000-bar out-of-sample (OOS) "
    "test window, and a 48-bar forward buffer. To mitigate random walk noise, the Decision Support System (DSS) incorporates Selective Prediction with "
    "Reject Option, combining directional confidence margin |P(Buy) - P(Sell)| >= 0.08 with a low-volatility chop gate (GK_Vol_Ratio >= 0.85) to output "
    "BUY, SELL, or STANDBY recommendations."
)

abstract_en_p3 = (
    "Empirical evaluation under strictly causal zero-leakage conditions across 5,000 OOS bars confirms that the proposed Tuned LightGBM configuration (REF-27) "
    "achieves the highest Directional ROC-AUC (Buy vs Sell) of 0.5731 and highest Accuracy of 37.20% (OvR-AUC 0.5454, Macro F1-Score 36.08%, Log Loss 1.0934, "
    "and Brier Score 0.6632), outperforming Dummy Classifier (AUC 0.5000), Random Forest (0.5545), XGBoost (0.5665), and LightGBM Baseline (0.5546). "
    "Nevertheless, probability estimation quality indicates that Random Forest yields slightly superior Log Loss (1.0919) and Brier Score (0.6621), "
    "while LightGBM Baseline yields a marginally higher Macro F1 (36.44%). Under selective Convention B execution (154 trades, signal coverage 13.78%, "
    "signal-to-trade conversion rate 22.35%), the system achieves +$568.96 USD net OOS profit (@0.01 lot) with a 45.45% Win Rate (70 wins, 84 losses), "
    "a Profit Factor of 1.59, and a controlled Maximum Drawdown of $85.42. Normalized Relative Feature Gain and Leave-One-Domain-Out (LODO) ablation "
    "confirm performance sensitivity across domains, establishing that multi-timeframe and macroeconomic context provide fundamental structural contributions."
)

# ==============================================================================
# 2. BAB I PENDAHULUAN
# ==============================================================================
p227_fixed = ""  # Remove stray dot

p235_fixed = (
    "Kesenjangan evaluasi keputusan: Pemaksaan prediksi serampangan (forced argmax) versus prediksi selektif dengan opsi tolak (Reject Option). "
    "Model pembelajaran mesin standar umumnya dipaksa mengambil keputusan di setiap bar waktu menggunakan argmax probabilitas, padahal pasar finansial "
    "kerap berada pada fase konsolidasi tanpa tren yang jelas (pada pelabelan Triple Barrier, kelas Noise mencakup sekitar sepertiga distribusi label). "
    "Memaksakan eksekusi saat probabilitas posterior antar-kelas berimbang memicu frekuensi transaksi berlebih (overtrading) dan akumulasi biaya transaksi. "
    "Penelitian ini menerapkan mekanisme Selective Prediction with Reject Option dengan ambang margin |P(Buy) - P(Sell)| >= 0,08 dan "
    "gerbang volatilitas GK_Vol_Ratio >= 0,85. Sistem hanya menerbitkan keputusan aktif BUY atau SELL saat tingkat keyakinan model terkalibrasi tinggi, "
    "dan secara rasional memilih STANDBY (menolak mengambil risiko) saat ketidakpastian pasar mendominasi."
)

# 1.2 Rumusan Masalah (3 pernyataan masalah persis rekomendasi Peneliti A)
p239_fixed = (
    "Berdasarkan latar belakang masalah yang telah diuraikan, rumusan masalah dalam penelitian ini dinyatakan dalam bentuk pernyataan masalah sebagai berikut:"
)

p240_fixed = (
    "1. Pergerakan harga XAUUSD pada skala intraday memiliki karakteristik volatilitas, non-linearitas, dan derau yang memerlukan perancangan "
    "sistem klasifikasi probabilistik tiga kelas, yaitu Noise, Buy, dan Sell, menggunakan formulasi Path-Dependent Scale-Invariant Triple Barrier "
    "dengan horizon 48 candle M15 serta integrasi 97 fitur prediktor multidomain yang dibangun secara kausal."
)

p241_fixed = (
    "2. Belum diketahui sejauh mana konfigurasi LightGBM Tuned REF-27 dengan regularisasi yang ditetapkan mampu menghasilkan kinerja generalisasi "
    "dan kualitas estimasi probabilitas yang kompetitif dibandingkan LightGBM Baseline, Random Forest, XGBoost, dan Dummy Classifier pada data uji "
    "out-of-sample, berdasarkan metrik evaluasi klasifikasi multikelas dan diskriminasi arah."
)

p242_fixed = (
    "3. Kontribusi relatif kelompok fitur intermarket DXY, konteks multi-timeframe XAUUSD, proksi kalender dan rezim makroekonomi, serta struktur SMC "
    "dan geometri harga terhadap kinerja model belum terukur secara empiris, sehingga diperlukan analisis Normalized Relative Feature Gain dan pengujian "
    "Leave-One-Domain-Out Ablation."
)

p243_fixed = ""  # delete extra old question
p244_fixed = ""  # delete extra old question

# 1.3 Batasan Masalah
p248_fixed = (
    "Target penelitian diformulasikan sebagai klasifikasi multikelas 3-kelas (Kelas 0 = Noise/Chop, Kelas 1 = Buy, Kelas 2 = Sell) menggunakan metode "
    "Path-Dependent Scale-Invariant Triple-Barrier dengan horizon waktu temporal terbatas maksimal 48 lilin M15 (ekuivalen 12 jam) dan ambang batas spasial "
    "adaptif volatilitas ATR dengan rasio risiko-keuntungan asimetris 1:2,0 (Scale-Invariant Zone-SL)."
)

p249_fixed = (
    "Algoritma utama yang diteliti adalah LightGBM dalam dua konfigurasi: LightGBM Baseline (parameter default bawaan) dan LightGBM Tuned REF-27 "
    "(konfigurasi dengan regularisasi defensif yang ditetapkan). Algoritma pembanding benchmark mencakup Extreme Gradient Boosting (XGBoost), "
    "Random Forest (RF), dan Dummy Classifier."
)

p250_fixed = (
    "Rekayasa fitur dibatasi pada Master 97 Fitur Kanonikal Multidomain (NewDXY-97F Frozen Protocol) yang terbagi ke dalam empat kelompok domain: "
    "(a) Intermarket DXY (12 fitur); (b) Konteks Multi-Timeframe XAUUSD H1 dan H4 (13 fitur); (c) Kalender dan Rezim Makroekonomi (11 fitur); serta "
    "(d) SMC, Geometri Candlestick, dan Volatilitas Mikrostruktur (61 fitur)."
)

p253_fixed = (
    "Dataset penelitian menggunakan snapshot deret waktu 56.205 candle M15 (periode Juli 2024 hingga November 2026). Pembagian dataset dilakukan "
    "secara kronologis murni tanpa pengacakan masa depan, terdiri atas 51.061 bar latih, 96 bar boundary purging buffer, 5.000 bar uji out-of-sample (OOS), "
    "dan 48 bar forward buffer untuk penyelesaian posisi horizon transaksi."
)

# 1.4 Tujuan Penelitian (3 tujuan persis rekomendasi Peneliti A)
p259_fixed = (
    "Tujuan penelitian ini disusun secara berkorespondensi satu-ke-satu dengan rumusan masalah sebagai berikut:"
)

p260_fixed = (
    "1. Merancang dan mengimplementasikan sistem klasifikasi probabilistik tiga kelas untuk pergerakan harga XAUUSD dengan formulasi "
    "Path-Dependent Scale-Invariant Triple Barrier pada horizon 48 candle M15 serta mengintegrasikan 97 fitur prediktor multidomain yang dibangun secara kausal."
)

p261_fixed = (
    "2. Melatih dan mengevaluasi konfigurasi LightGBM Tuned REF-27 serta membandingkan kinerja generalisasi dan kualitas estimasi probabilitasnya "
    "dengan LightGBM Baseline, Random Forest, XGBoost, dan Dummy Classifier pada data uji out-of-sample."
)

p262_fixed = (
    "3. Menganalisis kontribusi relatif kelompok fitur intermarket DXY, konteks multi-timeframe XAUUSD, proksi kalender dan rezim makroekonomi, "
    "serta struktur SMC dan geometri harga melalui Normalized Relative Feature Gain dan pengujian Leave-One-Domain-Out Ablation."
)

# ==============================================================================
# 3. BAB II TINJAUAN PUSTAKA DAN LANDASAN TEORI
# ==============================================================================
p282_fixed = "BAB II\nTINJAUAN PUSTAKA DAN LANDASAN TEORI"

# Update Table 0 (Penelitian Terdahulu)
t0 = doc.tables[0]
# Row 1: Sayegh & Accary (2026)
t0.rows[1].cells[1].text = "Sayegh & Accary (2026)"
t0.rows[1].cells[2].text = "XAUUSD & DXY Harian"
t0.rows[1].cells[3].text = "Ekonometrika Deret Waktu (Economies MDPI)"
t0.rows[1].cells[4].text = "Log-return DXY & XAUUSD"
t0.rows[1].cells[5].text = "Transmisi DXY dominan terhadap imbal hasil emas spot global"
t0.rows[1].cells[6].text = "Bersifat retrospektif makro, belum membangun model machine learning prediktif intraday"

# Row 2: Li (2024)
t0.rows[2].cells[1].text = "Li (2024)"
t0.rows[2].cells[2].text = "Harga Emas Global Harian"
t0.rows[2].cells[3].text = "CNN-LSTM Hybrid (IEEE Access)"
t0.rows[2].cells[4].text = "Data sekuensial deret waktu historis"
t0.rows[2].cells[5].text = "Kombinasi CNN-LSTM mereduksi galat prediksi dibanding LSTM tunggal"
t0.rows[2].cells[6].text = "Regresi nominal univariat, komputasi berat, tidak memodelkan intermarket DXY dan SMC"

# Row 3: Nasrul et al. (2026)
t0.rows[3].cells[1].text = "Nasrul et al. (2026)"
t0.rows[3].cells[2].text = "Harga Emas Fisik Antam Harian"
t0.rows[3].cells[3].text = "Random Forest & SVM Regression"
t0.rows[3].cells[4].text = "Harga historis harian Antam 2020-2025"
t0.rows[3].cells[5].text = "Random Forest mencapai akurasi regresi nominal tertinggi"
t0.rows[3].cells[6].text = "Hanya menggunakan data harian pasar lokal, rentan spurious correlation pada harga absolut"

# Row 4: Gono et al. (2023)
t0.rows[4].cells[1].text = "Gono et al. (2023)"
t0.rows[4].cells[2].text = "Komoditas Perak (Silver) H1"
t0.rows[4].cells[3].text = "XGBoost & CatBoost (MDPI)"
t0.rows[4].cells[4].text = "Deret waktu harga komoditas perak"
t0.rows[4].cells[5].text = "Gradient boosting berbasis pohon unggul dalam peramalan komoditas logam mulia"
t0.rows[4].cells[6].text = "Objek komoditas perak, bukan XAUUSD, tanpa fusi fitur intermarket dan opsi tolak selektif"

# Row 14: Penelitian Ini
t0.rows[14].cells[1].text = "Penelitian Ini (2026)"
t0.rows[14].cells[2].text = "XAUUSD M15 (56.205 Bar)"
t0.rows[14].cells[3].text = "LightGBM Tuned REF-27 (Scale-Invariant Triple Barrier)"
t0.rows[14].cells[4].text = "97 Fitur Kanonikal Multidomain (DXY, MTF, Makro, SMC Kausal)"
t0.rows[14].cells[5].text = "Directional AUC 0,5731, Akurasi 37,20%, Net PnL +$568,96, Profit Factor 1,59, Max DD $85,42"
t0.rows[14].cells[6].text = "Menjawab seluruh kesenjangan: 3-kelas kausal murni, zero lookahead bias, opsi tolak selektif"

# Multiclass metric formulas in Bab II
p396_fixed = (
    "1. Akurasi Multikelas (Multiclass Accuracy): Proporsi total klasifikasi benar terhadap keseluruhan N sampel:\n"
    "   Akurasi = (1 / N) * ∑_{i=1}^N I(y_hat_i == y_i)"
)
p398_fixed = (
    "2. Presisi Multikelas per Kelas (Precision per Class): Ketepatan model saat memprediksi kelas spesifik c (c ∈ {0, 1, 2}):\n"
    "   Presisi_c = TP_c / (TP_c + FP_c)"
)
p400_fixed = (
    "3. Recall Multikelas per Kelas (Recall per Class): Kemampuan model menjaring seluruh kejadian aktual kelas c:\n"
    "   Recall_c = TP_c / (TP_c + FN_c)"
)
p402_fixed = (
    "4. Macro F1-Score: Rata-rata aritmatika tak terbobot dari F1-Score ketiga kelas (Noise, Buy, Sell) guna mengevaluasi ketahanan terhadap ketidakseimbangan kelas:\n"
    "   Macro F1 = (1 / 3) * ∑_{c=0}^2 [ 2 * Presisi_c * Recall_c / (Presisi_c + Recall_c) ]"
)
p409_fixed = (
    "7. Directional ROC-AUC (Buy vs Sell): Luas area di bawah kurva ROC yang dihitung khusus pada sampel non-noise (kelas 1 dan kelas 2), "
    "di mana probabilitas Buy dinormalisasi terhadap total probabilitas Buy dan Sell [ P(Buy) / (P(Buy) + P(Sell)) ] guna mengukur diskriminasi murni arah momentum."
)

# ==============================================================================
# 4. BAB III METODE PENELITIAN
# ==============================================================================
p440_fixed = (
    "Data yang digunakan dalam penelitian ini merupakan data sekunder deret waktu finansial pasangan instrumen XAUUSD pada kerangka waktu M15 "
    "yang diekstraksi melalui antarmuka MetaTrader 5 API broker Exness, didukung data konteks multi-timeframe H1 dan H4 serta kuotasi Indeks Dolar AS (DXY). "
    "Total snapshot penelitian mencakup 56.205 bar lilin M15 yang membentang dari 1 Juli 2024 hingga 13 November 2026. Dataset dipartisi secara sekuensial "
    "kronologis menjadi data latih sebanyak 51.061 bar (1 Juli 2024 hingga 28 Agustus 2026), boundary purging buffer selebar 96 bar lilin M15, "
    "dan himpunan uji out-of-sample (OOS) independen sebanyak tepat 5.000 bar lilin M15 (28 Agustus 2026 hingga 13 November 2026). Di samping itu, "
    "disediakan 48 bar forward buffer setelah jendela OOS guna melengkapi evaluasi pelabelan dan penyelesaian transaksi akhir."
)

p468_fixed = (
    "Metode pelabelan Path-Dependent Scale-Invariant Triple-Barrier menetapkan batas dinamis berdasarkan volatilitas lokal dan struktur mikro:\n"
    "• Take Profit Beli: TP_Buy = max(2 * ZoneSL_Buy, ATR_14)\n"
    "• Take Profit Jual: TP_Sell = max(2 * ZoneSL_Sell, ATR_14)\n"
    "• Stop Loss Adaptif: SL = ZoneSL = clip(|P_t - Zone_Boundary|, 0,75 * ATR_14, 1,50 * ATR_14)\n"
    "• Batas Waktu Vertikal: H = 48 bar candle M15 (ekuivalen 12 jam pasar aktif)\n\n"
    "Observasi diberi label Y_t = 1 (Buy) jika harga menyentuh TP_Buy sebelum SL dan sebelum 48 bar; "
    "Y_t = 2 (Sell) jika harga menyentuh TP_Sell sebelum SL dan sebelum 48 bar; serta Y_t = 0 (Noise/Chop) jika hingga bar ke-48 tidak ada batas spasial yang tersentuh."
)

# Decision timing in Bab III
p469_fixed = (
    "Waktu Keputusan Model (Decision Timing) dan Kausalitas Data:\n"
    "Seluruh fitur prediktor dibentuk murni dari candle yang telah tertutup sempurna pada waktu pengamatan (closed candle t-1). "
    "Keputusan prediksi dan penerbitan probabilitas posterior dilakukan tepat pada detik awal pembukaan candle t. "
    "Penyelarasan data intermarket DXY menerapkan backward as-of alignment: sebanyak 56.195 bar memiliki stempel waktu DXY yang sama persis, "
    "10 bar historis menggunakan observasi DXY tertutup sebelumnya dengan jeda maksimal 75 menit, dan seluruh 5.000 bar OOS memiliki stempel waktu DXY "
    "yang cocok 100% tanpa celah. Dengan protokol ini, integritas kausalitas dijamin tanpa kebocoran data intra-bar."
)

# LightGBM Tuned configuration in Bab III
p511_fixed = (
    "Konfigurasi Model: Penelitian ini menetapkan arsitektur LightGBM Tuned REF-27 dengan regularisasi defensif terstandarisasi untuk mencegah overfitting "
    "pada derau pasar, dengan spesifikasi parameter tetap: n_estimators = 220, learning_rate = 0,025, max_depth = 4, num_leaves = 16, "
    "min_child_samples = 70, reg_alpha = 2,0, reg_lambda = 6,0, colsample_bytree = 0,8, dan subsample = 0,8."
)

# ==============================================================================
# 5. BAB IV HASIL DAN PEMBAHASAN
# ==============================================================================
# Table 9 (Tabel 4.3): Update row 4 to Konvensi B
t9 = doc.tables[9]
# Header update to 3 distinct ratios
t9.rows[0].cells[1].text = "Prediction Coverage (%)"
t9.rows[0].cells[2].text = "Signal-to-Trade Conv. (%)"
t9.rows[0].cells[3].text = "OOS Trade Coverage (%)"
t9.rows[0].cells[4].text = "Jumlah Transaksi"
t9.rows[0].cells[5].text = "Win Rate (%)"
t9.rows[0].cells[6].text = "Net PnL OOS (USD)"

# Row 1: Forced
t9.rows[1].cells[1].text = "100,00% (5.000)"
t9.rows[1].cells[2].text = "9,20%"
t9.rows[1].cells[3].text = "9,20%"
t9.rows[1].cells[4].text = "460"
t9.rows[1].cells[5].text = "38,04%"
t9.rows[1].cells[6].text = "+$509,05 (PF 1,17)"

# Row 2: Active 0.04
t9.rows[2].cells[1].text = "39,12% (1.956)"
t9.rows[2].cells[2].text = "16,36%"
t9.rows[2].cells[3].text = "6,40%"
t9.rows[2].cells[4].text = "320"
t9.rows[2].cells[5].text = "40,94%"
t9.rows[2].cells[6].text = "+$645,32 (PF 1,31)"

# Row 3: Moderate 0.06
t9.rows[3].cells[1].text = "24,26% (1.213)"
t9.rows[3].cells[2].text = "19,62%"
t9.rows[3].cells[3].text = "4,76%"
t9.rows[3].cells[4].text = "238"
t9.rows[3].cells[5].text = "37,82%"
t9.rows[3].cells[6].text = "+$273,43 (PF 1,16)"

# Row 4: REF-27 Resmi (Konvensi B)
t9.rows[4].cells[1].text = "13,78% (689)"
t9.rows[4].cells[2].text = "22,35%"
t9.rows[4].cells[3].text = "3,08%"
t9.rows[4].cells[4].text = "154"
t9.rows[4].cells[5].text = "45,45% (70W/84L)"
t9.rows[4].cells[6].text = "+$568,96 (PF 1,59 | DD $85,42)"

# Row 5: Strict 0.10
t9.rows[5].cells[1].text = "9,20% (460)"
t9.rows[5].cells[2].text = "21,09%"
t9.rows[5].cells[3].text = "1,94%"
t9.rows[5].cells[4].text = "97"
t9.rows[5].cells[5].text = "42,27%"
t9.rows[5].cells[6].text = "+$293,11 (PF 1,46)"

# Table 11 (Tabel 4.5 LODO Konvensi B)
t11 = doc.tables[11]
# Row 1: Model Penuh REF-27
t11.rows[1].cells[1].text = "97 Fitur"
t11.rows[1].cells[2].text = "36,08%"
t11.rows[1].cells[3].text = "0,5731"
t11.rows[1].cells[4].text = "+$568,96"
t11.rows[1].cells[5].text = "1,59"

# Row 2: Ablasi DXY
t11.rows[2].cells[1].text = "85 Fitur"
t11.rows[2].cells[2].text = "36,57%"
t11.rows[2].cells[3].text = "0,5746"
t11.rows[2].cells[4].text = "+$341,14"
t11.rows[2].cells[5].text = "1,36"

# Row 3: Ablasi MTF
t11.rows[3].cells[1].text = "84 Fitur"
t11.rows[3].cells[2].text = "35,88%"
t11.rows[3].cells[3].text = "0,5614"
t11.rows[3].cells[4].text = "+$195,04"
t11.rows[3].cells[5].text = "1,18"

# Row 4: Ablasi Makro
t11.rows[4].cells[1].text = "86 Fitur"
t11.rows[4].cells[2].text = "35,84%"
t11.rows[4].cells[3].text = "0,5721"
t11.rows[4].cells[4].text = "+$196,45"
t11.rows[4].cells[5].text = "1,20"

# Row 5: Ablasi SMC
t11.rows[5].cells[1].text = "36 Fitur"
t11.rows[5].cells[2].text = "36,19%"
t11.rows[5].cells[3].text = "0,5688"
t11.rows[5].cells[4].text = "+$392,52"
t11.rows[5].cells[5].text = "1,41"

# Objective discussion narrative in Bab IV
p602_fixed = (
    "Tabel 4.2 mencerminkan evaluasi empiris obyektif pada 5.000 candle bar OOS. Model usulan LightGBM Tuned (REF-27) mencatatkan "
    "Directional ROC-AUC tertinggi sebesar 0,5731 dan Akurasi 3-kelas tertinggi sebesar 37,20%, mengungguli Dummy Prior (0,5000 / 35,14%), "
    "Random Forest (0,5545 / 36,30%), XGBoost (0,5665 / 36,94%), dan LightGBM Baseline (0,5546 / 36,84%). Sementara itu, dari dimensi kualitas "
    "estimasi probabilitas posterior, model Random Forest mencatatkan Log Loss (1,0919) dan Brier Score (0,6621) sedikit lebih rendah, dan LightGBM Baseline "
    "mencatatkan Macro F1 sedikit lebih tinggi (36,44%). Hal ini menunjukkan bahwa keunggulan model Tuned terletak pada daya diskriminasi arah momentum, "
    "sementara estimasi ketidakpastian probabilitas tetap kompetitif di seluruh metrik."
)

p606_fixed = (
    "Tabel 4.3 memperlihatkan dampak mekanisme Selective Prediction with Reject Option pada 5.000 bar OOS. Pada konfigurasi resmi REF-27 "
    "(margin >= 0,08 dan GK >= 0,85), sistem menghasilkan 689 sinyal selektif (Prediction Coverage 13,78%). Dengan diterapkannya aturan penyelesaian posisi "
    "non-overlapping hingga horizon H=48 bar, sebanyak 154 transaksi dieksekusi (Signal-to-Trade Conversion Rate 22,35%, dan OOS Trade Coverage 3,08%). "
    "Pada Konvensi B yang memanfaatkan forward buffer 48 bar untuk penyelesaian transaksi, sistem menghasilkan 70 transaksi menang dan 84 transaksi kalah "
    "(Win Rate 45,45%), membukukan Net PnL +$568,96 USD, Profit Factor 1,59, dan Maximum Drawdown $85,42. Berdasarkan rincian eksekusi, penutupan posisi "
    "terdiri atas 66 Take Profit, 83 Stop Loss, dan 5 Time Exit (penutupan posisi pada bar ke-48)."
)

p614_fixed = (
    "Hasil pengujian sensitivitas domain (Leave-One-Domain-Out Ablation) pada Tabel 4.5 memperlihatkan bahwa penghilangan domain Multi-Timeframe XAUUSD "
    "menyebabkan penurunan Net PnL paling drastis menjadi +$195,04 USD (penurunan -$373,92 USD) serta penurunan Directional AUC menjadi 0,5614. "
    "Penghilangan domain Makroekonomi juga menurunkan Net PnL menjadi +$196,45 USD. Hal yang menarik dicatat adalah penghilangan domain DXY "
    "menghasilkan sedikit peningkatan pada Macro F1 (36,57%) dan Directional AUC (0,5746), namun Net PnL mengalami penurunan substansial menjadi +$341,14 USD "
    "(selisih -$227,82 USD). Hal ini mengindikasikan bahwa fitur DXY memberikan nilai tambah yang lebih signifikan pada kualitas keputusan transaksi "
    "daripada sekadar metrik diskriminasi arah umum."
)

# ==============================================================================
# 6. BAB V KESIMPULAN DAN SARAN
# ==============================================================================
p624_fixed = (
    "Berdasarkan hasil perancangan, implementasi metodologi kausal strictly causal, dan evaluasi empiris pada 5.000 candle bar out-of-sample (OOS) "
    "data XAUUSD M15, kesimpulan yang dapat ditarik untuk menjawab rumusan masalah penelitian adalah sebagai berikut:"
)

p625_fixed = (
    "1. Sistem klasifikasi probabilistik tiga kelas (Noise, Buy, Sell) berhasil dirancang dan diimplementasikan menggunakan formulasi "
    "Path-Dependent Scale-Invariant Triple Barrier pada horizon 48 candle M15 (12 jam) dengan mengintegrasikan 97 fitur prediktor multidomain kausal "
    "(NewDXY-97F) tanpa kebocoran data masa depan (zero lookahead bias), didukung penegakan 96-bar boundary purging buffer."
)

p626_fixed = (
    "2. Konfigurasi LightGBM Tuned REF-27 dengan regularisasi defensif terbukti menghasilkan kinerja diskriminasi arah yang kompetitif pada data uji OOS, "
    "meraih Directional ROC-AUC tertinggi (0,5731) dan Akurasi tertinggi (37,20%), mengungguli Dummy Prior (0,5000 / 35,14%), Random Forest (0,5545 / 36,30%), "
    "XGBoost (0,5665 / 36,94%), dan LightGBM Baseline (0,5546 / 36,84%). Dari aspek kualitas estimasi probabilitas, model Tuned menghasilkan Log Loss 1,0934 "
    "dan Brier Score 0,6632 yang sangat kompetitif terhadap model pembanding."
)

p627_fixed = (
    "3. Pengujian Leave-One-Domain-Out (LODO) Ablation membuktikan sensitivitas kinerja terhadap masing-masing kelompok fitur, di mana domain konteks "
    "Multi-Timeframe dan proksi Makroekonomi merupakan kontributor paling kritis terhadap profitabilitas finansial (penurunan PnL masing-masing ke +$195,04 dan +$196,45). "
    "Sementara itu, domain Intermarket DXY berkontribusi menjaga stabilitas transaksi finansial (penurunan PnL ke +$341,14 saat diablasi), serta domain SMC "
    "membantu membatasi risiko kerugian drawdown."
)

p629_fixed = (
    "Berdasarkan temuan penelitian dan evaluasi metodologis, beberapa saran yang direkomendasikan bagi pengembangan penelitian berikutnya mencakup:"
)

p630_fixed = (
    "1. Saran Akademis: Penelitian lanjutan disarankan menerapkan metode kalibrasi probabilitas formal terukur (seperti Isotonic Regression atau Temperature Scaling) "
    "dan kurva reliabilitas untuk meningkatkan presisi probabilitas posterior, serta melakukan pengujian lintas periode walk-forward untuk menguji persistensi generalisasi model."
)

p631_fixed = (
    "2. Saran Teknis: Pada implementasi perdagangan waktu nyata (forward testing live), disarankan melakukan pemantauan sistematis terhadap selisih harga eksekusi "
    "(slippage) dan latensi broker MetaTrader 5 guna mengevaluasi keselarasan antara simulasi pengujian dan hasil eksekusi pasar sesungguhnya."
)

# Apply paragraph replacements
replacements = {
    102: abstrak_id_p2,
    105: abstrak_id_p3,
    113: abstract_en_p2,
    116: abstract_en_p3,
    227: p227_fixed,
    235: p235_fixed,
    239: p239_fixed,
    240: p240_fixed,
    241: p241_fixed,
    242: p242_fixed,
    243: p243_fixed,
    244: p244_fixed,
    248: p248_fixed,
    249: p249_fixed,
    250: p250_fixed,
    253: p253_fixed,
    259: p259_fixed,
    260: p260_fixed,
    261: p261_fixed,
    262: p262_fixed,
    282: p282_fixed,
    396: p396_fixed,
    398: p398_fixed,
    400: p400_fixed,
    402: p402_fixed,
    409: p409_fixed,
    440: p440_fixed,
    468: p468_fixed,
    469: p469_fixed,
    511: p511_fixed,
    602: p602_fixed,
    606: p606_fixed,
    614: p614_fixed,
    624: p624_fixed,
    625: p625_fixed,
    626: p626_fixed,
    627: p627_fixed,
    629: p629_fixed,
    630: p630_fixed,
    631: p631_fixed,
}

for idx, text in replacements.items():
    if idx < len(doc.paragraphs):
        doc.paragraphs[idx].text = text

# Save the updated document
doc.save(doc_path)
print(f"Successfully updated and saved: {doc_path}")
