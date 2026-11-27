# -*- coding: utf-8 -*-
"""
Script to apply comprehensive corrections to DRAF NASKAH SKRIPSI LENGKAP 2.docx:
1. Fix all vestigial mentions:
   - 65 fitur / 65 Fitur -> 97 fitur / 97 Fitur Multidomain (NewDXY-97F)
   - T+5 / 75 menit -> H=48 candle M15 (12 jam) / horizon 48 bar
   - v5.2 / v5.2 Frozen Protocol -> REF-27 / REF-27 Frozen Protocol
   - 7.450 bar -> 5.000 candle bar OOS (dengan jeda purging buffer 96 candle bar)
   - target biner -> target klasifikasi tiga kelas Triple Barrier (Noise, Buy, Sell)
2. Fix 3-class metric formulas:
   - Macro F1: (F1_0 + F1_1 + F1_2) / 3
   - Multiclass Log Loss: - (1/N) sum sum y_ik ln(p_ik)
   - Multiclass Brier Score: (1/N) sum sum (p_ik - y_ik)^2
3. Update Table 3.1 DXY feature formulas:
   - DXY_ATR_Impulse_6: Clip((Close_DXY - Close_DXY_{t-6}) / ATR_DXY_14, -5.0, 5.0)
   - DXY_Sweep_High_Rec12: RollingMax_12((High_DXY > RollHigh_20_{t-1}) * (Close_DXY < RollHigh_20_{t-1}))
   - DXY_Sweep_Low_Rec12: RollingMax_12((Low_DXY < RollLow_20_{t-1}) * (Close_DXY > RollLow_20_{t-1}))
4. Update Table 0 (research gap) and Table 6 (tahapan penelitian) to remove all vestigial mentions.
"""
import docx

doc_path = r"d:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF NASKAH SKRIPSI LENGKAP 2.docx"
doc = docx.Document(doc_path)

# 1. Text replacements in paragraphs
replacements = [
    # Fitur
    ("Master 65 Fitur Kanonikal Multidomain", "Master 97 Fitur Multidomain (NewDXY-97F)"),
    ("65 fitur kanonikal", "97 fitur multidomain"),
    ("65 fitur stasioner", "97 fitur stasioner"),
    ("65 fitur prediktor", "97 fitur prediktor"),
    ("65 fitur", "97 fitur"),
    ("65 Fitur", "97 Fitur"),
    
    # Target & Horizon
    ("horizon terstandardisasi 75 menit (T+5)", "horizon terstandardisasi 48 candle M15 / 12 jam (H=48)"),
    ("horizon 75 menit (T+5)", "horizon 48 bar M15 (H=48)"),
    ("horizon 75 menit", "horizon 48 candle M15 (12 jam)"),
    ("(H = 5 candle M15 atau 75 menit)", "(H = 48 candle M15 atau 12 jam)"),
    ("H = 5 candle M15", "H = 48 candle M15"),
    ("target biner arah pergerakan harga", "target klasifikasi tiga kelas Triple Barrier (Noise, Buy, Sell)"),
    ("target biner", "target multikelas 3-kelas"),
    ("Y_t in {0, 1}", "Y_t in {0, 1, 2}"),
    ("Y_t \in {0, 1}", "Y_t \in {0, 1, 2}"),
    ("T+5", "H=48"),
    
    # Protocol & Model Name
    ("v5.2 Frozen Protocol", "REF-27 Frozen Protocol"),
    ("v5.2 Frozen", "REF-27 Frozen"),
    ("v5.2", "REF-27"),
    
    # Data Split
    ("70% data latih (34.785 bar), 15% data validasi (7.450 bar), dan 15% data uji out-of-sample (7.450 bar)",
     "data latih kronologis (51.108 bar), jeda purging 96 bar, dan 5.000 candle bar data uji out-of-sample independen"),
    ("7.450 candle bar M15 tengah yang dialokasikan untuk penyetelan hyperparameter",
     "partisi data validasi kronologis yang dialokasikan untuk penyetelan hiperparameter"),
    ("7.450 candle bar M15 akhir yang disisihkan secara mutlak",
     "5.000 candle bar M15 akhir (OOS) yang disisihkan secara mutlak"),
    ("7.450 lilin M15)", "5.000 lilin M15 OOS)"),
    ("7.450 candle M15)", "5.000 candle M15 OOS)"),
    ("7.450 bar", "5.000 bar OOS"),
    ("7.450 candle", "5.000 candle OOS"),
]

for p in doc.paragraphs:
    for old_t, new_t in replacements:
        if old_t in p.text:
            p.text = p.text.replace(old_t, new_t)

# 2. Fix specific formulas in paragraphs
# P402: Macro F1
doc.paragraphs[402].text = (
    "4. Macro F1-Score: Rata-rata harmonis tak terbobot dari F1-Score masing-masing dari ketiga kelas "
    "(Kelas 0: Noise, Kelas 1: Buy, Kelas 2: Sell) guna mengevaluasi ketahanan diskriminasi model tanpa terdistorsi "
    "oleh ketidakseimbangan proporsi sampel antar-kelas:"
)
doc.paragraphs[403].text = "\tMacroF1 = (F1_0 + F1_1 + F1_2) / 3\t(2.26)"

