# RANGKUMAN KOMPREHENSIF DISKUSI SKRIPSI

## Judul
**Penerapan Algoritma LightGBM untuk Prediksi Probabilitas Arah Harga XAUUSD Berbasis Multi-Timeframe, Indeks Dolar AS (DXY), dan Makroekonomi**

## Tujuan Dokumen
Dokumen ini merangkum seluruh keputusan, temuan audit, koreksi metodologis, dan arah revisi yang telah dibahas agar dapat digunakan sebagai konteks kerja oleh AI lain.

---

# 1. KONTEKS PENELITIAN

Peran:
- **Peneliti A** = auditor/reviewer skripsi.
- **Peneliti B** = pembuat skripsi sekaligus penyusun program/implementasi.

Fokus penelitian:
- XAUUSD.
- Timeframe utama M15.
- Horizon prediksi 75 menit = T+5 candle M15.
- Target binary direction.
- Algoritma utama LightGBM.
- Fitur: technical/price action/SMC/Fibonacci/momentum/volatility, DXY, multi-timeframe, dan makroekonomi.
- Validasi kronologis/time-series.
- Fokus pada out-of-sample dan kualitas probabilitas.
- Bukan penelitian trading live atau portfolio management.

---

# 2. RIWAYAT AUDIT BAB I–III

Sebelumnya dibahas:
1. Rangkuman audit putaran 1–6.
2. Dua PDF sebagai pedoman standar skripsi.
3. Draft Bab I dan revisinya.
4. Konsistensi Bab I–III.
5. Formula dan konstruksi fitur.
6. Leakage/lookahead bias.
7. Desain macroeconomic features.
8. Pertanyaan apakah XGBoost/Random Forest perlu dijadikan pembanding.

Fokus audit Bab I:
- kualitas penulisan;
- cakupan masalah;
- KBBI;
- revisi yang diperlukan;
- rumusan masalah diubah menjadi bentuk pernyataan;
- konsistensi antara judul, rumusan masalah, tujuan, batasan, dan metodologi.

---

# 3. KONDISI BAB I TERKINI

## 3.1 Latar Belakang
Membahas:
- karakter XAUUSD intraday;
- nonlinear, nonstationary, noisy;
- technical indicators;
- SMC;
- machine learning;
- LightGBM;
- integrasi DXY, makroekonomi, dan multi-timeframe;
- research gap terkait klasifikasi arah, integrasi variabel, dan risiko leakage.

Fokus:
> LightGBM memprediksi arah XAUUSD pada horizon 75 menit dengan fitur causal yang mencakup DXY, makroekonomi, dan multi-timeframe di atas fitur technical/SMC.

## 3.2 Rumusan Masalah
Versi terakhir sudah berbentuk pernyataan:
1. Belum diketahui kinerja LightGBM Baseline untuk klasifikasi arah XAUUSD T+5 menggunakan causal features termasuk DXY, macro, dan MTF.
2. Belum diketahui peningkatan kinerja setelah tuning dibandingkan baseline pada out-of-sample.
3. Belum diketahui kontribusi DXY, macro, dan MTF terhadap kinerja model.

## 3.3 Batasan
- XAUUSD CFD.
- M15.
- T+5 = 75 menit.
- LightGBM.
- Baseline dan tuned.
- Sekitar 65 canonical features.
- Technical/SMC/Fibonacci/momentum/volatility + DXY + macro + MTF.
- Causal feature construction.
- Dataset: 50.000 XAUUSD M15; 10.000 H1; 5.000 H4; 50.000 M15 DXY.
- Chronological train/validation/test.
- Tidak melakukan trading simulation/risk management/real forward testing.

## 3.4–3.7
Tujuan, manfaat, CRISP-DM, dan sistematika bab sudah diarahkan agar selaras dengan scope.

---

# 4. TEMUAN AUDIT UTAMA

## 4.1 Scope yang Paling Konsisten

Scope terbaik:
> **LightGBM Baseline vs LightGBM Tuned + integrasi DXY + makroekonomi + multi-timeframe + target XAUUSD T+5.**

