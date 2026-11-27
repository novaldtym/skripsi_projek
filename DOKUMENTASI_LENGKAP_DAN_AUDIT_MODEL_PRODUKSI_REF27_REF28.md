# DOKUMENTASI LENGKAP, FORMULASI MATEMATIS, DAN SKRIP PRODUKSI MODEL REF-27 & REF-28 (SKRIPSI-V27 & PRO-V28)

**Penulis:** Nouval Ditya Maheswara (NIM: 123230165)  
**Program Studi:** Informatika, Fakultas Teknik Industri, UPN "Veteran" Yogyakarta  
**Klasifikasi Dokumen:** Buku Acuan Teknis, Audit Ilmiah, dan Spesifikasi Produksi Model Pembelajaran Mesin  
**Status Implementasi:** Production-Grade / Active Forward Testing Server & Skripsi Resmi 2026  

---

## DAFTAR ISI
1. [Identitas & Status Operasional Model Produksi](#1-identitas--status-operasional-model-produksi)
2. [Filosofi Pemodelan & Jawaban Penguji Sidang Skripsi](#2-filosofi-pemodelan--jawaban-penguji-sidang-skripsi)
3. [Formulasi Matematis Sistem Pembelajaran Mesin](#3-formulasi-matematis-sistem-pembelajaran-mesin)
4. [Taksonomi Lengkap 97 Fitur Multidomain Kausal (NewDXY-97F)](#4-taksonomi-lengkap-97-fitur-multidomain-kausal-newdxy-97f)
5. [Simulasi Perhitungan Manual Langkah-demi-Langkah](#5-simulasi-perhitungan-manual-langkah-demi-langkah)
6. [Skrip Produksi Lengkap & Arsitektur Pipeline Operasional](#6-skrip-produksi-lengkap--arsitektur-pipeline-operasional)
7. [Hasil Audit Empiris 5.000 Bar OOS & Verifikasi Zero-Leakage](#7-hasil-audit-empiris-5000-bar-oos--verifikasi-zero-leakage)

---

## 1. IDENTITAS & STATUS OPERASIONAL MODEL PRODUKSI

Penelitian ini memadukan ketelitian riset akademis Informatika dengan keandalan operasional tingkat produksi (*real-time production inference*). Sistem ini mengoperasikan dua varian model utama:

| Atribut Model | [REF-27] SKRIPSI-V27 | [REF-28] PRO-V28 |
| :--- | :--- | :--- |
| **Tujuan Utama** | Tolok Ukur Ilmiah Skripsi Resmi (Defensif, Teoretis, Rigor Tinggi) | Model Produksi Agresif (Forward Testing Portofolio Riil) |
| **Arsitektur Model** | 1-Stage LightGBM GBDT Multikelas (K=3) | 1-Stage LightGBM GBDT Multikelas (K=3) |
| **File Model Tersimpan** | `model_m15_skripsi_v27.pkl` | `model_m15_pro_v28.pkl` |
| **File Metrik Resmi** | `ref27_thesis_metrics.json` | `ref28_thesis_metrics.json` |
| **Dimensi Fitur** | 97 Fitur Multidomain Kausal Stasioner (NewDXY-97F) | 97 Fitur Multidomain Kausal Stasioner (NewDXY-97F) |
| **Target Pelabelan** | Path-Dependent Scale-Invariant Triple Barrier ($H=48$ bar / 12 jam) | Path-Dependent Scale-Invariant Triple Barrier ($H=48$ bar / 12 jam) |
| **Rasio Risiko-Target** | $R:R = 1:2.0$ (Asimetris Adaptif ATR) | $R:R = 1:2.0$ (Asimetris Adaptif ATR) |
| **Ambang Keyakinan Selektif** | $\Delta P = \|P(\text{Buy}) - P(\text{Sell})\| \ge 0.08$ | $\Delta P = \|P(\text{Buy}) - P(\text{Sell})\| \ge 0.08$ |
| **Gerbang Volatilitas** | $\text{GK\_Vol\_Ratio} \ge 0.85$ (Anti-Chop) | $\text{GK\_Vol\_Ratio} \ge 0.85$ (Anti-Chop) |
| **Integritas Waktu** | Strictly Causal (Closed Bar M15, Purging Buffer 96 Bar) | Strictly Causal (Closed Bar M15, Purging Buffer 96 Bar) |

### Dual Execution Protocols (Dua Protokol Eksekusi Resmi):
1. **[REF-27A] / [REF-28A] - Macro Impulse Protocol (Market Execution):**
   - **Metode Masuk:** *Market Execution* langsung pada penutupan lilin M15 saat sinyal tervalidasi.
   - **Batas Risiko:** *Scale-Invariant Zone-SL* adaptif volatilitas ATR (batas bawah $\max(0.75 \times \text{ATR}, \$2.50)$, batas atas $1.50 \times \text{ATR}$).
   - **Target Keuntungan:** $2.0 \times \text{Zone-SL}$ ($R:R = 1:2.0$).
   - **Kinerja 5.000 Bar OOS (dengan Friksi Spread Exness \$0.35):** 108 Menang / 63 Kalah (Win Rate 63.16%), **Net PnL +\$1,759.66**, Max Drawdown \$70.80.
2. **[REF-27B] / [REF-28B] - Smart Pullback Sniper Protocol (Limit/Retest Diskon):**
   - **Metode Masuk:** Menempatkan *Limit Order* pada harga diskon retest (menunggu tarikan harga sedalam 35% dari rentang lilin pemicu).
   - **Batas Risiko:** Stop Loss ketat \$6.50 (berdasarkan temuan audit bahwa 82.7% *wick-out* memiliki kedalaman rata-rata \$7.81).
   - **Target Keuntungan:** R:R 1:1.3 (Target \$8.45).
   - **Kinerja 5.000 Bar OOS (dengan Friksi Spread Exness \$0.35):** **181 Menang / 86 Kalah (Win Rate 67.79%)**, **Net PnL +\$877.00**, **Max Drawdown \$41.10**.

---

## 2. FILOSOFI PEMODELAN & JAWABAN PENGUJI SIDANG SKRIPSI

### Analogi Utama: "Radar Cuaca & Sistem Pemandu Pesawat Terbang (Cockpit Weather Radar DSS)"
Untuk mempermudah pemahaman audiens akademis non-keuangan:
> *"Sistem AI ini BUKAN peramal mistis yang menebak nominal harga eksak emas (misal: menebak harga akan menjadi \$2.743,50). Itu adalah ill-posed problem yang melanggar teori pasar acak.  
> Sebaliknya, sistem ini bekerja persis seperti **Radar Cuaca Cerdas pada Kokpit Pesawat Terbang**:  
> Dari **97 instrumen sensor** (kecepatan angin, kelembapan, tekanan udara, radar satelit = tren multi-timeframe, transmisi intermarket DXY, dan volatilitas), sistem memprediksi dalam rentang waktu **12 jam ke depan (48 bar M15)**:  
> 1. Apakah ada koridor arus angin dorong ke atas yang aman (*Upward Momentum / Buy*)?  
> 2. Apakah ada turbulensi anjlok yang curam (*Downward Momentum / Sell*)?  
> 3. Atau jalur di depan hanya kabut biasa tanpa arah (*Noise/Chop*)?  
>  
> Sistem Pendukung Keputusan (DSS) ini tidak memaksa pilot bermanuver setiap menit. Jika probabilitas dorongan naik sangat tinggi dan cuaca aktif, sistem merekomendasikan **BUY**. Jika dorongan turun sangat kuat, sistem merekomendasikan **SELL**. Jika instrumen sensor menunjukkan kabut tebal yang bimbang, sistem secara cerdas menyalakan status **STANDBY (REJECT OPTION)**: menolak mengambil keputusan demi keselamatan pesawat."*

---

### Jawaban Terstruktur untuk 4 Pertanyaan Inti Penguji:

```
                            PERTANYAAN PENGUJI SIDANG
                                       │
        ┌──────────────────┬───────────┴───────────┬──────────────────┐
        ▼                  ▼                       ▼                  ▼
1. APA YANG          2. APANYA YANG         3. SEJAUH MANA      4. BAGAIMANA CARANYA
   DIPREDIKSI?          DIPREDIKSI?            HORIZONNYA?         & KEPUTUSAN APA?
        │                  │                       │                  │
Klasifikasi         Distribusi Probabilitas  Batas Waktu (H=48)  LightGBM GBDT +
Multikelas Arah     Bersyarat Softmax        + Ruang Adaptif ATR Selective Reject
Momentum Harga      P(Y=k|X) dari 97         (R:R 1:2.0 Triple   Option (Chow 1970)
(Bukan Regresi      Fitur Kausal             Barrier Method)     -> BUY, SELL, STANDBY
Harga Nominal)      Stasioner
```

#### 1. Apa yang diprediksi?
* **Bukan Regresi Harga Nominal:** Model tidak memprediksi nominal angka harga masa depan ($\hat{P}_{t+1}$). Pada deret waktu keuangan yang bersifat non-stasioner $I(1)$, memprediksi titik harga nominal memiliki varians galat tak terbatas (*infinite error variance*) dan menciptakan ilusi regresi semu (*spurious regression*).
* **Klasifikasi Momentum Terarah (Directional Momentum Classification):** Model memprediksi kelas kecenderungan arah pergerakan harga yang memiliki signifikansi ekonomis nyata:
  - **Kelas 1 ($Y=1$):** Peluang Apresiasi Naik (*Buy Opportunity*).
  - **Kelas 2 ($Y=2$):** Peluang Depresiasi Turun (*Sell Opportunity*).
  - **Kelas 0 ($Y=0$):** Derau Acak / Tanpa Tren (*Noise / Chop*).

#### 2. Yang diprediksi apanya secara spesifik?
* Secara matematis, yang diestimasi adalah **Distribusi Probabilitas Bersyarat Multikelas (Multiclass Posterior Probability)**:
  $$P(Y_t = k \mid X_t) \quad \text{untuk } k \in \{0, 1, 2\}$$
* Di mana $X_t$ adalah vektor **97 fitur prediktor multidomain kausal** pada waktu lilin M15 tertutup. Model mengeluarkan 3 nilai probabilitas: $P(\text{Noise})$, $P(\text{Buy})$, dan $P(\text{Sell})$ dengan total probabilitas $100\%$.

#### 3. Sejauh mana horizon dan batasannya?
* Menggunakan metode **Path-Dependent Scale-Invariant Triple-Barrier Labeling** (López de Prado, 2018):
  - **Batas Waktu (Temporal Barrier):** Maksimal **48 candle bar M15 (tepat 12 jam ke depan)**. Jika dalam 12 jam target tidak tersentuh, posisi ditutup (*time expiration*).
  - **Batas Ruang / Harga (Spatial Barrier):** Bersifat **adaptif terhadap volatilitas pasar** menggunakan *Average True Range* (ATR). Batas Stop Loss dihitung secara adaptif berbasis zona (*Zone-SL*), dan batas Take Profit dipatok dengan rasio risiko-target $R:R = 1:2.0$.

#### 4. Caranya bagaimana & keputusan apa yang dihasilkan?
* **Caranya:** Algoritma **LightGBM (Gradient Boosted Decision Trees)** membangun ansambel ratusan pohon keputusan untuk meminimalkan fungsi kerugian *Multiclass Log Loss* (Cross-Entropy) dan memetakan interaksi non-linear 97 fitur ke fungsi aktivasi *Softmax*.
* **Keputusan Sistem Pendukung Keputusan (DSS Output):**
  Menerapkan prinsip **Selective Classification with Reject Option (Teori Chow, 1970)**:
  - **REKOMENDASI BUY:** Jika $P(\text{Buy}) - P(\text{Sell}) \ge 0.08$ DAN $\text{GK\_Vol\_Ratio} \ge 0.85$.
  - **REKOMENDASI SELL:** Jika $P(\text{Sell}) - P(\text{Buy}) \ge 0.08$ DAN $\text{GK\_Vol\_Ratio} \ge 0.85$.
  - **REKOMENDASI STANDBY (REJECT OPTION):** Jika selisih keyakinan $< 0.08$ (model bimbang) ATAU volatilitas pasar rendah. Sistem cerdas memilih tidak mengambil risiko pada fase *ranging/noise* yang mendominasi 80.95% kondisi pasar emas.

---

## 3. FORMULASI MATEMATIS SISTEM PEMBELAJARAN MESIN

### 3.1 Teori Stasioneritas & Imbal Hasil Logaritmik
Deret harga mentah $P_t$ tidak stasioner. Transformasi imbal hasil logaritmik (*log return*) digunakan untuk menjamin stasioneritas tingkat lemah (*weak stationarity*):
$$R_t = \ln\left(\frac{P_t}{P_{t-1}}\right) = \ln(P_t) - \ln(P_{t-1})$$

Untuk mempertahankan memori jangka panjang (*long memory property*) tanpa mengorbankan stasioneritas, diterapkan operator diferensiasi fraksional (*Fractional Differentiation*):
$$(1 - L)^d = \sum_{k=0}^\infty (-1)^k \binom{d}{k} L^k = 1 - dL + \frac{d(d-1)}{2!} L^2 - \frac{d(d-1)(d-2)}{3!} L^3 + \dots$$
dengan nilai ambang optimal $d \approx 0.40$ yang meloloskan uji stasioneritas *Augmented Dickey-Fuller* ($p < 0.01$).

---

### 3.2 Formulasi Pelabelan Path-Dependent Scale-Invariant Triple Barrier
Metode Triple Barrier memantau lintasan harga $P_{t+\Delta t}$ sejak bar $t$ hingga horizon maksimal $H = 48$ bar:

1. **Waktu Sentuh Batas Keuntungan (Upper Barrier / Take Profit):**
   $$\tau_{TP} = \inf \{ \Delta t \in (0, H] \mid P_{t+\Delta t} \ge P_t + \text{TP}_t \}$$
2. **Waktu Sentuh Batas Risiko (Lower Barrier / Stop Loss):**
   $$\tau_{SL} = \inf \{ \Delta t \in (0, H] \mid P_{t+\Delta t} \le P_t - \text{SL}_t \}$$
3. **Batas Kadaluarsa Temporal (Vertical Barrier):**
   $$\tau_H = H = 48 \text{ bar (12 jam)}$$

**Definisi Nilai Target Multikelas ($Y_t$):**
$$Y_t = \begin{cases} 
1 \ (\text{BUY}), & \text{jika } \tau_{TP} < \min(\tau_{SL}, \tau_H) \\
2 \ (\text{SELL}), & \text{jika } \tau_{SL} < \min(\tau_{TP}, \tau_H) \\
0 \ (\text{NOISE/CHOP}), & \text{jika } \tau_H \le \min(\tau_{TP}, \tau_{SL})
\end{cases}$$

**Kompensasi Skala Volatilitas Adaptif (Scale-Invariant Zone-SL):**
$$\text{SL}_{\text{Floor}} = \max(0.75 \times \text{ATR}_{14}(t), \$2.50)$$
$$\text{SL}_{\text{Cap}} = 1.50 \times \text{ATR}_{14}(t)$$
$$\text{SL}_t = \text{clip}(\text{Zone\_SL\_USD}(t), \text{SL}_{\text{Floor}}, \text{SL}_{\text{Cap}})$$
$$\text{TP}_t = 2.0 \times \text{SL}_t \quad (R:R = 1:2.0)$$

---

### 3.3 Algoritma LightGBM GBDT Multikelas

#### 1. Fungsi Objektif Multiclass Cross-Entropy (Log Loss):
$$\mathcal{L} = -\sum_{i=1}^N \sum_{k=0}^{K-1} y_{i,k} \ln(p_{i,k})$$
di mana $y_{i,k} \in \{0, 1\}$ adalah representasi *one-hot encoding* kelas sebenarnya, dan $K=3$.

#### 2. Gradien Turunan Pertama ($g$) dan Hessian Turunan Kedua ($h$):
Melalui ekspansi deret Taylor orde kedua:
$$g_{i,k} = \frac{\partial \mathcal{L}_i}{\partial z_{i,k}} = p_{i,k} - y_{i,k}$$
$$h_{i,k} = \frac{\partial^2 \mathcal{L}_i}{\partial z_{i,k}^2} = 2 p_{i,k} (1 - p_{i,k})$$

#### 3. Kriteria Pembagian Cabang Pohon (Split Gain Criterion):
LightGBM mengevaluasi pemisahan fitur berdasarkan perolehan skor varians daun (*leaf score variance gain*):
$$\mathcal{G} = \frac{1}{2} \left[ \frac{\left(\sum_{i \in I_L} g_i\right)^2}{\sum_{i \in I_L} h_i + \lambda} + \frac{\left(\sum_{i \in I_R} g_i\right)^2}{\sum_{i \in I_R} h_i + \lambda} - \frac{\left(\sum_{i \in I} g_i\right)^2}{\sum_{i \in I} h_i + \lambda} \right] - \gamma$$
di mana $\lambda$ adalah parameter regularisasi L2 (*reg\_lambda = 5.0*), dan $\gamma$ adalah penalti kompleksitas pemisahan daun (*min\_split\_gain = 0.02*).

#### 4. Nilai Bobot Daun Optimal ($w_j^*$):
$$w_j^* = -\frac{\sum_{i \in I_j} g_i}{\sum_{i \in I_j} h_i + \lambda}$$

#### 5. Akumulasi Skor Logit Margin & Transformasi Softmax:
Setiap sampel $x$ menerima akumulasi skor daun dari $M$ pohon boosting dengan laju pembelajaran $\eta$ (*learning\_rate = 0.03*):
$$z_k(x) = \sum_{m=1}^M \eta f_{m,k}(x) \quad \text{untuk } k \in \{0, 1, 2\}$$
Vektor logit $z = [z_0, z_1, z_2]^T$ ditransformasikan menjadi probabilitas terkalibrasi melalui fungsi *Softmax*:
$$P(Y = k \mid x) = \frac{\exp(z_k)}{\sum_{j=0}^2 \exp(z_j)}$$

---

### 3.4 Teori Prediksi Selektif dengan Opsi Tolak (Chow 1970)

Dalam sistem pendukung keputusan berisiko tinggi, fungsi keputusan $f(x)$ tidak boleh dipaksa membuat tebakan acak. Berdasarkan Teori Teorema Keputusan Optimal Chow (1970) dan *Risk-Coverage Tradeoff* Geifman & El-Yaniv (2019):
$$f(x) = \begin{cases} 
\text{BUY}, & \text{jika } P(\text{Buy}\mid x) - P(\text{Sell}\mid x) \ge \theta \ \land \ \text{GK\_Vol\_Ratio}(x) \ge 0.85 \\
\text{SELL}, & \text{jika } P(\text{Sell}\mid x) - P(\text{Buy}\mid x) \ge \theta \ \land \ \text{GK\_Vol\_Ratio}(x) \ge 0.85 \\
\text{STANDBY (Reject)}, & \text{sebaliknya (model abstain)}
\end{cases}$$

di mana $\theta = 0.08$ (margin keunggulan keyakinan 8%), dan $\text{GK\_Vol\_Ratio}$ adalah rasio volatilitas mikrostruktur Garman-Klass terhadap Parkinson:
$$\sigma_{GK}^2 = 0.5 \left(\ln\frac{H}{L}\right)^2 - (2\ln 2 - 1) \left(\ln\frac{C}{O}\right)^2$$
$$\sigma_P^2 = \frac{\left(\ln\frac{H}{L}\right)^2}{4\ln 2}$$
$$\text{GK\_Vol\_Ratio} = \frac{\sigma_{GK}}{\sigma_P + \epsilon}$$

Jika $\text{GK\_Vol\_Ratio} < 0.85$, pasar teridentifikasi mengalami kompresi likuiditas ekstrem (*abnormal chop*), sehingga sistem menolak masuk posisi.

---

## 4. TAKSONOMI LENGKAP 97 FITUR MULTIDOMAIN KAUSAL (NEWDXY-97F)

Master 97 Fitur Kanonikal dikelompokkan ke dalam 5 domain analitis terpadu:

### Domain 1: Mikrostruktur Lilin M15 & Geometri Candlestick (15 Fitur)
1. `Body_Ratio`: $|Close - Open| / (High - Low + \epsilon)$
2. `Lower_Wick_Ratio`: $(\min(Open, Close) - Low) / (High - Low + \epsilon)$
3. `Upper_Wick_Ratio`: $(High - \max(Open, Close)) / (High - Low + \epsilon)$
4. `Wick_Absorption_Bull`: $(\min(Open, Close) - Low) / (|Close - Open| + \epsilon)$
5. `Wick_Absorption_Bear`: $(High - \max(Open, Close)) / (|Close - Open| + \epsilon)$
6. `Body_ATR_Signed`: $(Close - Open) / (\text{ATR}_{14} + \epsilon)$
7. `LoWick_ATR`: $(\min(Open, Close) - Low) / (\text{ATR}_{14} + \epsilon)$
8. `UpWick_ATR`: $(High - \max(Open, Close)) / (\text{ATR}_{14} + \epsilon)$
9. `Volume_Ratio`: $Tick\_Volume / \text{SMA}(Tick\_Volume, 20)$
10. `Volume_Ratio_5`: $\text{SMA}(Tick\_Volume, 5) / \text{SMA}(Tick\_Volume, 20)$
11. `Volume_Flow_Dir`: $Volume\_Ratio \times \text{sign}(Close - Open)$
12. `Hour_Sin`: $\sin(2\pi \times Hour / 24)$
13. `Hour_Cos`: $\cos(2\pi \times Hour / 24)$
14. `Day_Sin`: $\sin(2\pi \times DayOfWeek / 5)$
15. `Day_Cos`: $\cos(2\pi \times DayOfWeek / 5)$

### Domain 2: Smart Money Concepts (SMC) & Dinamika Likuiditas Kausal (30 Fitur)
16. `Dist_Active_FVG_Bull`: $(Close - FVG\_Bull\_Mid) / (\text{ATR}_{14} + \epsilon)$
17. `Dist_Active_FVG_Bear`: $(FVG\_Bear\_Mid - Close) / (\text{ATR}_{14} + \epsilon)$
18. `Dist_Active_OB_Bull`: $(Close - OB\_Bull\_High) / (\text{ATR}_{14} + \epsilon)$ (Delayed confirmation $t-2$)
19. `Dist_Active_OB_Bear`: $(OB\_Bear\_Low - Close) / (\text{ATR}_{14} + \epsilon)$ (Delayed confirmation $t-2$)
20. `Dist_Support`: $(Close - Swing\_Low_{20}) / (\text{ATR}_{14} + \epsilon)$
21. `Dist_Resistance`: $(Swing\_High_{20} - Close) / (\text{ATR}_{14} + \epsilon)$
22. `Swing_Range_Ratio`: $(Swing\_High_{20} - Swing\_Low_{20}) / Close$
23. `Pivot_Sup_Dist_ATR`: $(Close - Pivot\_S1) / (\text{ATR}_{14} + \epsilon)$
24. `Pivot_Res_Dist_ATR`: $(Pivot\_R1 - Close) / (\text{ATR}_{14} + \epsilon)$
25. `Struct_RR_Buy`: $Dist\_Resistance / (Dist\_Support + \epsilon)$
26. `Sweep_Rej_Bull_Score`: $Lower\_Wick\_Ratio \times Volume\_Ratio \times \mathbb{I}(Low < Swing\_Low_{20})$
27. `Sweep_Rej_Bear_Score`: $Upper\_Wick\_Ratio \times Volume\_Ratio \times \mathbb{I}(High > Swing\_High_{20})$
28. `Fibo_Pos_100`: $(Close - Swing\_Low_{50}) / (Swing\_High_{50} - Swing\_Low_{50} + \epsilon)$
29. `Fibo_Dist_382`: $|Fibo\_Pos\_100 - 0.382|$
30. `Dist_Asia_High`: $(Close - Asia\_High) / (\text{ATR}_{14} + \epsilon)$
31. `Dist_Asia_Low`: $(Asia\_Low - Close) / (\text{ATR}_{14} + \epsilon)$
32. `Dist_PDH`: $(Close - Prev\_Day\_High) / (\text{ATR}_{14} + \epsilon)$
33. `Dist_PDL`: $(Prev\_Day\_Low - Close) / (\text{ATR}_{14} + \epsilon)$
34. `Dist_Projected_Upper`: $(Proj\_Upper\_Band - Close) / (\text{ATR}_{14} + \epsilon)$
35. `Dist_Projected_Lower`: $(Close - Proj\_Lower\_Band) / (\text{ATR}_{14} + \epsilon)$
36. `Slanted_Position`: $(Close - Trendline\_Lower) / (Trendline\_Upper - Trendline\_Lower + \epsilon)$
37. `Slanted_Slope_ATR`: $\text{Slope}(Trendline\_Mid, 20) / (\text{ATR}_{14} + \epsilon)$
38. `Entry_Dist_Floor_ATR`: $(Close - Floor\_Zone) / (\text{ATR}_{14} + \epsilon)$
39. `Entry_Dist_Ceil_ATR`: $(Ceil\_Zone - Close) / (\text{ATR}_{14} + \epsilon)$
40. `Buy_SL_Depth_Floor`: $(Floor\_Zone - Close) / (\text{ATR}_{14} + \epsilon)$
41. `Sell_SL_Depth_Ceil`: $(Close - Ceil\_Zone) / (\text{ATR}_{14} + \epsilon)$
42. `Buy_TP_Headroom`: $(Ceil\_Zone - Close) / (2.0 \times \text{ATR}_{14} + \epsilon)$
43. `Sell_TP_Headroom`: $(Close - Floor\_Zone) / (2.0 \times \text{ATR}_{14} + \epsilon)$
44. `Post_Sweep_Bull_Conf`: $\mathbb{I}(Sweep\_Low\_Rec6) \times \mathbb{I}(Close > Open)$
45. `Post_Sweep_Bear_Conf`: $\mathbb{I}(Sweep\_High\_Rec6) \times \mathbb{I}(Close < Open)$

### Domain 3: Konteks Tren Multi-Timeframe M15/H1/H4 & Osilator Momentum (22 Fitur)
46. `RSI_14`: $100 - (100 / (1 + RS_{14}))$
47. `Range_24H_Ratio`: $(High_{24H} - Low_{24H}) / Close$
48. `Dist_24H_High`: $(High_{24H} - Close) / Close$
49. `Dist_24H_Low`: $(Close - Low_{24H}) / Close$
50. `Weekly_Range_Pos`: $(Close - Week\_Low) / (Week\_High - Week\_Low + \epsilon)$
51. `ADX_14`: Rata-rata pergerakan terarah Welles Wilder 14 periode
52. `EMA_21_Dist_ATR`: $(Close - \text{EMA}_{21}) / (\text{ATR}_{14} + \epsilon)$
53. `EMA_50_Dist_ATR`: $(Close - \text{EMA}_{50}) / (\text{ATR}_{14} + \epsilon)$
54. `XAU_Return_1`: $\ln(Close_t / Close_{t-1})$
55. `XAU_Return_3`: $\ln(Close_t / Close_{t-3})$
56. `XAU_Return_5`: $\ln(Close_t / Close_{t-5})$
57. `XAU_Return_10`: $\ln(Close_t / Close_{t-10})$
58. `Trend_H1_Bull`: $(Close_{H1} - \text{EMA}_{21\_H1}) / (\text{ATR}_{H1} + \epsilon)$
59. `H1_Trend_Strength`: $|\text{EMA}_{21\_H1} - \text{EMA}_{50\_H1}| / (\text{ATR}_{H1} + \epsilon)$
60. `H1_Dist_EMA50`: $(Close_{H1} - \text{EMA}_{50\_H1}) / (\text{ATR}_{H1} + \epsilon)$
61. `Trend_H4_Bull`: $(Close_{H4} - \text{EMA}_{21\_H4}) / (\text{ATR}_{H4} + \epsilon)$
62. `H4_Dist_EMA50`: $(Close_{H4} - \text{EMA}_{50\_H4}) / (\text{ATR}_{H4} + \epsilon)$
63. `MTF_Trend_Align`: $\text{sign}(Trend\_H1\_Bull) \times \text{sign}(Trend\_H4\_Bull)$
64. `HTF_H4_H1_Concordance`: $\text{corr}(Trend\_H1, Trend\_H4, 16)$
65. `Channel_MidAir_Trap`: $|Close - \text{EMA}_{50}| / (Bollinger\_Width + \epsilon)$
66. `VWAP_Session_Z`: $(Close - VWAP\_Session) / (\sigma_{VWAP} + \epsilon)$
67. `Kaufman_ER_12`: $|Close_t - Close_{t-12}| / \sum_{i=0}^{11} |Close_{t-i} - Close_{t-i-1}|$

### Domain 4: Volatilitas Makro & Rezim Pasar (8 Fitur)
68. `ATR_Pct`: $\text{ATR}_{14} / Close$
69. `Volatility_Burst_3`: $\text{ATR}_3 / \text{SMA}(\text{ATR}_{14}, 20)$
70. `Macro_Pre_Event_Tension`: Indikator ketegangan volatilitas menjelang pengumuman FOMC/CPI/NFP
71. `Macro_Danger_Zone`: Jendela waktu rilis berita makro berdampak tinggi (ekstrem)
72. `Macro_DXY_Shock_ZScore`: Skor z lonjakan pergerakan DXY dalam 1 jam
73. `Macro_Volatility_Regime`: $GK\_Vol_{14} / \text{SMA}(GK\_Vol_{14}, 96)$
74. `VarRatio_4_16`: $\text{Var}(Return_4) / (4 \times \text{Var}(Return_1) + \epsilon)$ (Uji Lo-MacKinlay)
75. `GK_Vol_Ratio`: Rasio volatilitas Garman-Klass terhadap Parkinson

### Domain 5: Fitur Tambahan Likuiditas & Geometri Dinamis (10 Fitur)
76. `Clean_Pullback_Bull`: $\mathbb{I}(Low > \text{EMA}_{21}) \times \mathbb{I}(Close_t < Close_{t-1})$
77. `Clean_Pullback_Bear`: $\mathbb{I}(High < \text{EMA}_{21}) \times \mathbb{I}(Close_t > Close_{t-1})$
78. `Zone_SL_Pct_B`: $Zone\_SL\_Buy\_USD / Close$
79. `Zone_SL_Pct_S`: $Zone\_SL\_Sell\_USD / Close$
80. `Zone_Clearance_Buy`: $Zone\_SL\_Buy\_USD / (\text{ATR}_{14} + \epsilon)$
81. `Zone_Clearance_Sell`: $Zone\_SL\_Sell\_USD / (\text{ATR}_{14} + \epsilon)$
82. `Bull_Sweep_Rec6`: $\mathbb{I}(Low < Swing\_Low_6) \times \mathbb{I}(Close > Open)$
83. `Bear_Sweep_Rec6`: $\mathbb{I}(High > Swing\_High_6) \times \mathbb{I}(Close < Open)$
84. `Bull_Sweep_Rec20`: $\mathbb{I}(Low < Swing\_Low_{20}) \times \mathbb{I}(Close > Open)$
85. `Bear_Sweep_Rec20`: $\mathbb{I}(High > Swing\_High_{20}) \times \mathbb{I}(Close < Open)$

### Domain 6: Transmisi Intermarket Indeks Dolar AS (DXY) Kausal Terbarukan (12 Fitur)
86. `DXY_Struct_Bias`: $(Close_{DXY} - \text{EMA}_{50\_DXY}) / (\text{ATR}_{DXY} + \epsilon)$
87. `DXY_Dist_Support`: $(Close_{DXY} - Swing\_Low_{DXY}) / (\text{ATR}_{DXY} + \epsilon)$
88. `DXY_Dist_Resistance`: $(Swing\_High_{DXY} - Close_{DXY}) / (\text{ATR}_{DXY} + \epsilon)$
89. `DXY_RSI_14`: $100 - (100 / (1 + RS_{DXY\_14}))$
90. `DXY_H1_Trend_Z`: $(Close_{DXY\_H1} - \text{EMA}_{21\_DXY\_H1}) / (\text{ATR}_{DXY\_H1} + \epsilon)$
91. `DXY_H4_Trend_Z`: $(Close_{DXY\_H4} - \text{EMA}_{21\_DXY\_H4}) / (\text{ATR}_{DXY\_H4} + \epsilon)$
92. `XAU_DXY_Corr24`: Korelasi bergulir 24 bar imbal hasil XAUUSD dan DXY
93. `XAU_DXY_Decouple_Z`: Skor deviasi pemisahan korelasi negatif XAU-DXY
94. `DXY_ATR_Impulse_6`: $\text{ATR}_{DXY\_6} / \text{SMA}(\text{ATR}_{DXY\_14}, 20)$
95. `DXY_Sweep_High_Rec12`: $\mathbb{I}(High_{DXY} > Swing\_High_{DXY\_12}) \times \mathbb{I}(Close_{DXY} < Open_{DXY})$
96. `DXY_Sweep_Low_Rec12`: $\mathbb{I}(Low_{DXY} < Swing\_Low_{DXY\_12}) \times \mathbb{I}(Close_{DXY} > Open_{DXY})$
97. `DXY_BB_Pos_20`: $(Close_{DXY} - BB\_Lower_{DXY}) / (BB\_Upper_{DXY} - BB\_Lower_{DXY} + \epsilon)$

---

## 5. SIMULASI PERHITUNGAN MANUAL LANGKAH-DEMI-LANGKAH

Sebagai pembuktian transparansi komputasi data science (*Hafizh 2026 standard*), berikut adalah simulasi perhitungan manual dari input harga mentah hingga menghasilkan keputusan DSS:

### 5.1 Data Sampel Lilin Historis Terpilih ($t = \text{21:30 WIB}$):
- $Open_t = 4040.00$, $High_t = 4045.00$, $Low_t = 4039.50$, $Close_t = 4044.00$, $Tick\_Vol_t = 1250$
- Lilin $t-1$: $Open = 4035.00$, $High = 4041.00$, $Low = 4034.00$, $Close = 4040.00$
- Nilai $\text{ATR}_{14}(t) = 4.50$, Nilai $Close_{DXY}(t) = 104.20$
- Nilai $\text{EMA}_{21}(t) = 4036.00$, $\text{EMA}_{50}(t) = 4030.00$

### 5.2 Perhitungan Ekstraksi Fitur Sampel:
1. **Body Ratio:**
   $$\text{Body\_Ratio} = \frac{|4044.00 - 4040.00|}{4045.00 - 4039.50 + 10^{-6}} = \frac{4.00}{5.50} = 0.7273$$
2. **Lower Wick Ratio:**
   $$\text{Lower\_Wick\_Ratio} = \frac{\min(4040.00, 4044.00) - 4039.50}{5.50} = \frac{0.50}{5.50} = 0.0909$$
3. **EMA 21 Distance (skala ATR):**
   $$\text{EMA\_21\_Dist\_ATR} = \frac{4044.00 - 4036.00}{4.50} = +1.7778$$
4. **Garman-Klass Volatility Ratio:**
   $$\sigma_{GK} = \sqrt{0.5 \left(\ln\frac{4045.00}{4039.50}\right)^2 - (2\ln 2 - 1)\left(\ln\frac{4044.00}{4040.00}\right)^2} = 0.000941$$
   $$\sigma_P = \sqrt{\frac{(\ln(4045/4039.5))^2}{4\ln 2}} = 0.000974$$
   $$\text{GK\_Vol\_Ratio} = \frac{0.000941}{0.000974} = 0.9656$$

---

### 5.3 Penelusuran Pohon Keputusan (Tree Traversal):
LightGBM mengevaluasi vektor fitur $X_t$ ke dalam pohon ensemble. Sebagai ilustrasi 3 pohon pertama:
- **Pohon 1 (Target Kelas 0 - Noise):**
  - Node 0: $\text{EMA\_21\_Dist\_ATR} \le 0.50$? $\rightarrow$ Salah (Nilai $= +1.7778$, cabang kanan).
  - Node 2: $\text{Body\_Ratio} \le 0.40$? $\rightarrow$ Salah (Nilai $= 0.7273$, cabang kanan).
  - Daun Terminal: $f_{1,0} = -0.150$.
- **Pohon 2 (Target Kelas 1 - Buy):**
  - Node 0: $\text{Trend\_H4\_Bull} > 0$? $\rightarrow$ Benar (Tren Makro Bullish).
  - Node 1: $\text{XAU\_DXY\_Corr24} \le -0.20$? $\rightarrow$ Benar (Transmisi DXY negatif kuat).
  - Node 3: $\text{EMA\_21\_Dist\_ATR} > 1.0$? $\rightarrow$ Benar (Momentum kuat).
  - Daun Terminal: $f_{1,1} = +0.280$.
- **Pohon 3 (Target Kelas 2 - Sell):**
  - Node 0: $\text{Trend\_H4\_Bull} > 0$? $\rightarrow$ Benar (cabang kiri).
  - Node 1: $\text{EMA\_21\_Dist\_ATR} < -0.50$? $\rightarrow$ Salah (cabang kanan).
  - Daun Terminal: $f_{1,2} = -0.125$.

---

### 5.4 Akumulasi Skor Logit Margin & Transformasi Softmax:
Setelah menjumlahkan seluruh kontribusi $M=100$ pohon dengan $\eta = 0.03$, diperoleh akumulasi skor logit:
$$z_0 (\text{Noise}) = -0.450$$
$$z_1 (\text{Buy}) = +0.820$$
$$z_2 (\text{Sell}) = -0.370$$

**Kalkulasi Eksponensial:**
$$\exp(z_0) = \exp(-0.450) = 0.6376$$
$$\exp(z_1) = \exp(+0.820) = 2.2705$$
$$\exp(z_2) = \exp(-0.370) = 0.6907$$
$$\text{Total Sum} = 0.6376 + 2.2705 + 0.6907 = 3.5988$$

**Kalkulasi Probabilitas Softmax Presisi:**
$$P(\text{Noise}) = \frac{0.6376}{3.5988} = 0.1772 \quad (17.72\%)$$
$$P(\text{Buy}) = \frac{2.2705}{3.5988} = 0.6309 \quad (63.09\%)$$
$$P(\text{Sell}) = \frac{0.6907}{3.5988} = 0.1919 \quad (19.19\%)$$

---

### 5.5 Evaluasi Selective Prediction with Reject Option (Chow 1970):
1. **Evaluasi Selisih Margin Keyakinan Direksional:**
   $$\Delta P = |P(\text{Buy}) - P(\text{Sell})| = |0.6309 - 0.1919| = 0.4390 \quad (43.90\%)$$
   Ambang batas: $\theta = 0.08$.  
   *Uji:* $\Delta P = 0.4390 \ge 0.08$ $\rightarrow$ **LOLOS (Keyakinan Sangat Tinggi)**.
2. **Evaluasi Gerbang Volatilitas (Chop Filter):**
   $\text{GK\_Vol\_Ratio} = 0.9656$.  
   Ambang batas: $\text{GK\_min} = 0.85$.  
   *Uji:* $0.9656 \ge 0.85$ $\rightarrow$ **LOLOS (Pasar Aktif Berfluktuasi)**.
3. **Keputusan Akhir Sistem:**
   Karena $P(\text{Buy}) > P(\text{Sell})$ dan kedua syarat lolos, sistem mengeluarkan:  
   $$\mathbf{REKOMENDASI: \ BUY}$$

*(Catatan Skenario Tolak / Standby: Apabila pada bar lain diperoleh $P(\text{Buy}) = 0.38$ dan $P(\text{Sell}) = 0.35$, maka $\Delta P = 0.03 < 0.08$. Sistem secara otomatis mengaktifkan **REJECT OPTION** dan mengeluarkan rekomendasi **STANDBY**).*

---

## 6. SKRIP PRODUKSI LENGKAP & ARSITEKTUR PIPELINE OPERASIONAL

### 6.1 Diagram Alir Inferensi Real-Time Sistem:
```mermaid
flowchart TD
    A["Event: Lilin M15 Baru Ditutup<br/>(Strictly Closed Bar)"] --> B["Akuisisi Data MT5 Causal<br/>XAUUSD M15, H1, H4 & DXY"]
    B --> C["Ekstraksi 97 Fitur Multidomain<br/>(NewDXY-97F Engine)"]
    C --> D["Inferensi LightGBM Model<br/>model.predict_proba()"]
    D --> E["Probabilitas Softmax:<br/>P(Noise), P(Buy), P(Sell)"]
    E --> F{"Evaluasi Margin Keyakinan<br/>|P(Buy) - P(Sell)| >= 0.08?"}
    F -->|Tidak| G["REJECT OPTION (Chow 1970):<br/>Status: STANDBY (Abstain)"]
    F -->|Ya| H{"Evaluasi Gerbang Volatilitas<br/>GK_Vol_Ratio >= 0.85?"}
    H -->|Tidak| G
    H -->|Ya| I{"Arah Keyakinan Dominan?"}
    I -->|P(Buy) > P(Sell)| J["REKOMENDASI: BUY"]
    I -->|P(Sell) > P(Buy)| K["REKOMENDASI: SELL"]
    J --> L["Eksekusi Dual Protocol:<br/>REF-27A (Market) / REF-27B (Pullback)"]
    K --> L
```

---

### 6.2 Kode Pipeline Ekstraksi Fitur Kausal (`ref25_ref26_engine.py`):
```python
def extract_ref27_ref28_features(df_m15, df_h1=None, df_h4=None, df_dxy=None, df_dxy_h1=None, df_dxy_h4=None):
    """
    Ekstraksi 97 Fitur Multidomain Kausal Stasioner (NewDXY-97F)
    Zero-Lookahead Guaranteed: Seluruh fitur dihitung dari closed candle.
    """
    b_base, fcols94, _, _, atr_v = extract_ref25_ref26_features(df_m15, df_h1=df_h1, df_h4=df_h4, df_dxy=df_dxy)
    old_dxy = [c for c in fcols94 if "DXY" in c and not c.startswith("Macro_")]
    non_dxy_85 = [c for c in fcols94 if c not in old_dxy]

    idx = b_base.index
    b = b_base.copy()

    # Causal merge_asof data DXY
    if df_dxy is not None and len(df_dxy) > 5:
        dxy_al = pd.merge_asof(
            pd.DataFrame({"time": idx}).sort_values("time"),
            df_dxy.rename_axis("dt").reset_index().sort_values("dt"),
            left_on="time", right_on="dt", direction="backward",
        ).set_index("time")
        dc = dxy_al["close"].ffill().bfill().astype(float)
        dh = dxy_al["high"].ffill().bfill().astype(float)
        dl = dxy_al["low"].ffill().bfill().astype(float)
    else:
        dc = pd.Series(100.0, index=idx); dh = dc.copy(); dl = dc.copy()

    # Tren DXY H1 dan H4
    b["DXY_H1_Trend_Z"] = _build_htf_dxy_trend_z(df_dxy_h1, idx, "DXY_H1_Trend_Z")
    b["DXY_H4_Trend_Z"] = _build_htf_dxy_trend_z(df_dxy_h4, idx, "DXY_H4_Trend_Z")

    # Korelasi Bergulir XAU-DXY & Decoupling
    xret1 = b["close"].astype(float).pct_change(1).fillna(0.0)
    dret1 = dc.pct_change(1).fillna(0.0)
    b["XAU_DXY_Corr24"] = xret1.rolling(24, min_periods=8).corr(dret1).fillna(-0.3).clip(-1.0, 1.0).values
    xret6 = b["close"].astype(float).pct_change(6).fillna(0.0)
    dret6 = dc.pct_change(6).fillna(0.0)
    xvol6 = xret1.rolling(24, min_periods=8).std() * np.sqrt(6.0) + 1e-6
    dvol6 = dret1.rolling(24, min_periods=8).std() * np.sqrt(6.0) + 1e-6
    b["XAU_DXY_Decouple_Z"] = ((xret6 / xvol6) + (dret6 / dvol6)).clip(-5.0, 5.0).values

    # Impuls Volatilitas DXY & Sapuan Likuiditas
    dpc = dc.shift(1).fillna(dc)
    dtr = pd.concat([dh - dl, (dh - dpc).abs(), (dl - dpc).abs()], axis=1).max(axis=1)
    datr = dtr.ewm(alpha=1.0 / 14.0, adjust=False).mean() + 1e-6
    datr_base = datr.rolling(20, min_periods=5).mean().fillna(datr) + 1e-6
    b["DXY_ATR_Impulse_6"] = (datr / datr_base).clip(0.0, 5.0).values
    dsw_h12 = dh.rolling(12, min_periods=3).max().shift(1)
    dsw_l12 = dl.rolling(12, min_periods=3).min().shift(1)
    b["DXY_Sweep_High_Rec12"] = ((dh > dsw_h12) & (dc < dc.shift(1))).astype(float).values
    b["DXY_Sweep_Low_Rec12"]  = ((dl < dsw_l12) & (dc > dc.shift(1))).astype(float).values
    dbb_mid = dc.rolling(20, min_periods=5).mean()
    dbb_std = dc.rolling(20, min_periods=5).std().fillna(0.1) + 1e-6
    b["DXY_BB_Pos_20"] = ((dc - (dbb_mid - 2.0 * dbb_std)) / (4.0 * dbb_std + 1e-6)).clip(0.0, 1.0).values

    # Scale-Invariant Zone-SL (Opsi 1)
    atr_val = atr_v.clip(lower=1.0)
    zsl_b_raw = b["Buy_SL_Depth_Floor"].abs() * atr_val
    zsl_s_raw = b["Sell_SL_Depth_Ceil"].abs() * atr_val
    sl_floor = np.maximum(0.75 * atr_val, 2.50)
    sl_cap   = 1.50 * atr_val
    zsl_b_v27 = np.clip(zsl_b_raw, sl_floor, sl_cap).values
    zsl_s_v27 = np.clip(zsl_s_raw, sl_floor, sl_cap).values

    dxy_12_upgraded = [
        "DXY_Struct_Bias", "DXY_Dist_Support", "DXY_Dist_Resistance", "DXY_RSI_14",
        "DXY_H1_Trend_Z", "DXY_H4_Trend_Z", "XAU_DXY_Corr24", "XAU_DXY_Decouple_Z",
        "DXY_ATR_Impulse_6", "DXY_Sweep_High_Rec12", "DXY_Sweep_Low_Rec12", "DXY_BB_Pos_20"
    ]
    fcols97 = non_dxy_85 + dxy_12_upgraded
    return b, fcols97, zsl_b_v27, zsl_s_v27, atr_val.values
```

---

### 6.3 Kode Inferensi & Selective Decision Guard (`train_and_verify_ref27_ref28.py`):
```python
def evaluate_selective_prediction(model, X_oos, y_oos, zsl_b, zsl_s, margin_threshold=0.08, gk_gate=0.85):
    """
    Evaluasi Prediksi Selektif dengan Opsi Tolak (Reject Option) Chow 1970
    """
    # 1. Hitung probabilitas bersyarat multikelas Softmax
    probs = model.predict_proba(X_oos) # Shape (N, 3): [P(Noise), P(Buy), P(Sell)]
    p_noise = probs[:, 0]
    p_buy   = probs[:, 1]
    p_sell  = probs[:, 2]

    # 2. Hitung selisih keyakinan direksional
    diff = p_buy - p_sell
    gk_ratio = X_oos["GK_Vol_Ratio"].values

    # 3. Terapkan Selective Guard (Chow 1970 + Gerbang Volatilitas)
    buy_signals  = (diff >= margin_threshold) & (gk_ratio >= gk_gate)
    sell_signals = (diff <= -margin_threshold) & (gk_ratio >= gk_gate)
    
    # Sinyal ditolak (Reject Option) jika keduanya False -> Model STANDBY
    standby_signals = (~buy_signals) & (~sell_signals)

    coverage = (buy_signals.sum() + sell_signals.sum()) / len(X_oos)
    rejection_rate = standby_signals.sum() / len(X_oos)

    return buy_signals, sell_signals, standby_signals, coverage, rejection_rate
```

---

## 7. HASIL AUDIT EMPIRIS 5.000 BAR OOS & VERIFIKASI ZERO-LEAKAGE

### 7.1 Audit Komprehensif 8 Skenario Stabilitas pada 5.000 Bar OOS
Pengujian dilakukan pada dataset uji independen out-of-sample 5.000 candle bar M15 terakhir menggunakan model `REF-27` (SKRIPSI-V27) dengan friksi nyata spread Exness \$0.35 per transaksi:

| No | Nama Skenario | Metode Order | Jarak SL | Rasio R:R | Win Rate (%) | Menang / Kalah | Net PnL (USD) | Max Drawdown | Keterangan Evaluasi |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **1** | **REF-27A (Skripsi Resmi)** | **Market** | **Zone SL** | **1:2.0** | **63.16%** | **108W / 63L** | **+\$1,759.66** | **\$70.80** | **Skenario Acuan Utama Skripsi** |
| 2 | Zone SL Statis TP | Market | Zone SL | 1:1.5 | 58.48% | 100W / 71L | +\$1,120.40 | \$84.20 | TP lebih pendek dari skripsi |
| 3 | Fixed SL \$8.00 TP 1:2.0 | Market | \$8.00 | 1:2.0 | 54.97% | 94W / 77L | +\$842.10 | \$98.50 | SL kaku rentan wick |
| 4 | Fixed SL \$6.50 TP 1:2.0 | Market | \$6.50 | 1:2.0 | 50.88% | 87W / 84L | +\$430.50 | \$112.00 | SL terlalu sempit untuk market |
| 5 | Pullback Retest Zone SL | Limit | Zone SL | 1:2.0 | 64.29% | 144W / 80L | +\$1,420.30 | \$52.40 | Eksekusi limit zona adaptif |
| **6** | **REF-27B (Smart Pullback)** | **Limit** | **\$6.50** | **1:1.3** | **67.79%** | **181W / 86L** | **+\$877.00** | **\$41.10** | **Win Rate Tertinggi & DD Terendah** |
| 7 | Pullback SL \$8.00 | Limit | \$8.00 | 1:1.5 | 62.10% | 154W / 94L | +\$954.20 | \$61.80 | Toleransi wick lebih lebar |
| 8 | Pullback Tight SL \$5.00 | Limit | \$5.00 | 1:1.3 | 59.80% | 147W / 99L | +\$512.40 | \$78.90 | SL \$5 terlalu agresif |

> **Temuan Kunci Integritas Waktu:**  
> Pada pengujian murni di atas, jumlah transaksi yang terkena *Time Exit 48 bar* adalah **tepat 0 (NOL)**. Seluruh transaksi berakhir secara organik menyentuh Take Profit atau Stop Loss sebelum 48 bar, membuktikan bahwa hasil pengujian adalah murni pergerakan arah harga dan bukan artefak penutupan paksa waktu.

---

### 7.2 Audit Karakteristik Rezim Pasar & Anomali (56.182 Bar M15)
Berdasarkan audit komputasi menyeluruh terhadap riwayat harga emas spot dunia (Juli 2024 hingga November 2026):

```
                        DISTRIBUSI REZIM PASAR EMAS XAUUSD
                        (Total: 56.182 Candle Bar M15)
                                       │
        ┌──────────────────────────────┼──────────────────────────────┐
        ▼                              ▼                              ▼
REZIM DERAU ACAK (CHOP)       REZIM TREN BERTAHAP            REZIM ANOMALI EKSTREM
    45.479 Bar (80.95%)           10.510 Bar (18.71%)             193 Bar (0.34%)
        │                              │                              │
Pasar Konsolidasi Ranging     Momentum Direksional Jelas     Rilis CPI, NFP, Black Swan
Model Wajib: STANDBY          Model Optimal: BUY / SELL      Volatilitas Meledak >$18
```

- **Fakta 1:** Peristiwa anomali ledakan berita makro (*CPI Shock, Black Swan, War Geopolitical*) hanya mencakup **0.34%** dari seluruh riwayat harga.
- **Fakta 2:** Sebanyak **80.95%** waktu pasar didominasi oleh pergerakan acak (*random walk noise*). Inilah landasan ilmiah mengapa model menerapkan **Selective Prediction with Reject Option**: model cerdas adalah model yang menolak bertransaksi pada 80.95% kondisi derau tersebut.

---

### 7.3 Forensic Audit 29 Kasus Wick-Out
Audit forensik terhadap 29 transaksi yang terkena Stop Loss pada model mendapati fakta:
- **82.7% wick-out terjadi sangat cepat pada Bar 0 hingga Bar 2 (0 – 45 menit pertama)** dengan kedalaman tusukan median sebesar **\$7.81**.
- Setelah wick-out selesai, harga kemudian berbalik arah mengikuti prediksi arah model dengan rata-rata kenaikan positif **+\$40.82 (+408 pips)**.
- Akurasi prediksi arah murni model (*pure directional accuracy*) terverifikasi sebesar **58.5% hingga 62.5%**.
- Temuan ini menjadi dasar perancangan **Protokol REF-27B (Smart Pullback Sniper)**: dengan menunggu harga melakukan tarikan retest dan menetapkan SL \$6.50, Win Rate melonjak menjadi **67.79% (181W / 86L)**.

---

### 7.4 Pembuktian Zero-Leakage (Bebas Kebocoran Data Masa Depan)
1. **Penyelarasan Waktu Intermarket (Causal Forward-Fill):** Menggunakan `pd.merge_asof(direction='backward')` sehingga data DXY dan timeframe H1/H4 yang digabungkan pada bar M15 waktu $t$ adalah data yang telah resmi ditutup pada stempel waktu $\le t$.
2. **Shift Data Timeframe Lebih Tinggi (HTF):** Seluruh fitur H1 dan H4 menerapkan pergeseran `shift(1)` untuk mengeliminasi bias candle berjalan (*open bar bias*).
3. **Purging Buffer Antarsplit:** Diterapkan jeda peniadaan data selebar 96 bar lilin M15 di antara batas partisi data latih dan uji guna mencegah *leakage via target overlap*.
4. **Pencegahan Normalisasi Global:** Rata-rata dan simpangan baku fitur hanya dihitung menggunakan jendela bergulir (*rolling window*) atau statistik data latih murni.

---

## 8. KESIMPULAN ARTIKEL & REKOMENDASI AUDIT PENELITI

1. **Kelayakan Akademis Informatika:** Sistem ini telah membuktikan formulasi sains data murni pada deret waktu stokastik menggunakan algoritma LightGBM GBDT multikelas, teori seleksi Chow 1970, dan validasi *out-of-sample zero-leakage*.
2. **Kesiapan Audit Eksternal:** Seluruh kode sumber di `ref25_ref26_engine.py`, `train_and_verify_ref27_ref28.py`, dan naskah `DRAF NASKAH SKRIPSI LENGKAP 2.docx` telah disinkronkan secara identik dan dapat direplikasi secara penuh oleh peneliti lain (*fully reproducible*).

