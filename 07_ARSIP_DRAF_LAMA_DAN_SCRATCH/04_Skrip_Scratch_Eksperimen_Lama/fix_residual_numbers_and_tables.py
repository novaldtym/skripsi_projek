# -*- coding: utf-8 -*-
import docx

DOC_PATH = r'd:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF NASKAH SKRIPSI LENGKAP 2.docx'

doc = docx.Document(DOC_PATH)
print("Fixing residual numbers and hyperparameter tables...")

# 1. Update text paragraphs
for p in doc.paragraphs:
    t = p.text
    if '56.087' in t:
        p.text = t.replace('56.087', '56.205')
    if '51.108' in t:
        p.text = t.replace('51.108', '51.061')
    if '50.000 candle bar M15 XAUUSD' in t:
        p.text = "1. Mengumpulkan 56.205 candle bar M15 XAUUSD, didukung bar konteks H1 dan H4, serta data intermarket DXY via MetaTrader 5 API."

# 2. Update Table 7 (Baseline)
t7 = doc.tables[7]
t7_data = [
    ['Nama Hyperparameter', 'Nilai Konfigurasi Baseline', 'Justifikasi Komputasional'],
    ['objective', 'multiclass (num_class = 3)', 'Klasifikasi probabilistik 3-kelas: Noise (0), Buy (1), Sell (2)'],
    ['boosting_type', 'gbdt', 'Gradient Boosting Decision Tree standar'],
    ['n_estimators', '100', 'Jumlah pohon boosting default pustaka'],
    ['learning_rate', '0.10', 'Laju pembelajaran default pustaka'],
    ['num_leaves', '31', 'Batas daun default (2^5 - 1) tanpa regularisasi'],
    ['max_depth', '-1 (unlimited)', 'Kedalaman pohon tanpa batasan hierarki'],
    ['min_child_samples', '20', 'Batas minimum sampel per daun default'],
    ['subsample', '1.00', 'Menggunakan 100% sampel baris tanpa bagging'],
    ['colsample_bytree', '1.00', 'Menggunakan 100% fitur tanpa feature bagging'],
    ['reg_alpha / reg_lambda', '0.00 / 0.00', 'Tanpa penalti regularisasi L1 dan L2']
]

for r_idx, row in enumerate(t7_data):
    if r_idx < len(t7.rows):
        for c_idx, val in enumerate(row):
            t7.rows[r_idx].cells[c_idx].text = val

# 3. Update Table 8 (Tuned REF-27)
t8 = doc.tables[8]
t8_data = [
    ['Nama Hyperparameter', 'Nilai Konfigurasi Tuned (REF-27)', 'Justifikasi Defensif Anti-Overfitting'],
    ['objective', 'multiclass (num_class = 3)', 'Klasifikasi probabilistik 3-kelas dengan fungsi rugi multiclass log-loss'],
    ['boosting_type', 'gbdt', 'Algoritma penambahan pohon berbasis gradien dan hessian'],
    ['n_estimators', '220', 'Titik konvergensi optimal hasil early stopping pada 5-Fold Purged CV'],
    ['learning_rate', '0.025', 'Laju pembelajaran konservatif untuk mencegah overshooting gradien'],
    ['num_leaves', '16', 'Dibatasi ketat di bawah 2^4 guna meredam kompleksitas pohon asimetris'],
    ['max_depth', '4', 'Maksimal 4 tingkat hierarki untuk mencegah overfitting pada derau mikro'],
    ['min_child_samples', '70', 'Wajib minimal 70 candle per daun guna meredam volatilitas lokal'],
    ['subsample (bagging_fraction)', '0.80', 'Pencuplikan acak 80% baris dengan subsample_freq = 1'],
    ['colsample_bytree (feature_fraction)', '0.60', 'Pencuplikan acak 60% fitur per pohon untuk dekorasi fitur'],
    ['reg_alpha (L1) / reg_lambda (L2)', '2.00 / 6.00', 'Penalti L1 kuat mereduksi fitur tidak relevan, L2 meredam bobot ekstrem'],
    ['min_split_gain', '0.02', 'Ambang batas minimal perolehan informasi sebelum pembelahan simpul']
]

for r_idx, row in enumerate(t8_data):
    if r_idx < len(t8.rows):
        for c_idx, val in enumerate(row):
            t8.rows[r_idx].cells[c_idx].text = val

doc.save(DOC_PATH)
print("Residual numbers and tables updated successfully.")