Ini lebih konsisten dengan judul dibanding menjadikan penelitian sebagai benchmark banyak algoritma.

---

# 5. SCOPE CREEP YANG HARUS DIKENDALIKAN

Elemen yang pernah muncul tetapi terlalu jauh jika tidak masuk rumusan masalah:
- selective prediction/reject option;
- BUY/SELL/STANDBY;
- execution engine;
- lot size;
- SL/TP;
- RRR;
- trailing BEP;
- Daily Loss Limit;
- live Exness;
- forward trading;
- Profit Factor;
- Maximum Drawdown;
- XGBoost;
- Random Forest.

Jika tidak diuji secara formal, jangan menjadikannya inti metodologi.

Fokus:
> predictive modeling + probabilistic classification + feature contribution/ablation + OOS evaluation.

Bukan:
> sistem trading otomatis.

---

# 6. OVERCLAIM YANG HARUS DIHINDARI

Hindari:
- “model kebal dari overfitting” hanya berdasarkan rasio sampel/fitur;
- “zero lookahead bias”;
- “100% bebas leakage”;
- “jaminan kausalitas murni”;
- “membuktikan signifikansi kontribusi” hanya dari feature gain;
- menyebut DXY sebagai “leading signal” tanpa pengujian lead-lag;
- menyebut SMC sebagai bukti langsung transaksi institusional;
- menyebut LightGBM sebagai “superior” atau “gold standard”.

Gunakan:
- “dirancang untuk mencegah/mengurangi risiko lookahead bias”;
- “menggunakan informasi yang tersedia pada timestamp t”;
- “menganalisis kontribusi relatif”;
- “mengukur perubahan kinerja”;
- DXY sebagai “variabel intermarket”;
- SMC sebagai “kerangka representasi price action”;
- LightGBM “dipilih karena sesuai untuk data tabular nonlinear”.

---

# 7. MASALAH JUMLAH 65 FITUR

Pernah ditemukan ketidaksesuaian antara narasi dan tabel.

Narasi lama kira-kira:
- 17 domain 1;
- 26 SMC;
- 6 MTF;
- 13 DXY;
- 3 macro;
= 65.

Distribusi aktual yang terlihat lebih dekat:
- fitur 1–6 = 6;
- fitur 33–50 = 18;
- SMC/Fibonacci = 23;
- MTF = 6;
- DXY = 9;
- macro = 3;
- total = 65.

**Jangan mengunci angka 65 sebelum master feature list final dibuat.** Setelah desain macro berubah, hitung ulang semuanya.

---

# 8. SPLIT DATA

Pernah ditemukan:
- train = 34.785;
- validation = 7.450;
- test = 7.450;
- total = 49.685.

Jika dataset awal 50.000, ada 315 baris yang belum dijelaskan.

Harus dijelaskan apakah 315 baris:
- warm-up rolling indicator;
- target horizon;
- purging;
- missing data;
- atau alasan lain.

---

# 9. LABEL T+5

Formula:

`Y_t = 1 jika Close_(t+5) > Close_t`

`Y_t = 0 jika Close_(t+5) <= Close_t`

Secara matematis valid.

Namun kelas 0 mencakup equal-close. Jadi jangan menyebut kelas 0 selalu “bearish”. Lebih tepat:
- non-increasing/down-or-flat; atau
- tie harus ditangani eksplisit.

---

# 10. FORMULA FVG DAN ORDER BLOCK

## FVG
Formula harus menjelaskan struktur tiga candle dan peran candle tengah. Jika hanya membandingkan t dan t-2, hubungan dengan candle t-1 harus dijelaskan.

## Order Block
Formula sebelumnya masih ambigu dan memiliki simbol seperti `Exp` yang perlu didefinisikan. Semua simbol wajib memiliki definisi dan sumber data.

Semua feature formula harus dapat diaudit terhadap timestamp t.

---

# 11. MASALAH FITUR MAKROEKONOMI

Versi awal menggunakan:
- `Is_NFP_Week`
- `Is_CPI_Day`
- `Is_FOMC_Week`

Ini sebenarnya **calendar/event proxies**, bukan variabel makroekonomi aktual.

