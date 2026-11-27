# DOSSIER PAKET AUDIT LENGKAP MODEL SKRIPSI `REF-31` (`SKRIPSI-V31-67F`)
**Program Studi S1 Informatika, Jurusan Informatika, Fakultas Teknik Industri — UPN "Veteran" Yogyakarta**  
**Peneliti:** Nouval Ditya Maheswara (`NIM: 123230165`)  
**Judul Tugas Akhir:** *Penerapan Algoritma LightGBM untuk Klasifikasi Probabilistik Arah Harga XAUUSD Berbasis Multi-Timeframe, Intermarket DXY, dan Proksi Makroekonomi*  
**Tanggal Penguncian Snapshot Audit:** 27 November 2026  

---

## 1. Deklarasi Arsitektur Tunggal & Pemisahan 5 Lapis Aturan (*Single Source of Truth*)

Dokumen ini menjadi rujukan resmi auditor eksternal dan penyusunan final naskah skripsi **BAB I – BAB V** pada [DRAF NASKAH SKRIPSI LENGKAP bersih.docx](file:///d:/SKRIPSI%20INFORMATIKA/01_DOKUMEN_SKRIPSI/Naskah_Draf_Utama/DRAF%20NASKAH%20SKRIPSI%20LENGKAP%20bersih.docx). Seluruh angka di bawah telah dihitung ulang pada snapshot beku yang sama tanpa klaim berlebih:

1. **Aturan 1 — Pelabelan *Ground Truth* (*Path-Dependent Scale-Invariant Triple Barrier*, `B1`, $H = 48$ bar M15):**
   * `Kelas 0 (Noise / Double-Fail)`: Tidak menyentuh `TP_base` lebih dulu daripada `SL` untuk kedua arah dalam 48 bar (`12` jam), atau terkena `SL` duluan sebelum `TP`.
   * `Kelas 1 (Buy)`: $TP_{\text{Buy}, t}$ tersentuh lebih dulu daripada $SL_{\text{Buy}, t}$ (dan lebih cepat jika dua-duanya memenuhi).
   * `Kelas 2 (Sell)`: $TP_{\text{Sell}, t}$ tersentuh lebih dulu daripada $SL_{\text{Sell}, t}$.
   * *Tie-breaker intrabar konservatif:* Apabila dalam satu bar `High` dan `Low` sama-sama menembus `TP` dan `SL`, sistem menganggap `SL` tersentuh terlebih dahulu.
2. **Aturan 2 — Jarak Risiko Dasar (`SL_t`) & Target Dasar Pelabelan (`TP_base`):**
   $$SL_{\text{Buy}, t} = \max\left(1{,}2 \cdot \text{ZoneSL}_{\text{Buy}, t},\; 10{,}0\right), \quad SL_{\text{Sell}, t} = \max\left(1{,}2 \cdot \text{ZoneSL}_{\text{Sell}, t},\; 10{,}0\right)$$
   $$TP_{\text{base}, t} = \max\left(1{,}5 \cdot SL_t,\; 1{,}0 \cdot \text{ATR}_{14, t}\right)$$
   *(di mana `ATR_14` menggunakan Simple Moving Average 14-bar atas True Range sesuai implementasi `real_macro_pipeline.py`).*
3. **Aturan 3 — *Dynamic TP* pada Simulasi DSS (`Sim C` / `Sim A`):**
   * Saat kondisi pasar trending & volatilitas terjaga (`VarRatio_4_16 >= 1.15` dan `MTF_Trend_Align >= 0.45` dan `GK_Vol_Ratio <= 1.25`), target TP transaksi diperlebar menjadi **`1.65 × SL_t`**; pada pasar *choppy*/tinggi deviasi (`VarRatio_4_16 < 0.85` atau `GK_Vol_Ratio > 1.80`) diperketat menjadi **`1.25 × SL_t`**; selainnya tetap `TP_base`. *(Fitur ini khusus pada simulasi keputusan DSS pasca-inferensi, terpisah dari label pelatihan B1 `1.5×`).*
4. **Aturan 4 — Aturan Prediksi Selektif (*Selective Prediction with Reject Option*, Chow 1970) & *Cooldown*:**
   * `BUY` jika $P(\text{Buy}|x) - P(\text{Sell}|x) \ge 0{,}05$ **dan** $P(\text{Buy}|x) \ge 0{,}36$ (dan bukan *noise* dominan melewati batas selisih).
   * `SELL` jika $P(\text{Sell}|x) - P(\text{Buy}|x) \ge 0{,}05$ **dan** $P(\text{Sell}|x) \ge 0{,}35$.
   * `STANDBY` untuk kondisi lainnya. Hanya maksimal **1 posisi simulasi aktif** pada satu waktu; setelah **`2` kekalahan beruntun (`2-strike`)**, sistem mengaktifkan **jeda *cooldown* `6` bar M15 (`90` menit)**. *(Aturan inilah yang membedakan 2.408 bar lolos gerbang seleksi / `48,2%` dari 288 transaksi simulasi aktual di `5K OOS`).*
5. **Aturan 5 — Protokol Eksekusi Kausal Utama (`Sim C`: *Next-Bar Open* + Biaya Aktual):**
   * Keputusan diambil setelah penutupan bar $t$ dan dieksekusi pada **pembukaan bar berikutnya (`open[t+1]`)**.
   * **Asumsi Biaya Transaksi per Transaksi (`0,01` lot = `1` oz, *contract size* = `100`, `point` = `$0,001`):** `spread_points[t+1] × $0,001` (rata-rata historis `135,18` poin = **`$0,135/oz`**) + **`$0,20` asumsi *slippage*/friksi** $\rightarrow$ rata-rata biaya **`$0,371/transaksi`** (`Sim C`), disertai acuan historis `Sim A` (`close[t]`, biaya konstan `$0,35`) sebagai pembanding sensitivitas eksekusi.
   * **Catat Keterbatasan:** Keluaran Softmax adalah skor probabilitas relatif model (bukan dijamin *terkalibrasi sempurna*), sehingga penelitian mengukurnya melalui `Log Loss` dan `Brier Score` serta merekomendasikan uji kalibrasi formal di penelitian lanjutan.

---

## 2. Spesifikasi Dataset, Validasi Pra-Split & Bukti Anti-Leakage

* **Sumber Data:** Terminal MetaTrader 5 Broker Exness (`XAUUSD` M15/H1/H4 dan `DXY` M15/H1/H4), total pool historis hingga `2026-11-26 15:45:00` sebanyak **`57.009` bar M15**.
* **Snapshot Kanonikal Utama (`56.670` bar M15, `2024-07-01 00:00:00` – `2026-11-23 00:00:00`):**
  1. **Data Latih (`Training Set`):** **`51.526` bar** (`90,92%`, indeks `0..51525`, `2024-07-01 00:00:00 .. 2026-09-03 22:30:00`).
  2. **Jeda Isolasi (`Purging Buffer`):** **`96` bar** (`0,17%`, indeks `51526..51621`, `2 × H`, `2026-09-03 22:45:00 .. 2026-09-06 23:30:00`).
  3. **Data Uji Kanonikal (`Canonical 5K OOS`):** **`5.000` bar** (`8,82%`, indeks `51622..56621`, `2026-09-06 23:45:00 .. 2026-11-20 11:00:00`).
  4. **Forward Horizon Buffer:** **`48` bar** (`0,08%`, indeks `56622..56669`, `2026-11-20 11:15:00 .. 2026-11-23 00:00:00`) khusus untuk melengkapi label B1 ujung OOS.
* **Validasi Tuning Kronologis Pra-Split (`di dalam 51.526 bar`, bebas kebocoran ke 5K OOS):**
  * `Sub-train = 41.430` bar (`0..41429`) | `Purge = 96` bar | `Sub-val = 10.000` bar (`2026-04-02 18:15 .. 2026-09-03 22:30`).
  * Hasil penyetelan regularisasi defensif: `Baseline` (`Log Loss = 1,1192`, `Brier = 0,6824`, `OvR-AUC = 0,5281`) $\rightarrow$ `REF-31 Tuned` (`Log Loss = 1,0862`, `Brier = 0,6594`, `OvR-AUC = 0,5358`).
* **Validasi Multirezim (`20K WFA 4-Fold`) & Transparansi Tumpang Tindih:**
  * Terdiri atas `Fold 1` (`19 Jan–06 Apr 2026`), `Fold 2` (`06 Apr–22 Jun 2026`), `Fold 3` (`22 Jun–06 Sep 2026`), dan `Fold 4` (`06 Sep–20 Nov 2026`).
  * **Pengungkapan eksplisit:** **`Fold 4` pada `20K WFA` adalah blok `Canonical 5K OOS` itu sendiri** (`5.000` bar), sehingga `20K WFA` diposisikan sebagai uji stabilitas antarzaman memperluas `5K OOS`, **bukan** set uji independen terpisah.
* **Rekonsiliasi *Unseen* Pasca-Cutoff (`20–26 Nov 2026`):**
  * **Keseluruhan Pasca-5K (`387` bar):** indeks `56622..57008` (`2026-11-20 11:15:00 .. 2026-11-26 15:45:00`), masih bersinggungan dengan 48 bar forward buffer untuk evaluasi label ujung OOS, namun fitur 100% dihitung secara kausal setelah penutupan bar tanpa melihat `5K OOS`.
  * **Murni Pasca-Buffer (`339` bar):** indeks `56670..57008` (`2026-11-23 00:15:00 .. 2026-11-26 15:45:00`), benar-benar setelah 48 bar buffer selesai seluruhnya.
* **Bukti Anti-Leakage & Paritas (`67` Fitur):**
  * **Prefix Invariance Test** (`N = 51.526` bar `<= 2026-09-03 22:30:00`): `max_abs_diff = 0,000e+00`, kolom bocor `= 0`.
  * **Future Perturbation Test** (seluruh harga `M15/H1/H4/DXY` setelah `2026-09-03 22:30:00` dikorupsi `2,5× / 1,8×`): deviasi pada blok latih = **`0,000e+00`** pada seluruh 67 fitur.
  * **Missing & Zero-Fill Audit (`67F`):** `NaN = 0`, `Inf = 0`. Frekuensi angka nol alami tertinggi pada fitur kejadian diskrit/zona: `DXY_Sweep_Low_Rec12 = 62,26%`, `DXY_Sweep_High_Rec12 = 59,80%`, `Dist_Active_OB_Bull = 39,41%`, `Dist_Active_OB_Bear = 37,72%`, `Day_Sin = 20,12%`.
  * **Slice Parity (`1.200` bar vs batch penuh):** **`6,383e-09`** (`< 1e-6`). **Pure NumPy Parity:** **`0,000e+00`**.

---

## 3. Inventaris Resmi **67 Fitur Kanonikal `REF-31`** (`32 + 13 + 12 + 10 = 67`)

1. **Domain 1 — Mikrostruktur M15, SMC Kausal, & Momentum (`32` Fitur):**
   `Body_Ratio`, `Lower_Wick_Ratio`, `Upper_Wick_Ratio`, `Wick_Absorption_Bull`, `Wick_Absorption_Bear`, `Dist_Active_FVG_Bull`, `Dist_Active_FVG_Bear`, `Dist_Active_OB_Bull`, `Dist_Active_OB_Bear`, `Dist_Support`, `Dist_Resistance`, `Swing_Range_Ratio`, `Pivot_Sup_Dist_ATR`, `Pivot_Res_Dist_ATR`, `Struct_RR_Buy`, `Sweep_Rej_Bull_Score`, `Sweep_Rej_Bear_Score`, `Fibo_Pos_100`, `Fibo_Dist_382`, `RSI_14`, `Volume_Ratio`, `Volume_Ratio_5`, `Volume_Flow_Dir`, `ATR_Pct`, `ADX_14`, `Volatility_Burst_3`, `EMA_21_Dist_ATR`, `EMA_50_Dist_ATR`, `XAU_Return_1`, `XAU_Return_3`, `XAU_Return_5`, `XAU_Return_10`.
2. **Domain 2 — Multi-Timeframe `H1/H4` & Rentang Struktural (`13` Fitur Murni XAU):**
   `Trend_H1_Bull`, `H1_Trend_Strength`, `H1_Dist_EMA50`, `Trend_H4_Bull`, `H4_Dist_EMA50`, `MTF_Trend_Align`, `HTF_H4_H1_Concordance`, `Range_24H_Ratio`, `Dist_24H_High`, `Dist_24H_Low`, `Weekly_Range_Pos`, `Dist_PDH`, `Dist_PDL`.
3. **Domain 3 — Intermarket Indeks Dolar AS / `DXY` Kausal (`12` Fitur):**
   `DXY_Struct_Bias`, `DXY_Dist_Support`, `DXY_Dist_Resistance`, `DXY_RSI_14`, `DXY_H1_Trend_Z`, `DXY_H4_Trend_Z`, `XAU_DXY_Corr24`, `XAU_DXY_Decouple_Z`, `DXY_ATR_Impulse_6`, `DXY_Sweep_High_Rec12`, `DXY_Sweep_Low_Rec12`, `DXY_BB_Pos_20`.
4. **Domain 4 — Makroekonomi, Volatilitas Garman-Klass, & Sesi (`10` Fitur):**
   `Macro_Pre_Event_Tension`, `Macro_Danger_Zone`, `Macro_Volatility_Regime`, `GK_Vol_Ratio`, `VarRatio_4_16`, `VWAP_Session_Z`, `Hour_Sin`, `Hour_Cos`, `Day_Sin`, `Day_Cos`.

---

## 4. Seluruh Hasil Uji Empiris Kanonikal (`REF-31`, Eksekusi Kausal `Sim C open[t+1]`)

### 4.1 Tabel 4.1 Statistik Deskriptif Dataset (`56.622` Bar s.d. Akhir OOS `20 Nov 2026`)
| Atribut Deret Waktu | Mean | Std | Min | Max | Kurtosis | Skewness |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `XAUUSD Close ($)` | `3.638,31` | `815,70` | `2.319,41` | `5.585,97` | `-1,22` | `0,07` |
| `XAUUSD Log-Return M15` | `0,000008` | `0,001461` | `-0,036512` | `+0,042955` | `45,74` | `-0,60` |
| `DXY Close (Poin)` | `101,08` | `3,18` | `95,69` | `110,09` | `-0,12` | `0,92` |
| `DXY Log-Return M15` | `-0,000000` | `0,000424` | `-0,010765` | `+0,009225` | `32,90` | `-0,14` |
| `Spread Broker (Poin, 1 pt = $0,001)` | `135,18` (`$0,135/oz`) | `37,08` | `44,00` | `2.346,00` | `226,22` | `5,08` |

### 4.2 Tabel 4.2 Komparasi Model Terkendali pada Canonical `5K OOS` (`06 Sep – 20 Nov 2026`, Termasuk `97F vs 67F`)
| Varian Model (`3-Class`) | Waktu | `Acc` | `F1` | `OvR-AUC` | `Dir-AUC` | `LogLoss` | `Brier` | `Sim C Tr / WR / PnL / PF / DD` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `Dummy (Prior)` | `0,01s` | `32,28%` | `16,27%` | `0,5000` | `0,5000` | `1,0976` | `0,6661` | `0 \| — \| $0,00 \| — \| $0` |
| `Random Forest (120 Trees)` | `5,58s` | `39,14%` | `35,90%` | `0,5326` | `0,4996` | `1,0809` | `0,6555` | `192 \| 45,31% \| +$258,36 \| 1,16 \| $209,16` |
| `XGBoost (Depth 4, Hist)` | `6,44s` | `39,30%` | `36,41%` | `0,5465` | `0,5176` | `1,0783` | `0,6542` | `258 \| 44,19% \| +$234,79 \| 1,12 \| $171,43` |
| `LightGBM Baseline` | `2,56s` | `39,36%` | `35,93%` | `0,5419` | **`0,5305`** | `1,0953` | `0,6653` | `339 \| 39,53% \| +$20,70 \| 1,01 \| $559,90` |
| `LightGBM Tuned (97F Lama)` | `2,61s` | `39,34%` | `35,99%` | `0,5464` | `0,5241` | `1,0782` | `0,6542` | `288 \| 45,14% \| +$328,29 \| 1,15 \| $139,22` |
| **`LightGBM Tuned REF-31 (67F)`** | **`1,75s`** | **`40,26%`** | **`37,19%`** | **`0,5489`** | `0,5294` | **`1,0780`** | **`0,6538`** | **`288 \| 45,83% \| +$471,95 \| 1,23 \| $139,64`** |

* **Referensi `Sim A (close[t] + $0,35)` pada `REF-31 67F`:** `289` trade, `WR 46,02%`, `+$483,38` (`PF 1,23`, `MaxDD $139,63`).
* **Confusion Matrix `3×3` `REF-31` (`5K OOS`):** `[[221, 496, 448], [196, 796, 622], [269, 956, 996]]`.

### 4.3 Tabel 4.3 Evaluasi *Selective Gate* (`Sim C open[t+1]`) pada `5K OOS` & `20K WFA`
| Konfigurasi Gerbang Seleksi (`REF-31`) | `5K CovBars` | `5K Sim C (Tr / WR / PnL / PF / DD)` | `20K Sim C (Tr / WR / PnL / PF / DD / MaxL)` |
| :--- | :---: | :---: | :---: |
| `Tanpa Gate (em>=0,00, p>=0,00)` | `100,0%` (`5.000`) | `361 \| 42,66% \| +$333,49 \| 1,12 \| $290,33` | `1.508 \| 42,64% \| +$631,16 \| 1,04 \| $1.171,95 \| 13×` |
| `Gate Longgar (em>=0,03, p>=0,33)` | `64,7%` (`3.236`) | `334 \| 44,91% \| +$477,46 \| 1,19 \| $195,87` | `1.367 \| 43,89% \| +$1.364,68 \| 1,10 \| $653,80 \| 10×` |
| **`REF-31 Resmi (em>=0,05, p>=0,36/0,35)`** | **`48,2%` (`2.408`)** | **`288 \| 45,83% \| +$471,95 \| 1,23 \| $139,64`** | **`1.262 \| 43,90% \| +$1.663,93 \| 1,13 \| $446,66 \| 8×`** |
| `Gate Ketat (em>=0,08, p>=0,38)` | `30,1%` (`1.505`) | `200 \| 41,00% \| -$50,34 \| 0,97 \| $276,39` | `1.011 \| 41,94% \| +$563,04 \| 1,05 \| $501,41 \| 10×` |
| `Gate Ekstrem (em>=0,12, p>=0,40)` | `14,4%` (`721`) | `111 \| 48,65% \| +$318,82 \| 1,41 \| $113,44` | `705 \| 43,97% \| +$1.053,51 \| 1,14 \| $416,04 \| 8×` |

### 4.4 Tabel 4.4 Top-15 *Normalized Relative Feature Gain* (`Canonical Train tr4`)
| Rank | Fitur | Gain (%) | Cum (%) | Rank | Fitur | Gain (%) | Cum (%) |
| :---: | :--- | :---: | :---: | :---: | :--- | :---: | :---: |
| `1` | `Range_24H_Ratio` | `8,89%` | `8,89%` | `9` | `MTF_Trend_Align` | `3,45%` | `52,06%` |
| `2` | `Trend_H4_Bull` | `8,87%` | `17,76%` | `10` | `Weekly_Range_Pos` | `3,29%` | `55,35%` |
| `3` | `ATR_Pct` | `7,31%` | `25,07%` | `11` | `H4_Dist_EMA50` | `2,98%` | `58,33%` |
| `4` | `DXY_H4_Trend_Z` | `6,27%` | `31,34%` | `12` | `HTF_H4_H1_Concordance` | `2,90%` | `61,23%` |
| `5` | `Dist_PDH` | `5,00%` | `36,34%` | `13` | `VarRatio_4_16` | `2,72%` | `63,95%` |
| `6` | `Hour_Sin` | `4,89%` | `41,24%` | `14` | `H1_Trend_Strength` | `2,24%` | `66,19%` |
| `7` | `GK_Vol_Ratio` | `3,77%` | `45,01%` | `15` | `Day_Sin` | `2,24%` | `68,43%` |
| `8` | `Macro_Volatility_Regime` | `3,60%` | `48,61%` | — | — | — | — |

### 4.5 Tabel 4.5 Uji Ablasi *Leave-One-Domain-Out (LODO)* Lengkap `5K` & `20K` (`Sim C`)
| Konfigurasi LODO | `5K OvR / F1 / LL` | `5K Sim C (Tr / WR / PnL / PF / DD)` | `20K Sim C (Tr / WR / PnL / PF / DD / MaxL / WinM)` |
| :--- | :---: | :---: | :---: |
| **`All_Features (67F)`** | `0,5489 / 37,19% / 1,0780` | **`288 \| 45,83% \| +$471,95 \| 1,23 \| $139,64`** | **`1.262 \| 43,90% \| +$1.663,93 \| 1,13 \| $446,66 \| 8× \| 10/11`** |
| `Tanpa Pilar DXY (55F)` | `0,5558 / 37,27% / 1,0760` | `297 \| 43,10% \| +$151,85 \| 1,07 \| $131,23` | `1.280 \| 43,28% \| +$886,92 \| 1,07 \| $506,76 \| 9× \| 9/11` |
| `Tanpa Pilar MTF & Rentang (52F)` | `0,5211 / 33,92% / 1,0849` | `318 \| 40,57% \| -$28,94 \| 0,99 \| $223,24` | `1.354 \| 42,10% \| +$462,96 \| 1,03 \| $1.011,71 \| 15× \| 4/11` |
| `Tanpa Pilar Makro & Sesi (57F)` | `0,5177 / 33,67% / 1,0897` | `272 \| 45,96% \| +$426,27 \| 1,20 \| $230,91` | `1.232 \| 43,34% \| +$1.240,00 \| 1,09 \| $606,60 \| 11× \| 7/11` |
| `Tanpa Pilar M15 & SMC (35F)` | `0,5424 / 35,56% / 1,0851` | `287 \| 46,69% \| +$579,58 \| 1,27 \| $160,19` | `1.218 \| 44,09% \| +$2.164,76 \| 1,17 \| $402,89 \| 16× \| 10/11` |

### 4.6 Validasi Multirezim `20K` (4-Fold), Uji Permutasi Terkendali, & *Stress Test* (`Sim C`)
* **Walk-Forward 4-Fold (`20.000` Bar OOS, Jan–Nov 2026; `Fold 4 = Canonical 5K OOS`):** `F1 = +$487,18 (379 tr, 41,95%)`, `F2 = +$223,34 (309 tr, 42,07%)`, `F3 = +$484,50 (293 tr, 46,76%)`, `F4 = +$471,95 (288 tr, 45,83%)` $\rightarrow$ Gabungan `1.262` trade, `WR 43,90%`, **`+$1.663,93`**, `PF 1,13`, `DD $446,66`, `MaxL 8×`, **`10/11` bulan hijau** (Oktober `-$35,89`).
* **Controlled Direction-Permutation Test (`N = 5.000`, stempel waktu entry `1.262` identik & proporsi BUY/SELL dipertahankan):** Permutasi Mean **`-$109,81`** (`Std $874,94`, `95% CI [-$1.884,91, +$1.599,42]`, Maks `+$3.118,01`) $\rightarrow$ `REF-31` (`+$1.663,93`) mengungguli **`98,0%`** permutasi acak (*beat-rate* = `2,00%`, **empirical $p$-value = `0,0202`**).
* **Uji Kejut & *Monte Carlo* (`20K Sim C`):**
  * **`1.5× Wick Shock` (`20K Sim C`):** `1.425` tr, `WR 40,63%`, **`-$92,96` (`PF 0,99`, `DD $1.144,62`)** — dilaporkan jujur sebagai kerentanan model terhadap pelebaran sumbu tajam pada pembukaan bar berikutnya (*next-bar open*).
  * **`Friction $1,00/trade` (`20K Sim C`):** **`+$877,47`** (`WR 43,74%`, `PF 1,07`, `DD $474,79`).
  * **`MC Block-Bootstrap 10.000×` (`$500` modal):** `Win Quarter = 82,75%`, `Median Quarter = +$395,16`, `P95 MaxDD = $660,71`, `Risk of Ruin ($500) = 5,42%`.
* **Data *Unseen* Terbaru (`20–26 Nov 2026`, `Sim C`):**
  * Blok penuh pasca-5K (`387` bar `20–26 Nov`): `35` trade, `WR 48,57%`, **`+$103,89` (`PF 1,32`, `DD $75,99`, `MaxL 5×`)**.
  * Sub-blok murni pasca-buffer (`339` bar `23–26 Nov`): `28` trade, `WR 46,43%`, **`+$60,53` (`PF 1,23`, `DD $75,99`, `MaxL 5×`)**.

---

## 5. Checklist Kesiapan Audit Eksternal (`21 / 21` Item Selesai)
1. **Tahap 1 (Kunci Kebenaran Eksperimen `6/6`):** Unseen `387/339` terekonsiliasi + ledger trade; `Slice Parity = 6,383e-09`; tumpang tindih `Fold 4 = 5K OOS` dinyatakan eksplisit; `Coin-Flip` diganti `Controlled Permutation N=5.000 (p=0,0202)`; 5 lapis aturan (Label vs `SL/TP_base` vs `Dynamic TP` vs `Cooldown/Gate` vs `Sim C`) dipisah tegas; eksekusi kausal utama beralih ke `Sim C (open[t+1] + spread aktual + $0,20 slippage)`.
2. **Tahap 2 (Reproduksibilitas & Anti-Leakage Mandiri `7/7`):** Ekspor penuh matriks `67F` (`5K OOS` & `Train 51.526` `.csv.gz`), data mentah `H1/H4` XAUUSD & DXY + `macro_calendar_events_2024_2026.csv`, skrip `03_Kode_Sumber_Dan_Model_REF31/` 100% mandiri (*zero `scratch.*` / `Auto_Logger` imports*), `verify_audit_numbers.py` & `run_anti_leakage_and_repro_suite.py` (`Prefix Invariance`, `Future Perturbation`, `Missing/Zero`, `Slice Parity`, `NumPy Parity`) dapat dieksekusi penuh secara *offline* dari root paket ekstrak.
3. **Tahap 3 (Sinkronisasi Naskah `.docx` & Dossier `8/8`):** Judul, rumusan masalah/tujuan/manfaat, klaim probabilistik jujur, jejak manual `2026-11-04 08:15:00` + traversal pohon `.pkl` riil, Tabel `4.1–4.6` berbasis `Sim C` + `97F vs 67F` + `LODO 20K`, Daftar Pustaka & sitasi tersinkron (`0` *missing citations*, `0` *phantom cites*), serta `DRAF NASKAH SKRIPSI LENGKAP bersih.docx` + ZIP paket audit terbangun ulang tanpa galat.
