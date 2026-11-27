# TOTALAN RECAP PENYESUAIAN DRAF SKRIPSI UTAMA (`DRAF NASKAH SKRIPSI LENGKAP bersih.docx`) → `REF-31` (`67` Fitur)
**Target File (BELUM DIUBAH — hanya peta audit revisi):** [DRAF NASKAH SKRIPSI LENGKAP bersih.docx](file:///d:/SKRIPSI%20INFORMATIKA/01_DOKUMEN_SKRIPSI/Naskah_Draf_Utama/DRAF%20NASKAH%20SKRIPSI%20LENGKAP%20bersih.docx) (`638` Paragraf, `13` Tabel)  
**Dokumen Acuan Kebenaran Tunggal:** [DOSSIER_AUDIT_MODEL_SKRIPSI_REF31.md](file:///d:/SKRIPSI%20INFORMATIKA/DOSSIER_AUDIT_MODEL_SKRIPSI_REF31.md)

---

## 1. ATURAN EMAS PENYERAGAMAN (NOL DATA "PLIN-PLAN" BAB I–V)

Saat ini di dalam `DRAF NASKAH SKRIPSI LENGKAP bersih.docx` ditemukan **percampuran 4 versi lama** sekaligus (`65F T+5 biner`, `7.450 OOS / 70:15:15`, `56.205 bar / 97F R:R 1:2.0`, dan angka placeholder `66,95% / AUC 0,7410`). Sebelum naskah diedit, **seluruh bab dan tabel wajib dikunci ke SATU standar `REF-31` berikut**:

| Parameter Kanonikal | Nilai Lama yang Tersebar di `.docx` (SALAH/CAMPUR) | **Nilai Tunggal Wajib `REF-31` (SERAGAM BAB I–V)** |
| :--- | :--- | :--- |
| **Jumlah & Nama Fitur** | `65 fitur` (`P256, P384, P508, Tabel 1`) vs `97 fitur` (`P123, P202, P422`) | **`67 Fitur Kanonikal Multidomain (REF-31)`**: `32` Mikrostruktur/SMC/Momentum + `13` MTF H1/H4 & Rentang + `12` Intermarket DXY + `10` Makroekonomi/GK/Sesi |
| **Total Snapshot & Partisi** | `50.000` (`P390, T0`) vs `56.205` (`P205, P400, P551`) vs `70:15:15 (35K/7.5K/7.5K)` (`P552`) vs `7.450` (`P464, P497`) | **`56.670` bar M15** (`2024-07-01` s.d. `2026-11-23`): **`51.526` Latih (`90,92%`) + `96` Purging (`0,17%`) + `5.000` OOS (`8,82%`) + `48` Forward Buffer (`0,08%`)** + Validasi Multirezim `20K OOS (4 Fold)` |
| **Horizon & Purging** | `H = 5 / 75 menit` (`P309, P382, P389`) & `purging 10 bar` (`P383, P391, P552, P586`) vs `H = 48` & `96 bar` (`P187, P307, P418`) | Mutlak **`H = 48 bar (12 jam)`** dan **`Purging Buffer = 96 bar M15`** di semua bab |
| **Formulasi Target & Barrier** | Biner `C_{t+5} > C_t` (`P315, T6`) vs `ZoneSL R:R 1:2.0` (`P426`) | **`3-Class Triple-Barrier B1 (R:R 1:1.5)`**: $SL = \max(1{,}2 \cdot \text{ZoneSL}, 10{,}0)$ dan $TP = \max(1{,}5 \cdot SL, \text{ATR}_{14})$ |
| **Aturan Selective Gate** | `tau = 0,50..0,80` (`P350, P385, P461, T9`) vs `theta = 0,08 & GK >= 0,85` (`P123, P346, P451`) | **`\|P(Buy) - P(Sell)\| >= 0,05` dan `P(Buy) >= 0,36` / `P(Sell) >= 0,35`** |
| **Metrik Uji OOS Utama** | `Acc 66,95%, F1 66,88%, AUC 0,7410, LL 0,6120, Brier 0,2085` (`P124, P531, P560, P587, T8`) | **`Acc 40,26%`, `Macro F1 37,19%`, `OvR-AUC 0,5489`, `Dir-AUC 0,5294`, `LogLoss 1,0780`, `Brier 0,6538`** (DSS `5K`: `289` tr, `WR 46,02%`, `+\$483,38`, `PF 1,23`, `DD \$139,62`) |
| **Jumlah Rumusan Masalah** | `4 butir` di Bab I (`P193–P196`), tapi `ketiga rumusan` di Bab V (`P585`) & `3 butir` kesimpulan (`P586–P588`) | **Konsisten `4 butir`** di Rumusan Masalah (Bab I), Tujuan Isomorfis (Bab I), Sistematika Bab V (`P234`), dan Kesimpulan (Bab V) |
| **Lingkungan & Demo Sistem** | `Python 3.11 / LGBM 4.3.0`, `Dasbor QuantLGB`, `SL Cap $16 +$44.98` (`P550, P557, T12`) | `Python 3.11/3.13` sesuai versi terpasang saat eksperimen, **`Prototipe AI Inference Demo (Streamlit / Evaluator OOS)`** tanpa mencampur narasi profit akun bot `QuantLGB` |

---

## 2. PETA PENYESUAIAN LENGKAP PER BAGIAN (PARAGRAF & TABEL)

### A. Bagian Awal (`ABSTRAK [P120–P126]` & `ABSTRACT [P129–P134]`)
1. **`[P123]` & `[P131]`:**
   * Ganti **`97 fitur`** → **`67 fitur prediktor multidomain kanonikal (REF-31)`** (`32` M15/SMC/Momentum, `13` MTF H1/H4 & Rentang, `12` DXY, `10` Makroekonomi/Volatilitas GK/Sesi).
   * Ganti ambang selektif **`theta = 0,08` dan `GK_Vol_Ratio >= 0,85`** → **`|P(Buy) - P(Sell)| >= 0,05` dengan batas minimum probabilitas arah (`P(Buy) >= 0,36` atau `P(Sell) >= 0,35`)**.
   * Jelaskan formulasi barrier **`B1` adaptif (`R:R 1:1.5`, $H=48$ bar)**.
2. **`[P124]` & `[P132]`:**
   * Ganti seluruh angka biner lama (`66,95%`, `66,88%`, `ROC-AUC 0,7410`, `LogLoss 0,6120`, `Brier 0,2085`) dengan hasil riil `Canonical 5K OOS` `REF-31`: **`Akurasi 40,26%`, `Macro F1-Score 37,19%`, `OvR ROC-AUC 0,5489`, `LogLoss 1,0780`, `Brier Score 0,6538`**, serta validasi selektif **`WR 46,02%` (`PF 1,23`, `MaxDD \$139,62`)** dan konsistensi **`10/11` bulan positif** di uji multirezim `20.000` bar.
   * Perbarui kesimpulan LODO di abstrak agar sesuai hasil riil: domain **Multi-Timeframe (`H1/H4`)**, **Makroekonomi/GK**, dan **Intermarket DXY** secara bersama menopang ketahanan diskriminasi & performa DSS (penghapusan MTF menjatuhkan `OvR-AUC` ke `0,5211` & menghapus DXY memangkas PnL DSS 5K hingga `-64%`).

### B. BAB I: PENDAHULUAN (`[P182–P234]`)
1. **`1.1 Latar Belakang [P187–P190]`:**
   * `[P188]`: Ganti simbol `theta` generik agar selaras dengan definisi resmi `|P(Buy) - P(Sell)| >= 0,05` dan ambang arah dominan (`0,36/0,35`), hapus ketergantungan wajib `GK >= 0,85`.
   * `[P190]`: Pastikan penyebutan `67 fitur` (jika disinggung) dan sebutkan validasi **5.000 bar OOS kanonikal** + **20.000 bar Walk-Forward 4-Fold**.
2. **`1.2 Rumusan Masalah [P193–P196]`:**
   * `[P193]`: Ganti **`Master 97 Fitur Kanonikal Multidomain`** → **`67 Fitur Kanonikal Multidomain (REF-31)`**.
3. **`1.3 Batasan Masalah [P199–P209]`:**
   * `[P199]`: Ubah rentang data dari `13 November 2026` menjadi **`1 Juli 2024 s.d. 23 November 2026`** (`56.670` bar kanonikal, dengan uji OOS utama `6 September – 20 November 2026` serta uji multirezim `20.000` bar Jan–Nov 2026).
   * `[P200]`: Sebutkan secara spesifik barrier `B1 R:R 1:1.5` adaptif ATR dan `H = 48 bar`.
   * `[P202]`: **KRUSIAL** — ganti total rincian **`97` fitur (`12 + 13 + 11 + 61`)** menjadi **`67` fitur (`32` Mikrostruktur M15/SMC/Momentum + `13` MTF H1/H4 & Rentang + `12` Intermarket DXY + `10` Makroekonomi/Volatilitas GK/Sesi)**.
   * `[P203]`: Sesuaikan rincian `10` fitur domain Makroekonomi/GK/Sesi (**3** proksi makro `Macro_Pre_Event_Tension`, `Macro_Danger_Zone`, `Macro_Volatility_Regime`, **2** volatilitas/efisiensi `GK_Vol_Ratio`, `VarRatio_4_16`, dan **5** waktu/sesi `VWAP_Session_Z`, `Hour_Sin`, `Hour_Cos`, `Day_Sin`, `Day_Cos` — **hapus klaim `Is_NFP_Week / Is_CPI_Day / Is_FOMC_Week` jika tidak dipakai langsung sebagai kolom fitur!**).
   * `[P205]`: Ganti **`56.205 bar (51.061 latih / 96 purge / 5.000 OOS / 48 buffer)`** → **`56.670 bar (51.526 latih [90,92%] / 96 purge [0,17%] / 5.000 OOS [8,82%] / 48 forward buffer [0,08%])`**, dan cantumkan pengujian tambahan *Walk-Forward 4-Fold* (`20.000` bar).
   * `[P206]`: Tambahkan **`OvR ROC-AUC`** dan **`Directional ROC-AUC`** secara eksplisit.
4. **`1.4 Tujuan [P212]`, `1.5 Manfaat [P218–P219]`, `1.6 Tahapan CRISP-DM [P224, P227]`:**
   * `[P212]`, `[P224]`: Ganti **`97 fitur`** → **`67 fitur (REF-31)`**.
   * `[P219]` & `[P227]`: Sesuaikan kata-kata luaran dari fokus "eksekusi bot MT5 live/trading" ke **"purwarupa Sistem Pendukung Keputusan (DSS) berbasis inferensi probabilitas & antarmuka uji offline/online (Streamlit)"** agar selaras dengan demo Sempro non-RPL.

### C. BAB II: TINJAUAN PUSTAKA (`[P235–P385]` & `Tabel 2.1 [Table 0]`)
1. **`[P256]`, `[P375]`, `[P384]`:** Ganti **`65 fitur kanonikal`** dan rincian lama `(12 + 6 + 11)` menjadi **`67 fitur kanonikal REF-31 (32 + 13 + 12 + 10)`**.
2. **KRUSIAL — Bersihkan Sisa Teori Biner `T+5` (`75 menit`) & `Purging 10 bar`:**
   * `[P309]`: Hapus **`H = 5 candle bar / 75 menit`** → ganti **`H = 48 candle bar / 12 jam (sehingga total jendela purging 2 × 48 = 96 bar)`**.
   * `[P312]`: Ganti rumus regresi nominal & `[P315–P316]` **HAPUS rumus biner `Y_t = 1 jika Close_(t+5) > Close_t`** — ganti dengan definisi matematis **3-Class Triple-Barrier (`0 = Noise`, `1 = Buy`, `2 = Sell`)** horizon `H = 48`.
   * `[P329–P331]` & `[P347]`: Sesuaikan keterangan dari *binary cross-entropy / Sigmoid* $\sigma(F(x))$ menjadi **Multiclass Log-Loss / Softmax** 3 kelas $P(Y=k|x) = \frac{\exp(z_k)}{\sum_{j=0}^2 \exp(z_j)}$.
   * `[P341]`: Samakan parameter **LightGBM Tuned** di teks dengan `Tabel 3.5` (`num_leaves = 16`, `max_depth = 4`, `min_child_samples = 70`, `reg_alpha = 2,0`, `reg_lambda = 6,0`, `min_split_gain = 0,02`, `n_estimators = 220`, `lr = 0,025` — **saat ini `[P341]` masih menulis `max_depth = 5, min_child_samples = 50, reg_alpha = 0.1, reg_lambda = 1.0`!**).
   * `[P346]` & `[P350–P351]`: Ganti aturan `theta = 0,08` + `GK >= 0,85` + rumus biner $\max(P, 1-P) < \tau$ menjadi aturan selektif **3-Class `REF-31`**: $|P(\text{Buy}) - P(\text{Sell})| \ge 0{,}05$ dan $P(\text{Buy}) \ge 0{,}36$ atau $P(\text{Sell}) \ge 0{,}35$.
   * `[P360]`: Ganti keterangan *"masing-masing kelas (Kelas 0 dan Kelas 1)"* → **`tiga kelas (Kelas 0, Kelas 1, dan Kelas 2)`**.
   * `[P382–P385]`: Ganti **`horizon 75 menit (T+5)`**, **`purging buffer 10 bar`**, **`65 fitur`**, dan **`tau in [0.50, 0.80]`** menjadi `H=48 bar`, `purging 96 bar`, `67 fitur REF-31`, dan `edge >= 0,05`.
   * **`Table 0` (`Tabel 2.1` baris akhir `R14`):** Ganti `50.000 Candle` & `Master 65 Fitur` → **`56.670 Candle (OOS 5K + 20K 4-Fold)`** & **`67 Fitur Kanonikal REF-31`**.

### D. BAB III: METODE PENELITIAN (`[P386–P547]` & `Table 1..6`)
1. **Perbaiki Semua Angka Dataset & Horizon yang Masih "Plin-Plan":**
   * `[P389–P393]`: Hapus **`75 menit (T+5)`**, **`50.000 candle`**, **`65 fitur`**, **`target biner T+5`**, **`purging 10 candle bar`**, **`tau in [0.50, 0.80]`**! Ganti semuanya ke `56.670 bar`, `67 fitur REF-31`, `3-Class H=48`, `purging 96 bar`, `edge & threshold REF-31`.
   * `[P400–P403]`: Ganti `56.205` / `51.061` → **`56.670` / `51.526`** (`2024-07-01` s.d. `2026-11-23`), sesuaikan juga jumlah tarikan bar `H1` (`35.000`), `H4` (`12.000`), dan `DXY` (`56.670` terselaraskan).
   * `[P404–P408]`: **Periksa `Is_NFP_Week / Is_CPI_Day / Is_FOMC_Week`**! Di `REF-31` aktual ([real_macro_pipeline.py](file:///d:/SKRIPSI%20INFORMATIKA/real_macro_pipeline.py#L94)), fitur makro kalender yang dipakai bernilai kontinu/event-window **`Macro_Pre_Event_Tension`**, **`Macro_Danger_Zone`**, dan **`Macro_Volatility_Regime`** (diturunkan dari jadwal NFP, CPI/PPI, & FOMC). Sesuaikan nama variabelnya agar cocok 1:1 dengan kode asli!
   * `[P411, P414–P416, P419]`: Update kecocokan `merge_asof`, angka partisi `51.526 / 96 / 5.000 / 48 / 56.670`, dan **HAPUS rumus `[P419]`: `Indeks_Purge = { t | t_split - 5 <= t <= t_split + 5 }`** (itu rumus lama `T+5`, bertabrakan langsung dengan `[P418]` yang menyebut `96 bar`!).
2. **Taksonomi Fitur (`[P421–P423]` & `Table 1` = `Tabel 3.1`):**
   * `[P421–P423]`: Judul subbab masih menyebut **`Master 65 Fitur`**, teks `[P422]` menyebut **`97 fitur`**! Ubah keduanya menjadi **`67 Fitur Kanonikal Multidomain (REF-31)`** (`32 + 13 + 12 + 10`).
   * **`Table 1` (`Tabel 3.1` saat ini 66 baris = 65 fitur lama):** **WAJIB DIGANTI TOTAL** ke daftar eksak **67 fitur `REF-31`** (sebab di `Table 1` sekarang masih tertulis nama fitur lama yang sudah tidak ada seperti `FVG_Bull`, `OB_Bull`, `BOS_Bull`, `Channel_400_Pos`, `Pullback_EMA_Bull`, `DXY_Trend`, `XAU_DXY_Ratio`, `Is_NFP_Week`, `Is_CPI_Day`, padahal di program aslinya memakai `Dist_Active_FVG_Bull`, `Dist_Active_OB_Bull`, `DXY_H4_Trend_Z`, `GK_Vol_Ratio`, `Macro_Pre_Event_Tension`, dll.!).
3. **Formulasi Barrier & Simulasi Perhitungan Manual (`[P426–P508]` & `Table 2–5`):**
   * `[P426]` & `[P428]`: Ubah `ZoneSL` & `TP = 2 * ZoneSL (R:R 1:2.0)` menjadi formula **`B1 R:R 1:1.5`**: $SL = \max(1{,}2 \cdot \text{ZoneSL}, 10{,}0)$ dan $TP = \max(1{,}5 \cdot SL, \text{ATR}_{14})$.
   * `[P429–P466]` (`Tabel 3.2 & 3.3`): Sesuaikan contoh nama fitur manual agar menggunakan nama fitur **resmi `REF-31`** (`Body_Ratio`, `ATR_Pct`, `Dist_Active_FVG_Bull`, `DXY_H4_Trend_Z`, `Trend_H4_Bull`) daripada fitur lama (`SMT_Divergence_Bull`, `FVG_Bull`, `OB_Bull`).
   * `[P479–P480]`: **SALAH KONFIGURASI MODEL PEMBANDING!** Teks menyebut `XGBoost n_estimators=300, max_depth=5` dan `RF n_estimators=300, max_depth=8`, padahal uji benchmark nyata kita memakai:
     * `XGBoost`: `n_estimators=220, max_depth=4, learning_rate=0.025, subsample=0.80, colsample_bytree=0.60, reg_alpha=2.0, reg_lambda=6.0, tree_method="hist"`
     * `Random Forest`: `n_estimators=120, max_depth=7, min_samples_leaf=40, random_state=42`
   * `[P482]`: Ganti nama berkas `.pkl` freeze menjadi **`model_m15_skripsi_ref31.pkl`** (`REF-31 Protocol Freeze`).
   * `[P484–P508]`: Perbaiki simulasi manual LightGBM:
     * `[P424, P443, P444, P498]`: Ubah `M = 300` & `η = 0.10` → **`M = 220` dan `η = 0,025`** (sesuai `Tabel 3.5`!).
     * `[P491]`: Hapus kalimat *"klasifikasi biner dengan fungsi objektif logistik"*.
     * `[P505]` & `[P507–P508]`: Hapus penjelasan biner lama `τ = 0.60 / 0.65`, seragamkan menjadi aturan **`REF-31`**: $|P(\text{Buy}) - P(\text{Sell})| \ge 0{,}05$ dan $P(\text{Buy}) \ge 0{,}36$ / $P(\text{Sell}) \ge 0{,}35$.
4. **Metrik Evaluasi, Rancangan Uji, & Antarmuka Demo (`[P510–P547]` & `Table 6`):**
   * `[P510]` & `[P526]`: Ganti **`7.450 lilin M15`** → **`5.000 lilin M15 (Canonical OOS)` serta validasi multi-fold `20.000` lilin**.
   * `[P515]`, `[P538]`: Ganti **`65 fitur`** → **`67 fitur REF-31`**, dan `[P523]` & `[P540–P541]` ganti `56.205 / 51.061` → `56.670 / 51.526`.
   * `[P518–P523]`: Hapus rumus `Binary LogLoss / Binary Brier / MacroF1 2 kelas`, ganti menjadi versi **Multiclass 3-Kelas** ($k \in \{0,1,2\}$) plus tambahkan definisi **`OvR ROC-AUC`** dan **`Directional ROC-AUC`**.
   * **`Table 6` (`Tabel 3.6 Blackbox`):** Di `R4` & `R5` masih tertulis **`65 elemen`** dan **`P(Up) + P(Down) == 1.0`**! Ganti menjadi **`67 elemen`** dan **`P(Noise) + P(Buy) + P(Sell) == 1.0`**, serta di `R6` ganti aturan `tau` menjadi aturan **`REF-31`** (`edge >= 0,05` & `p_dom >= 0,36/0,35`).
   * `[P532]`: Sesuaikan paragraf *Rancangan Antarmuka* dari "dashboard live MT5" menjadi **Prototipe Antarmuka Uji Inferensi AI (*Streamlit / Model Decision Inspector*)**: input sampel CSV / pemilihan tanggal OOS → ekstraksi `67` fitur kausal → probabilitas Softmax 3-kelas + `Top-5` fitur pemicu + grafik konteks & validasi.

### E. BAB IV: HASIL PENGUJIAN DAN PEMBAHASAN (**PERLU PENGGANTIAN MENYELURUH**)
Hampir seluruh `[P550–P582]` dan `Tabel 4.1 s.d. 4.6 (Table 7–12)` di `bersih.docx` saat ini **berisi angka proyek lama (biner 70/15/15)** sehingga **wajib diganti total** dengan angka `REF-31` di [DOSSIER_AUDIT_MODEL_SKRIPSI_REF31.md](file:///d:/SKRIPSI%20INFORMATIKA/DOSSIER_AUDIT_MODEL_SKRIPSI_REF31.md):
1. **`[P551–P554]` & `Tabel 4.1 (Table 7)`:**
   * Hapus `56.205 bar`, `70% (35.000) / 15% (7.500) / 15% (7.500)`, `purging 10 bar (T+5)`, dan `Kurtosis 6,85` / `Mean Close $2.385,42`.
   * Ganti dengan **`56.670` bar (`51.526 / 96 / 5.000 / 48`)**, data `Tabel 4.1` asli (`XAUUSD Close Mean 3.638,31`, `XAUUSD Log-Return Kurtosis = 45,74` — sangat *fat-tailed*!), dan `Spread` rata-rata `135,18` poin (`$1,35/oz`).
2. **`[P557–P558]`:**
   * Hapus `Python 3.11 / LightGBM 4.3.0 / binary log-loss / early stopping iterasi ke-312 / val loss 0,6108`.
   * Ganti dengan spesifikasi pelatihan **`LightGBM Multiclass 3-Class`** (`n_estimators=220`, regularisasi defensif `P_LGBM_M`, waktu latih `2,23` detik pada `51.526` bar).
3. **`[P560–P562]` & `Tabel 4.2 (Table 8)`:**
   * Ganti seluruh angka lama (`Dummy 50,85%`, `LGBM Tuned 66,95% / AUC 0,7410 / LL 0,6120`) dengan hasil asli `Canonical 5K OOS` + **Confusion Matrix `3×3`** (`[[221, 496, 448], [196, 796, 622], [269, 956, 996]]`) + perbandingan jujur multirezim `20K` (`F1..F4` di mana `XGBoost` menang di `Fold 1` lalu terdegradasi di `Fold 4` & `Unseen -$59,19`, sementara **`REF-31 LightGBM` paling merata di `4/4` fold dan menang di `Canonical 5K` (`+\$483,38`, `OvR 0,5489`, `F1 37,19%`) serta `Unseen 20–26 Nov` (`+\$87,64`)**!).
   * Tambahkan hasil **`50× Coin-Flip Null Test` (`Z-score = +2,67`)** untuk membungkam keraguan bahwa hasil positif hanya berasal dari manajemen R:R!
4. **`[P564–P566]` & `Tabel 4.3 (Table 9)`:**
   * Hapus `tau = 0,60 -> 78,40% (1.605 peluang)`.
   * Ganti dengan tabel resmi *Selective Gate Sweep* `REF-31` pada `5K OOS` (`Coverage 100% → 48,2% → 14,4%`, WR `42,94% → 46,02% → 50,00%`, PF `1,12 → 1,23 → 1,46`) dan `20K OOS` (`PnL +\$530,60 → +\$1.696,02`, DD `\$1.287,85 → \$447,87`, Max Loss Streak `13× → 8×`).
5. **`[P568–P570]` & `Tabel 4.4 (Table 10)`:**
   * Hapus `65 fitur` & `Ret_DXY_M15 = 9,42%`.
   * Ganti dengan **Top-15 Feature Gain `REF-31`** (`#1 Range_24H_Ratio 8,89%`, `#2 Trend_H4_Bull 8,87%`, `#3 ATR_Pct 7,31%`, `#4 DXY_H4_Trend_Z 6,27%`, `#5 Dist_PDH 5,00%`, ..., Top-15 = `68,43%`).
6. **`[P572–P574]` & `Tabel 4.5 (Table 11)`:**
   * Hapus tabel ablasi lama (`66,88% → 61,40%`).
   * Ganti dengan **LODO Ablation `REF-31` 4 Domain** (`All 67F`, `Tanpa DXY`, `Tanpa MTF`, `Tanpa Makro`, `Tanpa M15/SMC`) pada `Canonical 5K` & `20K` (yang membuktikan secara tegas penurunan performa tajam saat DXY, MTF, dan Makro dilepas).
7. **`[P576–P578]`, `Subbab Live Validation [P550]` & `Tabel 4.6 (Table 12)`:**
   * Hapus klaim **`SL Cap \$16.00`**, **`+\$44.98`**, **`latensi 18,5 ms`**, **`M=300`**, **`tau=0,60`**, dan **`Dasbor Real-Time QuantLGB`** (`Table 12 R6, R7, R10`)!
   * Ganti dengan pengujian fungsionalitas **Pipeline Inferensi `REF-31` + Demo Streamlit AI + Uji Paritas Zero-Leakage** (selisih slice pendek vs histori panjang `0,000e+00`) + Validasi *Unseen* pasca-cutoff (`20–26 Nov 2026`: `33` trade, `WR 45,45%`, `+\$87,64`) + `1.5× Wick Shock (+\$437,31)` + `Friction \$1,00 (+\$875,72)`.
8. **`5.4 Pembahasan Hasil Penelitian [P580–P582]`:**
   * Perbarui seluruh angka yang dikutip di narasi pembahasan (`66,88%`, `65 fitur`, `num_leaves=16 & reg_lambda=2.0`, `78,40%`) ke angka resmi `REF-31` (`37,19% Macro F1`, `67 fitur`, `reg_lambda=6,0`, `WR 46,02%–50,00%`, `Z=+2,67` vs *Coin-Flip*).

### F. BAB V: PENUTUP (`[P583–P592]`)
1. **`[P585]`:** Ubah **"ketiga rumusan masalah"** → **"keempat rumusan masalah"** (harus sinkron dengan `4` butir Rumusan Masalah di Bab I `[P193–P196]`).
2. **`[P586–P588]`:** Ganti seluruh poin kesimpulan lama (`65 fitur`, `purging 10 bar`, `90,85%/0,17%/8,90%/0,08%`, `66,95%`, `0,7410`, `0,6120`, `78,40%`, `18,73%`) menjadi **4 butir Kesimpulan** yang menjawab 1-ke-1 dengan 4 Rumusan Masalah menggunakan angka sah **`REF-31`** (`67` fitur, `56.670` bar / `96` bar purge, `OvR-AUC 0,5489`, `Macro F1 37,19%`, `LogLoss 1,0780`, `WR 46,02%` / `PnL +\$483,38` di 5K & `10/11` bulan hijau di 20K, serta hasil Gain & LODO 3 Pilar `REF-31`).

---

## 3. CATATAN KETIDAKKONSISTENAN MIKRO TAMBAHAN YANG WAJIB DIRAPIKAN
* **`[P66]`:** Typo *"Program Studi Informatikai"* → *"Program Studi Informatika"*.
* **`[P143]`:** Ada titik nyasar berdiri sendiri `.` di Bab I — hapus.
* **`[P173–P175]`:** `DAFTAR TABEL` masih menampilkan judul template nyasar (`Tabel 2.2 Kalimat efektif`, `Tabel 2.3 Pertalian Kalimat`) — wajib regenerate daftar tabel & daftar gambar otomatis di Word setelah revisi.
* **`[P241, P259–P287, P348, P361–P362, P419, P489]`:** Periksa ulang *Equation Object* yang kosong pada dump teks (pastikan seluruh persamaan di Word aktif tampil dan nomor persamaan urut `(2.1)` s.d. `(3.x)` tanpa duplikat atau loncat nomor seperti `(2.26)` / `(2.25)` sebelum `(2.20)` di `[P361–P364]`).
* **`[P595–P637]` (`Daftar Pustaka`):** Beberapa entri memiliki tanda titik ganda `..` di akhir baris dan urutannya terpecah dua kelompok alfabet (`Akita..Wilder` lalu `Bieganowski..Zhang`) — wajib digabung & diurutkan satu abjad A–Z!