Karena judul menyebut “Makroekonomi”, desain yang lebih kuat adalah memakai actual macroeconomic data dan/atau macro surprise variables.

---

# 12. DESAIN FITUR MAKRO YANG DIREKOMENDASIKAN

Contoh:

## NFP
- NFP Actual;
- NFP Forecast/Consensus jika historis konsisten;
- NFP Surprise = Actual − Forecast;
- perubahan dari rilis sebelumnya jika relevan;
- waktu sejak rilis.

## CPI
- CPI Actual;
- CPI Forecast/Consensus jika tersedia;
- CPI Surprise = Actual − Forecast;
- perubahan CPI;
- waktu sejak rilis.

## Federal Reserve
- Fed Funds Rate;
- perubahan suku bunga;
- rate surprise jika tersedia;
- waktu sejak FOMC.

Potensial:
- Core CPI;
- PPI;
- Unemployment Rate.

Jangan menambah fitur hanya untuk mengejar angka 65.

---

# 13. TEMPORAL ALIGNMENT MACRO

Macro event low-frequency, XAUUSD M15 high-frequency.

Aturan utama:
> Macro value hanya boleh digunakan setelah waktu rilis resminya.

Contoh event-state:
- `HoursSinceNFP`;
- `HoursSinceCPI`;
- `HoursSinceFOMC`;
- `NFP_Surprise_Last`;
- `CPI_Surprise_Last`;
- `FOMC_RateChange_Last`.

Sebelum rilis, actual value tidak boleh muncul di fitur.

---

# 14. DATA REVISI MACRO DAN RISIKO LOOKAHEAD

Data ekonomi dapat direvisi.

Jika memakai final/revised data yang tersedia sekarang untuk mensimulasikan masa lalu, ada risiko informasi yang belum tersedia pada timestamp historis masuk ke model.

Untuk desain ketat:
- pertimbangkan real-time vintage data;
- ALFRED atau sumber historical-vintage yang sesuai;
- release timestamp;
- jangan hanya memakai nilai final saat ini tanpa mempertimbangkan availability.

Jika vintage sulit diperoleh, nyatakan sebagai keterbatasan dan minimalkan risiko leakage.

---

# 15. SUMBER DATA MACRO YANG PERNAH DIBAHAS

- U.S. Bureau of Labor Statistics (BLS) untuk jadwal rilis Employment Situation/NFP dan CPI.
- FRED untuk seri makroekonomi.
- FRED API untuk akses data.
- ALFRED/vintage data untuk pertimbangan real-time historical availability.

Jika AI lanjutan membahas detail API, jadwal, atau dataset terbaru, verifikasi sumber resmi melalui web.

---

# 16. GROUPING FITUR

## Base
Technical + SMC + Fibonacci + momentum + volatility/price action.

## DXY
Fitur dari indeks dolar AS.

## Macro
Actual macroeconomic data dan/atau macro surprise + event-state.

## MTF
Informasi H1/H4 yang dihitung secara causal untuk konteks M15.

## Full
Base + DXY + Macro + MTF.

---

# 17. RELATIVE FEATURE GAIN

Formula:

`RelativeGain_i = Gain_i / Σ Gain_k × 100%`

Valid sebagai normalisasi gain.

Namun jangan menyebutnya “kontribusi kausal”. Lebih tepat:
> normalized relative LightGBM gain / kontribusi relatif berdasarkan gain.

Untuk kontribusi kelompok fitur terhadap performa, ablation lebih kuat.

---

# 18. CLASS WEIGHT DAN FAIRNESS BASELINE VS TUNED

Pernah ditemukan tuned menggunakan:
`class_weight='balanced'`
sementara baseline tidak.

Artinya perbedaan performa tidak hanya berasal dari hyperparameter tree/learning rate. Class weighting juga berubah.

Solusi:
- jelaskan class_weight sebagai bagian tuning; atau
- samakan perlakuan jika ingin isolasi hyperparameter; atau
- dokumentasikan seluruh konfigurasi.

---

# 19. HYPERPARAMETER TUNING