# P405 & P406: Multiclass Log Loss
doc.paragraphs[405].text = "5. Logarithmic Loss (Log Loss): Penalti matematis terhadap ketidakpastian kalibrasi probabilitas multikelas:"
doc.paragraphs[406].text = "\tLogLoss = - 1/N ∑_{i=1}^N ∑_{k=0}^2 y_{i,k} ln(p_{i,k})\t(2.20)"

# P407 & P408: Multiclass Brier Score
doc.paragraphs[407].text = "6. Brier Score: Kuadrat rata-rata selisih deviasi antara vektor probabilitas keluaran model terhadap label ground truth multikelas (one-hot encoding):"
doc.paragraphs[408].text = "\tBrier = 1/N ∑_{i=1}^N ∑_{k=0}^2 (p_{i,k} - y_{i,k})²\t(2.21)"

# P553: Multiclass Confusion Matrix
doc.paragraphs[553].text = (
    "1. Confusion Matrix & Metrik Klasifikasi Multikelas: Menghitung tabulasi silang matriks 3×3 (Noise, Buy, Sell) "
    "untuk mengukur Akurasi, Presisi makro, Recall makro, dan Macro F1-Score pada evaluasi data uji out-of-sample."
)

# P565: Multiclass Evaluation Metrics
doc.paragraphs[565].text = """Keterangan:
• N: total jumlah sampel pada dataset pengujian out-of-sample (5.000 bar M15)
• N_accepted(τ): jumlah sampel yang memperoleh keputusan prediksi (tidak di-reject) pada selisih margin |P(Buy) - P(Sell)| ≥ τ dan GK_Vol_Ratio ≥ 0,85
• A_τ: himpunan indeks sampel yang diterima pada ambang τ
• |A_τ|: kardinalitas atau banyaknya elemen dalam himpunan A_τ (|A_τ| = N_accepted(τ))
• 𝟙(·): fungsi indikator bernilai 1 jika kondisi di dalamnya benar dan bernilai 0 jika salah
• ŷ_i: label prediksi kelas arah harga yang diterbitkan model {0: Noise, 1: Buy, 2: Sell}
• y_{i,k}: elemen matriks one-hot encoding dari label ground truth kelas k pada sampel ke-i

Selain metrik prediksi selektif di atas, evaluasi kinerja model juga mencakup:
1. Logarithmic Loss (Log Loss Multikelas): Penalti ketidakpastian probabilitas prediksi terhadap label ground truth tiga kelas:
   LogLoss = - (1/N) ∑_{i=1}^N ∑_{k=0}^2 y_{i,k} ln(p_{i,k})
2. Brier Score Multikelas: Rata-rata kuadrat deviasi antara estimasi probabilitas p_{i,k} dengan label one-hot y_{i,k}:
   Brier = (1/N) ∑_{i=1}^N ∑_{k=0}^2 ( p_{i,k} - y_{i,k} )²
3. Macro F1-Score: Rata-rata harmonis tak terbobot dari F1-score seluruh tiga kelas guna mengantisipasi ketidakseimbangan kelas:
   MacroF1 = ( F1_0 + F1_1 + F1_2 ) / 3, dengan F1_k = 2 × (Precision_k × Recall_k) / (Precision_k + Recall_k)
4. Area Under the ROC Curve (OvR-AUC & Directional AUC): Mengukur daya diskriminasi One-vs-Rest rata-rata seluruh kelas serta Directional AUC (Buy vs Sell) pada sampel berarah.
5. Normalized Relative Feature Gain & Leave-One-Domain-Out Ablation: Mengukur persentase penurunan loss yang disumbangkan oleh 97 fitur multidomain dan menguji sensitivitas model ketika satu domain fitur dihilangkan."""

# 3. Clean table cells
for table in doc.tables:
    for row in table.rows:
        for cell in row.cells:
            for old_t, new_t in replacements:
                if old_t in cell.text:
                    cell.text = cell.text.replace(old_t, new_t)

# 4. Update Table 3.1 specific DXY formulas
for table in doc.tables:
    for row in table.rows:
        if len(row.cells) >= 4:
            f_name = row.cells[1].text.strip()
            if f_name == "DXY_ATR_Impulse_6":
                row.cells[2].text = "Clip((Close_DXY - Close_DXY_{t-6}) / ATR_DXY_14, -5.0, 5.0)"
                row.cells[3].text = "Intermarket DXY: Impuls momentum perubahan harga Dolar AS 6-bar dinormalisasi ATR"
            elif f_name == "DXY_Sweep_High_Rec12":
                row.cells[2].text = "RollingMax_12((High_DXY > RollHigh_20_{t-1}) * (Close_DXY < RollHigh_20_{t-1}))"
                row.cells[3].text = "Intermarket DXY: Sapuan likuiditas atas DXY terhadap rolling high 20 bar dalam jendela 12 bar"
            elif f_name == "DXY_Sweep_Low_Rec12":
                row.cells[2].text = "RollingMax_12((Low_DXY < RollLow_20_{t-1}) * (Close_DXY > RollLow_20_{t-1}))"
                row.cells[3].text = "Intermarket DXY: Sapuan likuiditas bawah DXY terhadap rolling low 20 bar dalam jendela 12 bar"

doc.save(doc_path)
print("Dokumen DRAF NASKAH SKRIPSI LENGKAP 2.docx berhasil diperbarui dan dibersihkan secara total!")
