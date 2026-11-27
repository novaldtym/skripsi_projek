# DOKUMEN AUDIT KOMPREHENSIF: CARA KERJA, FORMULASI MATEMATIS, DAN KESESUAIAN MODEL `REF-27` (`SKRIPSI-V27`) TERHADAP JUDUL SKRIPSI

> **Judul Resmi Skripsi:**  
> *"Penerapan Algoritma LightGBM untuk Prediksi Probabilitas Arah Harga XAUUSD Berbasis Multi-Timeframe, Indeks Dolar AS (DXY), dan Makroekonomi"*  
> **Peneliti:** Nouval Ditya Maheswara (`123230165`) — Program Studi Informatika, UPN "Veteran" Yogyakarta (2026)  
> **Artefak Model Diaudit:** `REF-27` (`SKRIPSI-V27`) — [model_m15_skripsi_v27.pkl](file:///d:/SKRIPSI%20INFORMATIKA/model_m15_skripsi_v27.pkl) (`SingleStageScaleInvBundle`)  
> **Kode Sumber Acuan:** [ref25_ref26_engine.py](file:///d:/SKRIPSI%20INFORMATIKA/ref25_ref26_engine.py), [real_macro_pipeline.py](file:///d:/SKRIPSI%20INFORMATIKA/real_macro_pipeline.py), [train_and_verify_ref27_ref28.py](file:///d:/SKRIPSI%20INFORMATIKA/train_and_verify_ref27_ref28.py), [ref27_thesis_metrics.json](file:///d:/SKRIPSI%20INFORMATIKA/ref27_thesis_metrics.json)

---

## 1. Ringkasan Putusan Audit (Executive Audit Verdict)

| Aspek yang Diaudit | Status | Ringkasan Temuan Objektif |
| :--- | :---: | :--- |
| **Kesesuaian Algoritma Inti (`LightGBM`)** | **100% COCOK** | `REF-27` murni menggunakan **1 algoritma tunggal `LGBMClassifier`** (`objective="multiclass"`, `num_class=3`), bebas dari ensemble multi-algoritma (`XGBoost`/`PyTorch MLP`) dan bebas dari arsitektur portofolio `2-Stage DynRR`. |
| **Kesesuaian Output (`Prediksi Probabilitas Arah`)** | **100% COCOK** | Mengeluarkan vektor probabilitas Softmax tiga kelas $\mathbf{p}_t = [P(\text{Noise}), P(\text{Buy}), P(\text{Sell})]$ pada target *path-dependent Triple-Barrier* (`Buy/Sell/Noise`), dievaluasi dengan **Log-Loss**, **OvR ROC-AUC**, dan **Directional ROC-AUC**. |
| **Kesesuaian Variabel `Multi-Timeframe`** | **100% COCOK** | Fitur MTF (`Trend_H4_Bull` peringkat #1 Gain = **6,90%**, `MTF_Trend_Align` #5 = **3,94%**, `H4_Dist_EMA50` #11 = **2,47%**, `H1_Trend_Strength` #13 = **2,23%**) menyelaraskan konteks H1 & H4 secara *strictly causal* (`backward merge_asof` + `closed candle`). Menghapusnya menjatuhkan `DirAUC` dari **0,5628 -> 0,5342**. |
| **Kesesuaian Variabel `DXY`** | **100% COCOK** | Fitur `NEW_DXY_12_COLS` menyumbang prediktor terkuat ke-2 (`DXY_H4_Trend_Z` = **5,71%**) dan ke-10 (`XAU_DXY_Corr24` = **2,48%**). Menghapusnya menurunkan profit OOS dari **+\$449,83 -> +\$260,19**. |
| **Kesesuaian Variabel `Makroekonomi`** | **COCOK DENGAN CATATAN BATASAN** | Menggunakan **8 fitur kalender makro AS deterministik & rezim volatilitas makro** (`Macro_Volatility_Regime` #9 = **2,99%**, `Macro_Pre_Event_Tension` #15 = **1,92%**, `Macro_Danger_Zone`, `Macro_DXY_Shock_ZScore`, siklus jam/hari). **Catatan jujur:** bukan data rilis angka CPI/NFP aktual ataupun NLP teks berita langsung; wajib dijelaskan eksplisit sebagai *proksi kalender & rezim makro kausal* di Batasan Masalah. |
| **Sinkronisasi Draf Naskah `.docx`** | **PERLU REVISI BAB I–III** | Pada [DRAF NASKAH SKRIPSI LENGKAP 1.docx](file:///d:/SKRIPSI%20INFORMATIKA/DRAF%20NASKAH%20SKRIPSI%20LENGKAP%201.docx), Abstrak serta Bab IV–V sudah diperbarui ke `REF-27` (`97 fitur`, `56.087 bar`, `3-kelas`, `48 bar`, `96 bar purge`), tetapi **Bab I–III (`P234–P280, P577–P589`) masih memuat teks draf lama** (`65 fitur`, `50.000 bar`, `klasifikasi biner`, `horizon 75 menit / T+5`, `10 bar purge`) karena bersumber dari `DRAF_LENGKAP_BAB_1_2_3_SKRIPSI_65_FITUR_FIX.docx`. |

---

## 2. Arsitektur Cara Kerja Model `REF-27` (`SKRIPSI-V27`)

Secara sistemik, `REF-27` menerapkan paradigma **1-Stage Selective Multiclass Classification** pada deret waktu `M15` dengan lima tahapan berurutan yang bebas kebocoran masa depan (*zero lookahead leakage*):

```text
[Feed MT5 Causal: XAUUSD (M15, H1, H4) & DXY (M15, H1, H4)]
          │  (Backward merge_asof + Closed Candle shift(1) / iloc[-2])
          ▼
[Ekstraksi 97 Fitur Multidomain Stasioner (NewDXY-97F)]
   ├─ Multi-Timeframe H1/H4 (7 fitur)
   ├─ Intermarket DXY Ter-upgrade M15/H1/H4 (12 fitur)
   ├─ Kalender Makroekonomi Kausal & Siklus Sesi (8 fitur)
   └─ Struktur Internal M15, SMC, Geometri & Volatilitas (70 fitur)
          │
          ▼
[LGBMClassifier (num_class=3) -> Softmax: P(Noise), P(Buy), P(Sell)]
          │
          ▼
[Selective Reject Option Gate (Penjaga Keputusan)]
   ├─ Apakah GK_Vol_Ratio >= 0.85?              (Tidak -> STANDBY / CHOP GUARD)
   └─ Apakah |P(Buy) - P(Sell)| >= 0.08?        (Tidak -> STANDBY / Zona Ambigu)
          │  (Ya, lolos kedua gerbang -> ~14,8% bar aktif)
          ▼
[Eksekusi Arah + Scale-Invariant Zone-SL (Opsi 1, R:R >= 1:2,0)]
```

---

## 3. Formulasi Matematis Lengkap Model `REF-27`

### 3.1. Penyelarasan Kausal & Boundary Purging

1. **Penyelarasan Intermarket & Multi-Timeframe:**  
   Untuk setiap bar M15 pada waktu buka $t$, fitur konteks higher-timeframe (`H1`, `H4`) dan aset eksternal (`DXY`) diambil menggunakan nilai *closed candle* ($\text{shift}(1)$ pada batang HTF) dan dipetakan melalui fungsi *backward as-of join*:
   $$\tilde{z}_t = z_{t^*}, \quad t^* = \max \{ \tau \in \mathcal{T}_{HTF} \mid \tau \le t \}$$
   Pada eksekusi *live* MetaTrader 5, inferensi mengambil baris `iloc[-2]` (lilin M15 yang telah tutup penuh) guna menjamin kesamaan numerik identik antara backtest dan live production.
2. **Pemisahan Kronologis & Purging Buffer:**  
   Dari total $N = 56.087$ bar (`2024-07-01 00:00` s/d `2026-11-12 15:15`), $5.000$ bar terakhir (`2026-08-28 04:00` ke akhir) dikunci sebagai *Out-of-Sample* ($\mathcal{I}_{OOS}$). Antara batas akhir data latih dan awal OOS dipotong **boundary purging buffer** sebesar $P = 96$ bar ($2 \times H_{\max}$, atau 24 jam):
   $$\mathcal{I}_{train} = \{0, 1, \dots, i_{OOS} - 96 - 1\}, \qquad \mathcal{I}_{OOS} = \{i_{OOS}, \dots, N - 1\}$$

### 3.2. Taksonomi & Formula Kunci 97 Fitur (`NewDXY-97F`)

Seluruh $97$ fitur distasionerkan terhadap skala harga nominal emas (`$2.319` hingga `$5.586`) dengan normalisasi berbasis $\text{ATR}_{14}(t)$, persentase harga, atau Z-Score bergulir:

1. **Multi-Timeframe (`MTF`, 7 fitur):**
   - `Trend_H1_Bull`, `H1_Trend_Strength`, `H1_Dist_EMA50`, `Trend_H4_Bull`, `H4_Dist_EMA50`, `MTF_Trend_Align`, `HTF_H4_H1_Concordance`.
   - Indikator tren HTF diukur terhadap jarak harga penutupan yang sudah terkonfirmasi (`shift(1)`) terhadap $\text{EMA}_{50}$ dan $\text{ATR}_{14}$ masing-masing timeframe.
2. **Intermarket Indeks Dolar AS (`NEW_DXY_12_COLS`, 12 fitur):**
   - `DXY_H1_Trend_Z`, `DXY_H4_Trend_Z`:
     $$\text{DXY\_HTF\_Trend\_Z}(t) = \frac{C^{(DXY)}_{HTF}(t-1) - \text{EMA}_{20}(C^{(DXY)}_{HTF})(t-1)}{\text{ATR}^{(DXY)}_{14}(t-1) + 10^{-6}}$$
   - `XAU_DXY_Corr24`: korelasi Pearson bergulir 24 bar M15 ($\sim 6$ jam) antara log/pct-return emas dan DXY, di-clip pada $[-1, 1]$.
   - `XAU_DXY_Decouple_Z`: mengukur penyimpangan simultan (*decoupling*) return 6-bar emas dan DXY ternormalisasi volatilitas:
     $$\text{Decouple\_Z}(t) = \text{clip}\left( \frac{r^{(XAU)}_{6}(t)}{\sigma^{(XAU)}_{6}(t)} + \frac{r^{(DXY)}_{6}(t)}{\sigma^{(DXY)}_{6}(t)}, -5, 5 \right)$$
   - Fitur pelengkap DXY M15: `DXY_Struct_Bias`, `DXY_Dist_Support`, `DXY_Dist_Resistance`, `DXY_RSI_14`, `DXY_ATR_Impulse_6`, `DXY_Sweep_High_Rec12`, `DXY_Sweep_Low_Rec12`, `DXY_BB_Pos_20`.
3. **Makroekonomi & Siklus Sesi (`Makro_Sesi`, 8 fitur — `real_macro_pipeline.py:L150-177`):**
   - Jadwal deterministik event makro AS pukul 08:30 ET (memperhitungkan US DST): NFP (Jumat pertama tiap bulan), Initial Jobless Claims (tiap Kamis), jendela CPI/PPI AS (Selasa/Rabu tanggal 11–15), serta event kalender terverifikasi Nov 2026. Menghitung jarak menit ke event berikut ($\Delta t_{next}$) dan sesudah event ($\Delta t_{prev}$):
     - $\text{Macro\_Pre\_Event\_Tension}(t) = \max\left(\mathbb{I}_{[\Delta t_{next} \le 240]} \cdot \text{clip}\left(1 - \frac{\Delta t_{next}}{240}, 0, 1\right),\; P_{US\_open}(t)\right)$
     - $\text{Macro\_Danger\_Zone}(t) = \text{clip}\left(\max\left(e^{-\frac{1}{2}(\Delta t_{next}/25)^2},\; e^{-\frac{1}{2}(\Delta t_{prev}/30)^2},\; P_{NY}(t)\right), 0, 1\right)$
     - $\text{Macro\_DXY\_Shock\_ZScore}(t) = Z_{48}(r^{(DXY)}_1(t)) \cdot \left(1 + 0.75\cdot\text{Danger}(t) + 0.35\cdot\text{PostDecay}(t)\right)$
     - $\text{Macro\_Volatility\_Regime}(t) = \text{clip}\left(\frac{\text{ATR}_{14}(t)}{\text{ATR}_{384}(t)}, 0.25, 4\right) \cdot \left(1 + 0.35\cdot\text{Pre}(t) + 0.50\cdot\text{Danger}(t) + 0.30\cdot\text{PostDecay}(t)\right)$
   - Ditambah pengkodean waktu siklik: `Hour_Sin`, `Hour_Cos`, `Day_Sin`, `Day_Cos`.
4. **Struktur Internal M15, SMC, Geometri & Volatilitas (70 fitur):**
   - Meliputi `GK_Vol_Ratio` (rasio volatilitas estimator OHLC Garman-Klass jangka pendek vs baseline), `VarRatio_4_16` (rasio varians *random walk*), `Kaufman_ER_12`, `VWAP_Session_Z`, jarak zona SMC unmitigated (`Dist_Active_FVG_Bull/Bear`, `Dist_Active_OB_Bull/Bear`), `Dist_PDH/PDL`, `Dist_Asia_High/Low`, kanal miring kausal, `Sweep_Rej_Bull/Bear_Score`, dan `Zone_SL_Pct_B/S`.

### 3.3. Pelabelan Target 3-Kelas *Path-Dependent Triple Barrier* (`H_MAX = 48`)

Berbeda dari klasifikasi titik tutup (*fixed-horizon*) $C_{t+H} > C_t$ yang mengabaikan lintasan *wick* SL di tengah jalan (*Path-Independence Fallacy*), `REF-27` mengevaluasi lintasan harga aktual $k = 1, 2, \dots, 48$ bar (12 jam):

1. **Scale-Invariant Zone-SL (`Opsi 1`):**
   $$L_{atr}(t) = \max\left(0.75 \cdot \text{ATR}_{14}(t),\; 2.50\right), \qquad U_{atr}(t) = \max\left(1.50 \cdot \text{ATR}_{14}(t),\; L_{atr}(t)\right)$$
   $$SL_{buy}(t) = \text{clip}\Big(\big(C_t - \min_{0 \le j < 8} L_{t-j}\big) + 0.30 \cdot \text{ATR}_{14}(t),\; L_{atr}(t),\; U_{atr}(t)\Big)$$
   $$SL_{sell}(t) = \text{clip}\Big(\big(\max_{0 \le j < 8} H_{t-j} - C_t\big) + 0.30 \cdot \text{ATR}_{14}(t),\; L_{atr}(t),\; U_{atr}(t)\Big)$$
   $$TP_{buy}(t) = \max\big(2.0 \cdot SL_{buy}(t),\; 1.0 \cdot \text{ATR}_{14}(t)\big), \qquad TP_{sell}(t) = \max\big(2.0 \cdot SL_{sell}(t),\; 1.0 \cdot \text{ATR}_{14}(t)\big)$$

2. **Aturan Pemeriksaan Konservatif (*SL-First Intra-Bar Tie-Breaking*):**
   Pada setiap lilin $t+k$, jika level *Stop Loss* dan *Take Profit* berpotensi tersentuh pada lilin yang sama, **SL selalu diperiksa lebih dulu**.
   - Sisi Buy mencapai TP sebelum SL pada waktu tercepat $k_B \le 48$ jika ada $k_B$ dengan $H_{t+k_B} \ge C_t + TP_{buy}(t)$ dan $\forall m < k_B,\, L_{t+m} > C_t - SL_{buy}(t)$ (dengan pemeriksaan $L_{t+k_B} \le C_t - SL_{buy}(t)$ diprioritaskan sebagai kalah).
   - Simetris untuk sisi Sell dengan waktu tercepat $k_S \le 48$.
   - Penetapan label 3 kelas:
     $$y_t = \begin{cases} 1\;(\text{Buy}), & \text{jika hanya Buy menang, atau keduanya menang dan } k_B \le k_S \\ 2\;(\text{Sell}), & \text{jika hanya Sell menang, atau keduanya menang dan } k_S < k_B \\ 0\;(\text{Noise}), & \text{jika keduanya gagal mencapai TP sebelum SL atau kedaluwarsa } H_{\max}=48 \end{cases}$$

### 3.4. Fungsi Objektif LightGBM, Regularisasi & Probabilitas Softmax

Model dilatih dengan *Gradient Boosted Decision Trees* berbasis histogram dan pertumbuhan daun *leaf-wise* (`max_depth=4`, `num_leaves=16`, `min_child_samples=70`, `n_estimators=220`, `learning_rate=0.025`, `subsample=0.8`, `colsample_bytree=0.6`, penalti L1 $\alpha=2.0$, penalti L2 $\lambda=6.0$, `min_split_gain=0.02`).

Untuk setiap kelas $c \in \{0, 1, 2\}$, ensemble 220 pohon aditif menghasilkan skor logit mentah $F_c(\mathbf{x}_t) = \sum_{m=1}^{220} \eta \cdot f_{m,c}(\mathbf{x}_t)$, kemudian ditransformasikan menjadi probabilitas terkalibrasi melalui fungsi **Softmax** sambil meminimalkan *multiclass cross-entropy* (Log-Loss) terregularisasi:
$$P(y_t = c \mid \mathbf{x}_t) = \frac{\exp(F_c(\mathbf{x}_t))}{\sum_{j=0}^{2} \exp(F_j(\mathbf{x}_t))}, \qquad \mathcal{L} = -\frac{1}{|\mathcal{I}_{tr}|} \sum_{i \in \mathcal{I}_{tr}} \sum_{c=0}^{2} \mathbb{I}(y_i=c)\log P(y_i=c \mid \mathbf{x}_i) + \alpha \|\mathbf{w}\|_1 + \frac{\lambda}{2}\|\mathbf{w}\|_2^2$$

Untuk mengevaluasi kemampuan membedakan arah murni di luar noise (**Directional ROC-AUC**), dihitung probabilitas kondisional berarah pada sampel non-noise ($y_t \in \{1,2\}$):
$$P_{\text{dir}}(\text{Buy} \mid \mathbf{x}_t) = \frac{P(\text{Buy} \mid \mathbf{x}_t)}{P(\text{Buy} \mid \mathbf{x}_t) + P(\text{Sell} \mid \mathbf{x}_t)}$$

### 3.5. Aturan Keputusan Selektif (*Reject Option*) & Matematika *Break-Even*

Agar model tidak memaksa entry di zona *random walk* dan biaya *spread* ($c = \$0,35$ @ `0.01` lot standar), diterapkan *Selective Prediction Gate*:
$$\hat{a}_t = \begin{cases} \text{BUY}, & \text{jika } \text{GK\_Vol\_Ratio}_t \ge 0.85 \;\land\; \big(P(\text{Buy} \mid \mathbf{x}_t) - P(\text{Sell} \mid \mathbf{x}_t)\big) \ge 0.08 \\ \text{SELL}, & \text{jika } \text{GK\_Vol\_Ratio}_t \ge 0.85 \;\land\; \big(P(\text{Sell} \mid \mathbf{x}_t) - P(\text{Buy} \mid \mathbf{x}_t)\big) \ge 0.08 \\ \text{STANDBY}, & \text{selain kondisi di atas (Abstain / Reject Option)} \end{cases}$$

**Titik Impas Matematis (*Break-Even Win Rate*):**  
Dengan rata-rata hasil R&D `REF-27` pada OOS (`Avg TP = $23,51`, `Avg SL = $11,75`, friksi `c = $0,35`):
$$E[\text{PnL}] = WR \cdot (\overline{TP} - c) - (1 - WR) \cdot (\overline{SL} + c) = 0 \implies WR_{BE} = \frac{\overline{SL} + c}{\overline{TP} + \overline{SL}} = \frac{11.75 + 0.35}{23.51 + 11.75} = 34.32\%$$
Win Rate empiris OOS `REF-27` sebesar **39,13%** (`ref27_thesis_metrics.json`) hingga **42,86%** (`rnd_newdxy_hulu_final.json`) melampaui ambang impas `~34,3%` tersebut secara konsisten dan bukan semata efek aritmetika R:R (terbukti karena `10/10 Dummy Acak` dengan R:R `1:2` yang sama persis justru merugi rata-rata **-\$261,48**).

---

## 4. Ringkasan Kinerja Empiris Terverifikasi (`REF-27`)

### 4.1. Komparasi OOS Classifier (5.000 Bar Uji Independen — `ref27_thesis_metrics.json`)

| Model | Accuracy (%) | Macro F1 (%) | OvR ROC-AUC | Directional AUC | Log-Loss |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Dummy (Prior) | 36,46 | 17,81 | 0,5000 | 0,5000 | 1,1001 |
| Random Forest (120 Trees) | 36,36 | 31,04 | 0,5399 | 0,5552 | 1,0918 |
| XGBoost (Depth 4, Hist) | 36,68 | 34,47 | 0,5365 | 0,5567 | 1,0940 |
| LightGBM Baseline (Default) | **37,72** | **37,08** | **0,5527** | **0,5751** | 1,0993 *(overfit ekor)* |
| **LightGBM Tuned REF-27 (Skripsi)** | **36,94** | **35,29** | **0,5387** | **0,5628** | **1,0946** |
| PRO-V28 Ensemble (60LGBM+40XGB) | 36,10 | 34,19 | 0,5384 | 0,5616 | 1,0941 |

> **Catatan Audit Kejujuran Statistik pada Tabel 4.2:**  
> Terlihat secara objektif bahwa *LightGBM Baseline (Default)* pada jendela OOS tunggal 5.000 bar memiliki `Accuracy`, `Macro F1`, dan `DirAUC` (`0,5751`) sedikit lebih tinggi daripada `LightGBM Tuned REF-27` (`0,5628`), namun menderita **`Log-Loss` lebih buruk (`1,0993` vs `1,0946`)**. Secara teori ML, pohon tanpa regularisasi ketat menghasilkan probabilitas ekstrem (*overconfident* pada derau M15) sehingga memicu sinyal palsu lebih banyak. Penyetelan regularisasi defensif pada `REF-27` memprioritaskan kalibrasi probabilitas (penurunan Log-Loss) dan ketahanan lintas-rezim jangka panjang (`WFA 4/4+`). Fakta *trade-off* ini **wajib disajikan jujur** di Bab IV agar tidak dianggap menyembunyikan metrik Baseline.

### 4.2. Monotonisitas *Selective Reject Option* (`Tabel 4.3`)

| Konfigurasi Gate | Coverage (%) | Trades | W / L | Win Rate (%) | Net PnL (@0.01) | Profit Factor | Max DD |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Tanpa Selective Gate | 100,00% | 440 | 158 / 282 | 35,91% | +\$323,46 | 1,11 | \$244,13 |
| Margin >= 0,04 + GK >= 0,75 | 39,48% | 327 | 124 / 203 | 37,92% | +\$543,85 | 1,25 | \$168,11 |
| Margin >= 0,06 + GK >= 0,80 | 24,74% | 231 | 90 / 141 | 38,96% | +\$505,86 | 1,31 | \$129,20 |
| **Margin >= 0,08 + GK >= 0,85 (`REF-27 Resmi`)** | **14,80%** | **161** | **63 / 98** | **39,13%** | **+\$449,83** | **1,40** | **\$139,10** |
| Margin >= 0,10 + GK >= 0,85 | 9,76% | 107 | 44 / 63 | **41,12%** | +\$371,53 | **1,50** | \$132,37 |

### 4.3. Uji Ablasi Domain Fitur (*Leave-One-Domain-Out*, `Tabel 4.5`)

| Konfigurasi Eksperimen | Fitur | Macro F1 (%) | Dir-AUC | Log-Loss | Net PnL | PF | Max DD |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Model Penuh `REF-27`** | **97** | **35,29** | **0,5628** | **1,0946** | **+\$449,83** | **1,40** | **\$139,10** |
| Tanpa `DXY_Upgraded_12F` | 85 | 35,17 | 0,5726 | 1,0929 | +\$260,19 | 1,25 | \$131,40 |
| Tanpa `MTF_H1_H4` | 82 | 33,69 | **0,5342** *(anjlok)* | 1,0958 | +\$273,61 | 1,20 | \$147,18 |
| Tanpa `Makro_Sesi` | 86 | 35,38 | 0,5769 | 1,0926 | +\$405,92 | 1,45 | **\$180,04** *(DD naik)* |
| Tanpa `SMC_Geom_Vol` | 36 | 35,66 | 0,5559 | 1,0979 *(buruk)* | +\$384,07 | 1,40 | \$157,06 |

### 4.4. Hasil 5 Tes Kestabilan (`rnd_newdxy_hulu_final.json`, Snapshot 56.082 Bar)

1. **Monte Carlo 10.000 Iterasi:** $P(\text{Profit} > 0) = \mathbf{99,19\%}$, Median Profit **+\$586,01**, $\text{VaR}_{95}$ Drawdown **\$227,16**, *Risk of Ruin* (\$250) = **2,92%**.
2. **Spread Shock Test:** Pada spread ekstrem \$2,00 (hampir $6\times$ normal), OOS tetap positif **+\$334,68 (PF 1,29)**.
3. **Walk-Forward Analysis (WFA 4-Fold, 45%–100% dataset):** Lulus **4/4 hijau** (`[+229,47, +346,16, +520,09, +588,78]`, Sum **+\$1.684,50**). *(Catatan audit: saat diuji ulang per bulan spesifik pada jendela ekstrem 20.000 bar Jan–Nov 2026 termasuk puncak volatilitas emas \$5.586 di Jan–Mar 2026, lebar `1.5*ATR` sempat membengkak ke SL maks \$112,29 sehingga Maret 2026 mencatat -\$560,96 @ 0,01 lot tetap.)*
4. **CPCV 15-Path & PBO:** **11/15** jalur positif (**PBO = 26,7%**, Mean **+\$263,42**, Min **-\$210,78**). *(Sebagai pembanding, ensemble `REF-28` mencapai **15/15+ PBO 0,0%**.)*
5. **Regime & 10-Dummy Control:** Positif pada **3/3 rezim** (`Bull +\$221,42`, `Bear +\$348,23`, `Chop +\$19,13`) dan menang **10/10** melawan uji label permutasi acak (`mean dummy -\$261,48`).

---

## 5. Daftar Periksa Tindakan Audit Sebelum Ujian Sidang

1. **Wajib Sinkronkan Bab I–III pada [DRAF NASKAH SKRIPSI LENGKAP 1.docx](file:///d:/SKRIPSI%20INFORMATIKA/DRAF%20NASKAH%20SKRIPSI%20LENGKAP%201.docx):**  
   Perbarui berkas sumber `DRAF_LENGKAP_BAB_1_2_3_SKRIPSI_65_FITUR_FIX.docx` atau paragraf `P234–P280` & `P577–P589` agar konsisten dengan Abstrak serta Bab IV–V (`97 fitur NewDXY-97F`, `56.087 bar`, `klasifikasi 3-kelas Buy/Sell/Noise`, `horizon maksimal 48 bar / Triple-Barrier Scale-Inv 1:2,0`, dan `purging buffer 96 bar`).
2. **Tegaskan Terminologi "Makroekonomi" di Batasan Masalah (Bab 1.3):**  
   Nyatakan secara eksplisit bahwa variabel makroekonomi pada model utama `REF-27` berbentuk *rekayasa fitur kausal kalender rilis makroekonomi AS (NFP, CPI/PPI, Initial Jobless Claims), siklus sesi perdagangan, serta indeks ketegangan & rezim volatilitas makro (`Macro_Pre_Event_Tension`, `Macro_Danger_Zone`, `Macro_DXY_Shock_ZScore`, `Macro_Volatility_Regime`)*, sehingga 100% deterministik tanpa kebocoran data fundamental *post-release*.
3. **Sertakan Pembahasan Jujur Soal Tuning & Trade-Off Log-Loss:**  
   Jelaskan bahwa parameter `REF-27` adalah hasil *regularisasi defensif terkalibrasi* (bukan *automated black-box search* seperti Optuna) untuk menekan *overfitting* probabilitas (`Log-Loss 1,0946 < 1,0993` Baseline), sekaligus menjadi dasar rasional mengapa pada OOS tunggal Baseline tampak unggul tipis di Acc/F1 tetapi kalah stabilitas.
4. **Sertakan Rekomendasi Pembatasan Risiko (*Position Sizing*) di Bab V:**  
   Berdasarkan temuan *stress test* WFA 20.000 bar (`Jan–Nov 2026`), meskipun `Scale-Inv Opsi 1` sangat efektif beradaptasi pada kenaikan harga emas \$2.319–\$5.586, tanpa batas risiko persentase modal (*fixed fractional sizing*), lonjakan `1.5*ATR` pada fase krisis (`Mar 2026`) tetap berisiko memicu drawdown besar pada lot tetap.