Harus jelas metode:
- grid search;
- random search;
- Bayesian optimization/Optuna;
- manual search;
- atau metode lain.

Jangan menyebut “optimization” jika sebenarnya hanya trial manual.

Harus jelas:
- parameter space;
- validation strategy;
- objective;
- seed;
- stopping criteria;
- test set tidak digunakan saat tuning.

---

# 20. PERTANYAAN TERBARU: PERLU XGBOOST/RANDOM FOREST?

Pertanyaan:
> Dengan judul penelitian tersebut, apakah perlu melakukan komparasi dengan XGBoost dan Random Forest, atau cukup LightGBM Baseline dan LightGBM Tuned?

**Keputusan yang direkomendasikan: tidak wajib memasukkan XGBoost dan Random Forest.**

Desain utama yang lebih sesuai:
> **LightGBM Baseline → LightGBM Tuned → Ablation Study → OOS Evaluation → Probability Calibration/Analysis.**

---

# 21. ALASAN TIDAK PERLU XGBOOST/RF

Judul berfokus pada penerapan LightGBM, bukan benchmark algoritma.

Variabel penelitian:
- LightGBM = algoritma;
- MTF = kelompok fitur;
- DXY = kelompok fitur;
- Macro = kelompok fitur;
- probabilitas arah XAUUSD = output/task.

Jika XGBoost/RF dimasukkan secara serius, penelitian bergeser menjadi comparative/benchmark study.

Konsekuensi:
- baseline tiap model;
- tuning tiap model;
- parameter tiap model;
- training/evaluasi tiap model;
- fairness perbandingan;
- pembahasan model terbaik;
- kemungkinan perubahan rumusan masalah dan judul.

Jika tidak diminta dosen/pembimbing, penambahan ini tidak diperlukan.

---

# 22. ABLATION STUDY LEBIH RELEVAN

Karena judul menekankan MTF, DXY, dan Macro, lakukan:

### A — Base
Technical + SMC + feature dasar.

### B — Base + DXY

### C — Base + Macro

### D — Base + MTF

### E — Full
Base + DXY + Macro + MTF.

Bandingkan:
- ROC-AUC;
- PR-AUC;
- Log Loss;
- Brier Score;
- Accuracy bila tetap diperlukan;
- calibration.

Ini langsung menguji apakah fitur yang disebut dalam judul memberikan informasi tambahan.

---

# 23. PROBABILITY CALIBRATION SANGAT PENTING

Karena judul memakai kata **“Prediksi Probabilitas”**, evaluasi sebaiknya tidak berhenti di Accuracy/ROC-AUC.

Disarankan:
- ROC-AUC;
- PR-AUC;
- Log Loss;
- Brier Score;
- calibration curve/reliability diagram;
- ECE bila sesuai.

Makna:
> jika model memberi probabilitas 0,80, apakah outcome positif memang terjadi kira-kira 80% pada kelompok prediksi tersebut?

Ini lebih sesuai dengan kata “probabilitas” daripada sekadar label BUY/SELL.

Jika class weighting digunakan, perhatikan bahwa kualitas probabilitas dapat berubah dan kalibrasi menjadi lebih penting.

---

# 24. DESAIN EKSPERIMEN YANG DIREKOMENDASIKAN

## Tahap 1
LightGBM Baseline.

## Tahap 2
LightGBM Tuned.

## Tahap 3
Out-of-Sample Evaluation: Baseline vs Tuned.

## Tahap 4
Ablation:
- Base;
- Base + DXY;
- Base + Macro;
- Base + MTF;
- Full.

## Tahap 5
Probability evaluation:
- ROC-AUC;
- PR-AUC;
- Log Loss;
- Brier Score;
- calibration.

## Tahap 6
Feature/group contribution:
- normalized gain;
- SHAP bila digunakan;
- terutama performance delta dari ablation.

---

# 25. RUMUSAN MASALAH YANG DIREKOMENDASIKAN

1. **Belum diketahui kinerja LightGBM Baseline dalam memprediksi arah XAUUSD pada horizon T+5 menggunakan fitur causal yang mencakup DXY, makroekonomi, dan multi-timeframe.**

2. **Belum diketahui peningkatan kinerja LightGBM setelah tuning hyperparameter dibandingkan dengan konfigurasi baseline pada data out-of-sample.**

3. **Belum diketahui kontribusi relatif kelompok fitur DXY, makroekonomi, dan multi-timeframe terhadap kinerja prediksi LightGBM.**

Jika aspek probabilitas ingin dijadikan fokus eksplisit, dapat ditambahkan evaluasi kualitas probabilitas melalui Log Loss, Brier Score, dan calibration. Namun perubahan tersebut harus disinkronkan dengan Bab I–III.

---

# 26. TUJUAN PENELITIAN

Harus satu-ke-satu dengan rumusan masalah:

1. Mengukur kinerja LightGBM Baseline untuk prediksi arah XAUUSD T+5 menggunakan fitur causal yang mencakup DXY, macro, dan MTF.
2. Mengukur peningkatan kinerja setelah tuning dibandingkan baseline pada out-of-sample.
3. Menganalisis kontribusi relatif kelompok DXY, macro, dan MTF melalui ablation/feature analysis.
4. Jika aspek probabilitas ditambahkan ke rumusan masalah: mengevaluasi kualitas kalibrasi probabilitas.

---

# 27. BATASAN PENELITIAN YANG DISARANKAN

Tetap fokus pada:
- XAUUSD;
- M15;
- T+5 = 75 menit;
- binary direction;
- LightGBM;
- baseline dan tuned;
- causal feature engineering;
- DXY;
- macroeconomic variables;
- MTF;
- chronological split;
- OOS evaluation;
- probability quality.

Jangan menjadikan fokus utama:
- trading execution;
- lot sizing;
- SL/TP;
- RRR;
- trailing stop;
- Daily Loss Limit;
- broker/live execution;
- portfolio optimization;
- Profit Factor;
- Maximum Drawdown;
- live forward trading.

---

# 28. STRUKTUR BAB III YANG DISARANKAN

## 3.1 Kerangka Penelitian
## 3.2 Data dan Sumber Data
## 3.3 Preprocessing
## 3.4 Feature Engineering
### 3.4.1 Base Technical/SMC
### 3.4.2 DXY
### 3.4.3 Macro
### 3.4.4 Multi-Timeframe
## 3.5 Pembentukan Label T+5
## 3.6 Pembentukan Dataset Chronological
## 3.7 LightGBM Baseline
## 3.8 Hyperparameter Tuning
## 3.9 LightGBM Tuned
## 3.10 Ablation Study
## 3.11 Evaluasi Probabilitas
## 3.12 Feature Contribution
## 3.13 Alur Eksperimen

Tidak perlu trading execution layer jika tidak diuji.

---

# 29. CHECKLIST TEMPORAL/CAUSAL

Untuk setiap fitur, tanyakan:
> Apakah nilai fitur pada timestamp t dapat dihitung hanya dari informasi yang sudah tersedia pada atau sebelum t?

Checklist:
- tidak menggunakan future candle;
- tidak menggunakan future high/low/close;
- rolling calculation hanya memakai data ≤ t;
- MTF H1/H4 tidak memakai candle yang belum close;
- macro actual baru masuk setelah release;
- forecast historis harus benar-benar tersedia pada saat itu jika digunakan;
- target T+5 hanya label, bukan input;
- scaler/transformer fit pada train saja;
- tuning tidak melihat test;
- test hanya untuk evaluasi akhir;
- pertimbangkan vintage macro data.

---

# 30. POSISI XGBOOST/RANDOM FOREST

Keputusan kerja saat ini:

> **Jangan masukkan XGBoost dan Random Forest ke eksperimen utama kecuali ada tuntutan dosen/pembimbing atau rumusan masalah berubah menjadi studi komparatif algoritma.**

Jika suatu saat diminta benchmark:
- gunakan fitur yang sama;
- gunakan split yang sama;
- gunakan test set yang sama;
- definisikan baseline fair;
- dokumentasikan tuning setiap model;
- jangan memberikan keuntungan metodologis ke satu model;
- revisi scope/judul bila klaim penelitian berubah.

Default:
> tetap LightGBM.

---

# 31. JAWABAN JIKA DOSEN BERTANYA “KENAPA TIDAK XGBOOST/RF?”

Jawaban yang konsisten:

> Penelitian ini tidak dirancang sebagai penelitian benchmarking antaralgoritma, melainkan berfokus pada penerapan dan evaluasi LightGBM untuk prediksi probabilitas arah XAUUSD dengan integrasi fitur multi-timeframe, DXY, dan makroekonomi. Oleh karena itu, evaluasi utama difokuskan pada perbandingan LightGBM baseline dan tuned serta pengujian kontribusi kelompok fitur melalui ablation study.

---

# 32. PRIORITAS PEKERJAAN SELANJUTNYA

### Prioritas 1 — Finalisasi macro
Putuskan actual, surprise, event-state, atau kombinasi.

### Prioritas 2 — Rebuild master feature list
Setelah macro final:
- hitung ulang jumlah fitur;
- pastikan angka 65 benar-benar konsisten jika tetap dipakai;
- buat tabel seluruh fitur;
- definisi;
- formula;
- sumber;
- timestamp availability;
- group.

### Prioritas 3 — Audit leakage
Audit semua fitur satu per satu.

### Prioritas 4 — Finalisasi eksperimen
Minimal:
- baseline;
- tuned;
- ablation;
- OOS;
- probability calibration.

### Prioritas 5 — Sinkronisasi Bab I–III
Pastikan:
> Judul → Latar Belakang → Gap → Rumusan Masalah → Tujuan → Batasan → Metodologi → Eksperimen → Evaluasi

semuanya konsisten.

---

# 33. HAL YANG TIDAK BOLEH DIASUMSIKAN

AI lanjutan jangan menganggap:
- 65 fitur sudah final;
- 3 fitur macro lama masih layak disebut macro;
- SMC otomatis causal;
- feature gain = causal contribution;
- class_weight tidak memengaruhi probabilitas;
- test set boleh digunakan untuk tuning;
- jumlah sample/features menjamin tidak overfit;
- AUC lebih tinggi otomatis berarti probabilitas lebih terkalibrasi;
- XGBoost/RF wajib hanya karena umum digunakan.

Semua harus diverifikasi secara metodologis.

---

# 34. KESIMPULAN BESAR

Arah penelitian yang paling konsisten:

> **LightGBM sebagai algoritma utama untuk prediksi probabilitas arah XAUUSD T+5, dengan integrasi Base Technical/SMC + DXY + Makroekonomi aktual/berbasis event + Multi-Timeframe, menggunakan konstruksi causal dan chronological OOS evaluation.**

Eksperimen utama:
> **LightGBM Baseline vs LightGBM Tuned**

Eksperimen tambahan yang sangat relevan:
> **Base / Base+DXY / Base+Macro / Base+MTF / Full**

Evaluasi:
> **ROC-AUC + PR-AUC + Log Loss + Brier Score + Calibration**

Analisis kontribusi:
> **feature gain/SHAP + terutama ablation performance delta**

XGBoost dan Random Forest:
> **opsional, bukan wajib.**

Fokus penelitian:
> **prediction/probability modeling**, bukan trading execution.

---

# 35. INSTRUKSI UNTUK AI YANG AKAN MELANJUTKAN

Jika AI lain membaca dokumen ini, urutan kerja yang disarankan:

1. Pahami judul dan scope.
2. Jangan langsung mengubah 65 fitur.
3. Finalisasi desain macro terlebih dahulu.
4. Audit temporal availability.
5. Rebuild master feature list.
6. Audit seluruh formula.
7. Pastikan data split konsisten.
8. Pastikan baseline vs tuned fair.
9. Rancang ablation study.
10. Pastikan evaluasi probabilitas sesuai dengan kata “probabilitas”.
11. Sinkronkan Bab I–III.
12. Hanya tambahkan XGBoost/RF jika ada alasan akademik yang jelas.

**Prinsip utama audit:**
> Penelitian harus menjawab apa yang dijanjikan judul, bukan menambahkan eksperimen sebanyak mungkin.
