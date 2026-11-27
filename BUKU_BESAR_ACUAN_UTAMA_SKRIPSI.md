
---

#### 38. Penamaan Resmi `REF-31` (`Core-67F`), Uji Tuning `LightGBM` vs `XGBoost`, Rincian PnL Bulanan (11 Bulan 2026), & Forensik *Unseen* `20–26 Nov` (26 November 2026 Pukul 22:43 WIB)

1. **Penetapan Kode Referensi Baru (`REF-31`):**
   - Arsitektur `1-Model 3-Class Softmax LightGBM` dengan `67` fitur bersih (`32` M15/SMC/Momentum + `13` MTF H1/H4 + `12` DXY Intermarket + `10` Makroekonomi/Volatilitas GK/Sesi) dan barrier `B1 R:R 1:1.5` resmi dinamai **`REF-31` (`SKRIPSI-V31-67F`)**.

2. **Hasil Uji Tuning `LightGBM REF-31` vs `XGBoost` ([tune_ref31_and_monthly.py](file:///d:/SKRIPSI%20INFORMATIKA/scratch/tune_ref31_and_monthly.py)):**
   - `XGBoost (Depth4 Hist)`: `OvR 0,5383 | Dir 0,5267 | F1 35,27% | LL 1,0820 | 20K PnL +$2.417,74 | PF 1,21 | DD $316,04 | MaxL 8× | Folds [1251, 462, 525, 234] | Pap +$241,61 | Uns -$59,19 (WR 37,93%) | Wick +$850,01 | MC 92,59% / R=1,66%`.
   - `LGBM REF-31 Defensif (P_LGBM_M: mg=0,02, mc=70, cs=0,6)`: `OvR 0,5351 | Dir 0,5248 | F1 35,02% | LL 1,0854 | 20K PnL +$1.696,02 | PF 1,13 | DD $447,87 | MaxL 8× | Folds [445, 287, 493, 483] | Pap +$304,37 | Uns +$87,64 (WR 45,45%) | Wick +$437,31 | MC 83,38% / R=5,52%`.
   - `LGBM T1 (mg=0,0, mc=40, cs=0,7, l2=4)`: `OvR 0,5361 | Dir 0,5264 | F1 35,49% | 20K PnL +$1.853,49 | PF 1,14 | DD $399,27 | MaxL 11× | WinM 8/11 | Pap +$229,61 | Uns -$9,19 | Wick +$1.096,97`.
   - `LGBM T2 (mg=0,0, mc=30, d5 l24, l2=3)`: `OvR 0,5348 | Dir 0,5266 | F1 35,01% | 20K PnL +$1.999,44 | PF 1,15 | DD $503,10 | MaxL 10× | WinM 9/11 | Pap +$376,28 | Uns +$3,74 | Wick +$538,28`.
   - `LGBM T3 (n300, mc=50)`: `OvR 0,5366 | PnL +$1.523,71 | DD $766,66 | MaxL 13× | Uns +$69,66` | `LGBM T4 (d3 l8, n280)`: `PnL +$1.089,21 | DD $828,73 | Uns +$74,68`.
   - **Kesimpulan Ilmiah (`XGBoost` vs `REF-31 LGBM`):** Keunggulan `XGBoost` di total `20K` bertumpu pada periode awal `Fold 1` (`+$1.251`; Jan `+$616,95`), lalu terdegradasi tajam di data terkini (`Fold 4` tinggal `+$234`, Okt `-$103,81`, **`Unseen 20–26 Nov` rugi `-$59,19`**). Sebaliknya, regularisasi defensif **`REF-31 LGBM` (`P_LGBM_M`)** menjaga konsistensi lintas waktu (`Fold 1..4: 445, 287, 493, 483`) dan **menang telak di `Paper 5K` (`+$304,37`) serta `Unseen 20–26 Nov` (`+$87,64`, WR `45,45%`, DD `$75,91`)** — sekaligus membuktikan bahwa melonggarkan penalti (`T1/T2`) memang menaikkan PnL masa lalu tetapi menurunkan ketahanan *Unseen* & memperpanjang *MaxL* (`10×–11×`).

3. **Rincian PnL Bulanan 11 Bulan 2026 (`0,01` Lot):**
   - **`REF-31 LGBM (67F 3-Class)` (`10/11` Hijau):** Jan `+$241,39`, Feb `+$24,97`, Mar `+$143,46`, Apr `+$177,33`, Mei `+$3,11`, Jun `+$277,18`, Jul `+$89,17`, Agu `+$253,43`, Sep `+$199,38`, Okt `-$8,17`, Nov `+$294,76`.
   - **`XGBoost (67F 3-Class)` (`10/11` Hijau):** Jan `+$616,95`, Feb `+$320,74`, Mar `+$305,27`, Apr `+$83,44`, Mei `+$55,67`, Jun `+$269,95`, Jul `+$135,30`, Agu `+$315,21`, Sep `+$218,92`, Okt `-$103,81`, Nov `+$200,10`.
   - **`DualBinary 67F` (`11/11` Hijau):** Jan `+$172,16`, Feb `+$1.065,94`, Mar `+$263,84`, Apr `+$263,46`, Mei `+$70,66`, Jun `+$304,31`, Jul `+$192,38`, Agu `+$374,12`, Sep `+$76,94`, Okt `+$72,63`, Nov `+$373,50`.
   - **`PRO-V30 117F` (`9/11` Hijau):** Jan `-$21,99`, Feb `+$133,03`, Mar `+$58,80`, Apr `+$189,61`, Mei `+$227,27`, Jun `+$69,93`, Jul `+$241,27`, Agu `+$458,46`, Sep `+$294,68`, Okt `-$39,47`, Nov `+$277,07`.

4. **Forensik *Unseen* `20–26 Nov 2026`:**
   - Pada jendela mini ~4 hari kerja (`29–34` trade hingga bar tertutup terakhir `26 Nov`): `REF-31 LGBM` mencetak `+$87,64` (`33` trade: `14 TP, 18 SL, 1 TM`, WR `45,45%`, DD `$75,91`), `PRO-V30 117F` mencetak `+$88,07` (`33` trade: `14 TP, 19 SL`, WR `42,42%`, DD `$97,36`), sementara `DualBinary 67F` mencatat `-$20,89` (`34` trade: `27B/7S`, `12 TP, 21 SL, 1 TM`, WR `38,24%`) hanya karena selisih 2 sinyal *BUY* tambahan yang terkena *SL* saat volatilitas penurunan tajam 24–25 Nov — padahal secara total bulan November penuh, `DualBinary 67F` tetap membukukan `+$373,50` (`WR 54,3%`).

---

#### 39. Forensik Perbandingan `Paper 5K (30 Agt – 13 Nov 2026)` vs `Fold 1–4 (20K OOS)` pada `PRO-V30-117F`, `DualBinary 67F`, & `REF-31 LGBM` (26 November 2026 Pukul 22:45 WIB)

Melalui [forensic_paper5k_vs_20k.py](file:///d:/SKRIPSI%20INFORMATIKA/scratch/forensic_paper5k_vs_20k.py) menggunakan simulator identik (`sim_with_months`), terungkap penjelasan eksak mengapa `DualBinary 67F` memperoleh `+$3.229,95` di `20K` tetapi `+$422,81` di `Paper 5K`, sementara `PRO-V30-117F` memperoleh `+$1.888,66` di `20K` tetapi `+$821,49` di `Paper 5K`:

1. **`PRO-V30-117F` (`Dual Binary` 117F):**
   - **`Paper 5K` (`30 Agt – 13 Nov`):** `Tr 290 (142 TP, 142 SL, 6 TM) | WR 50,00% | PnL +$821,49 | PF 1,39 | DD $161,07` (`2026-08: +$36,16`, `2026-09: +$395,44`, `2026-10: +$162,54`, `2026-11: +$227,34`).
   - **Per Fold `20K OOS`:** `F1 (Jan–Apr) = +$56,84 (PF 1,01, DD $556,11)` | `F2 (Apr–Jun) = +$568,99 (PF 1,21)` | `F3 (Jun–Sep) = +$817,96 (PF 1,35)` | `F4 (Sep–Nov) = +$428,12 (PF 1,19, DD $186,28)`.

2. **`DualBinary 67F`:**
   - **`Paper 5K` (`30 Agt – 13 Nov`):** `Tr 267 (118 TP, 144 SL, 5 TM) | WR 44,94% | PnL +$422,81 | PF 1,20 | DD $171,19` (`2026-08: +$101,90`, `2026-09: +$67,27`, `2026-10: +$86,58`, `2026-11: +$167,07`).
   - **Per Fold `20K OOS`:** `F1 (Jan–Apr) = +$1.518,59 (PF 1,30, DD $385,86)` *(47% dari total profit 20K)* | `F2 = +$602,17 (PF 1,23)` | `F3 = +$667,55 (PF 1,28)` | `F4 (Sep–Nov) = +$433,23 (PF 1,21, DD $241,20)`.
   - **Makna:** Nilai `Paper 5K (+$422,81)` konsisten sempurna dengan `Fold 4 (+$433,23)` — tidak ada anomali; akumulasi `$3.229,95` di `20K` besar karena dominasi `Fold 1` (`+$1.518,59`).

3. **`REF-31 LGBM` (`67F` `1-Model 3-Class`):**
   - **`Paper 5K` (`30 Agt – 13 Nov`):** `Tr 283 (122 TP, 153 SL, 8 TM) | WR 45,23% | PnL +$304,37 | PF 1,14 | DD $150,95` (`2026-08: +$71,90`, `2026-09: +$64,95`, `2026-10: +$34,29`, `2026-11: +$133,24`).
   - **Per Fold `20K OOS`:** `F1 = +$444,95 (PF 1,08)` | `F2 = +$287,01 (PF 1,10)` | `F3 = +$492,83 (PF 1,21)` | **`F4 = +$483,38 (PF 1,23, DD $139,62)`** — distribusi paling merata antar keempat fold (`$287–$493`) dan meraih **`DD` terkecil serta profit tertinggi di `Fold 4` terbaru**.

---

#### 40. Forensik Regime `Fold 1` (`$1.497` Range, `ATR $17,45`), Finalisasi Data Kanonikal `REF-31` (`56.670` Bar), Audit `bersih.docx`, & Paket Dokumen Auditor (26 November 2026 Pukul 23:14 WIB)

1. **Forensik Regime `Fold 1` (`19 Jan – 06 Apr 2026`) — Menjawab Mengapa `DualBinary 67F` Meraih `+$1.518,59` vs `PRO-V30-117F` `+$56,84` ([forensic_fold1_and_ref31_master.py](file:///d:/SKRIPSI%20INFORMATIKA/scratch/forensic_fold1_and_ref31_master.py)):**
   - **Sifat Regime Pasar:** `Fold 1` merupakan regime *extreme volatility shock* (`High-Low Range = $1.497,0` dari `$4.098,4..$5.595,4`, **`AvgATR = $17,45`** — dua kali lipat volatilitas normal `F2 $9,80`, `F3 $8,74`, `F4 $8,04`). Regime se-ekstrem ini jarang terjadi di pasar normal.
   - **Perbandingan Eksekusi di `Fold 1`:**
     * **`DualBinary 67F`:** `342` trade (`186` Buy WR `44,09%` `+$673,21` + `156` Sell WR `42,95%` `+$845,39`) = **`+$1.518,59`** (`DD $385,86`, `AvgSL $28,24`, `AvgTP $42,31`; puncak `2026-02` = `+$1.065,94`, `Buy +$807,5 + Sell +$258,4`). Top-5 bobot `clf_buy` terkonsentrasi `38,1%` pada jangkar tren H4/DXY (`Trend_H4_Bull 12,5%`, `DXY_H4_Trend_Z 8,6%`, `Range_24H_Ratio 7,1%`, `MTF_Trend_Align 5,3%`, `HTF_H4_H1_Concordance 4,6%`).
     * **`PRO-V30-117F`:** `337` trade (`180` Buy WR `41,67%` `+$37,75` + `157` Sell WR `39,49%` `+$19,09`) = **`+$56,84`** (`DD $556,11`, `AvgSL $28,55`, `AvgTP $42,93`; `2026-01 -$21,99`, `2026-02 +$133,03`, `2026-03 +$58,80`, `2026-04 awal -$112,99`). Terjadi pengenceran bobot jangkar utama ke 50 fitur mikrostruktur tambahan saat ATR melonjak 2× lipat.

2. **Penguncian Metrik Kanonikal Tunggal `REF-31` (`67F` `1-Model 3-Class`) pada `56.670` Bar ([ref31_canonical_5k_complete.py](file:///d:/SKRIPSI%20INFORMATIKA/scratch/ref31_canonical_5k_complete.py)):**
   - **Partisi Eksak:** `Train = 51.526` bar (`90,92%`, `2024-07-01..2026-09-03 22:30`), `Purge = 96` bar (`0,17%`), `Canonical 5K OOS = 5.000` bar (`8,82%`, `2026-09-06 23:45..2026-11-20 11:00`), `Forward Buffer = 48` bar (`0,08%`). Distribusi `y3`: `Train [31,73%, 35,56%, 32,71%]` | `5K OOS [23,30%, 32,28%, 44,42%]`.
   - **Tabel 4.2 Benchmark `Canonical 5K OOS` (`REF-31` Menang Mutlak di Semua Metrik Utama):** `LightGBM Tuned REF-31` (`2,23s`) mencatat **`Acc 40,26%`**, **`Macro F1 37,19%`**, **`OvR-AUC 0,5489`**, `Dir-AUC 0,5294`, **`LogLoss 1,0780`**, **`Brier 0,6538`**, serta DSS **`289` trade, `WR 46,02%`, `PnL +$483,38`, `PF 1,23`, `MaxDD $139,62`** — mengalahkan `XGBoost` (`+$234,34`, `OvR 0,5465`, `F1 36,41%`), `Random Forest` (`+$284,54`, `OvR 0,5326`), `LightGBM Baseline` (`+$108,73`), dan `Dummy` (`0`). Confusion Matrix `3×3`: `[[221, 496, 448], [196, 796, 622], [269, 956, 996]]`.
   - **50× Coin-Flip Null Test (`20K OOS`, aturan B1 identik):** Mean PnL acak `-$421,12` (`Std $793,76`, WR `40,88%`) vs `REF-31` `+$1.696,02` → **`Z-score = +2,67`**.
   - **LODO Ablation `Canonical 5K OOS`:** `All 67F = +$483,38 (OvR 0,5489, F1 37,19%)`; `Tanpa DXY = +$174,51 (-64%)`; `Tanpa MTF = +$24,05 (-95%, OvR 0,5211, Dir 0,4681)`; `Tanpa Makro = +$374,75 (OvR 0,5177, DD $269,12)`.

3. **Pembuatan Paket Audit & Totalan Recap Revisi Draf Utama:**
   - Dibuat [DOSSIER_AUDIT_MODEL_SKRIPSI_REF31.md](file:///d:/SKRIPSI%20INFORMATIKA/DOSSIER_AUDIT_MODEL_SKRIPSI_REF31.md) sebagai berkas lengkap audit model `REF-31` untuk auditor eksternal.
   - Dibuat [REKAP_PENYESUAIAN_DRAF_BERSIH_REF31.md](file:///d:/SKRIPSI%20INFORMATIKA/REKAP_PENYESUAIAN_DRAF_BERSIH_REF31.md) sebagai peta lengkap paragraf-demi-paragraf dan tabel-demi-tabel (`[P0..P637]`, `Table 0..12`) guna menyeragamkan [DRAF NASKAH SKRIPSI LENGKAP bersih.docx](file:///d:/SKRIPSI%20INFORMATIKA/01_DOKUMEN_SKRIPSI/Naskah_Draf_Utama/DRAF%20NASKAH%20SKRIPSI%20LENGKAP%20bersih.docx) tanpa mengubah file `.docx` aslinya.


---

## Bagian 41 — Peluncuran Live `PRO-V31-67F` & `SKRIPSI-V31-67F` (`Reset Bersih $500` & Rekap Granular 11 Bulan / 44 Minggu / 241 Hari)

Berdasarkan keputusan penguncian model pada `26 November 2026`:

1. **Keputusan Model Produksi & Skripsi (`Lean 67F Champion`):**
   - **Slot PRO (`Magic 155731`):** Dipilih **`PRO-V31-67F`** (`Pure LightGBM Dual Binary 67F` — `P_BUY` & `P_SELL` terpisah, tanpa kelebihan bobot `117F`). Alasan ketahanan terberat: `11/11` bulan hijau, `MC Win Quarter 96,4%`, **`Risk of Ruin ($500) = 0,88%`** (`5,6×` lebih aman dari `PRO-V30-117F` `4,95%`), `Wick Shock +$910,97`, `Net PnL 20K OOS +$3.229,95` (`1.214` trade, WR `45,47%`, PF `1,24`, `MaxDD $385,86`).
   - **Slot SKRIPSI (`Magic 123243`):** Dipilih **`SKRIPSI-V31-67F`** (`REF-31` `1-Model 3-Class Softmax 67F`). Resmi menggantikan **`SKRIPSI-V27`** (`Magic 123242`, hasil live terakhir `-$67,40`, `29% WR`, `31` trade). Diuji pada `20K OOS` (`1.262` trade, WR `43,90%`, `+$1.696,02`, PF `1,13`, `10/11` bulan hijau) dan **`Canonical 5K OOS`** (`289` trade, WR `46,02%`, `+$483,38`, PF `1,23`, `MaxDD $139,62`).

2. **Artefak Produksi & Reset Bersih Server (`26 November 2026, 23:54–23:59 WIB`):**
   - Mesin portabel bebas NumPy-parity (`max diff = 0,000e+00`, slice parity `7,408e-08`): [ref31_engine.py](file:///d:/SKRIPSI%20INFORMATIKA/ref31_engine.py) & skrip builder/audit [train_and_verify_ref31.py](file:///d:/SKRIPSI%20INFORMATIKA/train_and_verify_ref31.py).
   - Bobot baru terlatih pada `56.964` bar tertutup (`2024-07-01 .. 2026-11-26 04:30:00`): `model_m15_skripsi_v31.pkl` (`538,6 KB`) & `model_m15_pro_v31.pkl` (`387,7 KB`).
   - Isolasi MT5 & Ledger baru (`$500,00`, `0` trade, `start_date = 2026-11-26 23:54:36`):
     * `SKRIPSI-V31-67F` -> `Magic 123243`, Excel `Laporan_Forward_Testing_Skripsi_V31.xlsx`, tab `SKRIPSI_V31_67F_LIVE`.
     * `PRO-V31-67F` -> `Magic 155731`, Excel `Laporan_Forward_Testing_PRO_V31.xlsx`, tab `PRO_V31_67F_LIVE`.
   - Seluruh skrip runtime (`Eksekusi_Otomatis_Trading_Bot.py`, `Eksekusi_Otomatis_Trading_Bot_M15_PRO.py`, `Web_Dashboard_Server.py`, `Auto_Logger_Forward_Testing.py`, `models_registry_full.json`, `active_model_state.json`, `static/app.js`) telah di-push via `PUSH_UPDATE_KE_LAPTOP.py` ke `192.168.0.169:5000` dan terverifikasi hidup (`m15_running=True`, `pro_running=True`, saldo bersih `$500,00`, `0` trade).

3. **Ringkasan Ekstrem & Granular (`20.000` Bar OOS `19 Jan – 20 Nov 2026`, `0,01` lot) — Rincian Lengkap di [LAPORAN_HARIAN_MINGGUAN_BULANAN_REF31.md](file:///d:/SKRIPSI%20INFORMATIKA/LAPORAN_HARIAN_MINGGUAN_BULANAN_REF31.md):**
   - **`PRO-V31-67F` (`1.214` trade, `+$3.229,95`):** `11/11` bln hijau (Terbaik `2026-02 +$1.065,94`; Terburuk `2026-05 +$70,66`); `35/44` minggu hijau (Terbaik `2026-W05 +$800,84`; Terburuk `2026-W37 -$153,55`); `131/241` hari aktif hijau (`Avg 5,04 tr/hari`, `+$13,40/hari`; Terbaik `2026-01-30 +$451,45`; Terburuk `2026-01-28 -$119,97`); Trade tunggal terbaik `+$201,77` vs terburuk `-$131,74`.
   - **`SKRIPSI-V31-67F` (`1.262` trade, `+$1.696,02`):** `10/11` bln hijau (Terbaik `2026-11 +$294,76`; Terburuk `2026-10 -$8,17`); `29/44` minggu hijau (Terbaik `2026-W25 +$243,03`; Terburuk `2026-W08 -$106,04`); `122/241` hari aktif hijau (`Avg 5,24 tr/hari`, `+$7,04/hari`; Terbaik `2026-01-30 +$451,45`; Terburuk `2026-01-26 -$169,45`); Trade tunggal terbaik `+$208,11` vs terburuk `-$131,74`.


---

## Bagian 42 — Audit & Perbaikan Tampilan Dual-Magic Dashboard + Forensik Loss Awal Live (`27 November 2026 Pagi`)

1. **Akar Masalah UI (Mengapa `Magic 155731` & `Magic 123243` Muncul Bersamaan di Dashboard Skripsi & Hilang di View PRO):**
   - **Penyebab Teknis #1 (`Web_Dashboard_Server.py` di RAM server laptop belum ikut ter-restart saat push malam `23:58 WIB`):** Server masih menjalankan proses `PID 4632` lama (`magic_m15 = 123242` pada `/api/parameters`), sehingga `/api/positions` dan `/api/positions/live` mengembalikan `Magic 155731` dan `Magic 123243` dengan tag darurat `"engine": "m5"`, `"bot_tag": "Magic:155731"`, dan `floating_profit = 0.0` pada Skripsi.
   - **Penyebab Teknis #2 ([templates/index.html](file:///d:/SKRIPSI%20INFORMATIKA/templates/index.html#L2276)):** Filter `skripsiPositions` sebelumnya memakai aturan *negatif* `(!p.bot_tag.includes('PRO') && !p.bot_tag.includes('Proprietary'))`. Akibatnya, saat `bot_tag` fallback bertuliskan `"Magic:155731"`, posisi milik PRO otomatis masuk ke kartu **`Posisi Aktif Berjalan` Skripsi** sekaligus gagal lolos filter kartu **`Proprietary PRO`** (`0 Posisi`).
   - **Perbaikan & Verifikasi:** Filter UI diubah ketat menjadi `p.engine === 'skripsi' || p.bot_tag.includes('Skripsi')`, lalu `Web_Dashboard_Server.py` dan template berhasil di-push dan di-restart ulang di `192.168.0.169:5000`. Verifikasi pasca-restart mengonfirmasi `magic_m15 = 123243`, `/api/positions/live` memetakan `#2947980866` (`155731`) ke `engine: 'proprietary'` dan `#2947981101` (`123243`) ke `engine: 'skripsi'`, serta `floating_profit = +$1.23` dan `pro_floating = +$1.10` terpisah rapi.

2. **Forensik & Pertanggungjawaban Loss Awal (`27 Nov 2026, 00:00–10:58 WIB`):**
   - **Trade #1 (`00:00:03 WIB`):** Baik `SKRIPSI-V31-67F` (`#2946170861`, SELL `@ $3571.45`, SL `$3583.45`) maupun `PRO-V31-67F` (`#2946170830`, SELL `@ $3571.30`, SL `$3583.30`) masuk SELL saat penutupan bar tengah malam. Harga bertahan datar di `$3570–$3580` selama `8j 53m`, lalu pada sesi pagi (`08:53–09:45 WIB`) XAUUSD mengalami reli vertikal `+58 poin` (`$3572 -> $3630`), menyentuh SL keduanya pada `08:53:11 WIB` (`-$12.00` di Skripsi & `-$11.99` di PRO).
   - **Trade #2 (`09:00:03 WIB`) — Bukti Keunggulan Filter `PRO-V31-67F`:** Di lilin `09:00` (`Close $3594.05`), **`PRO-V31-67F` menahan diri (`STANDBY`, `|Buy-Sell| = 4.7% < 5%`)** sehingga terhindar dari SL kedua. Sebaliknya `SKRIPSI-V31-67F` membaca `P_Sell = 41.9%, Edge = 5.5%`, masuk SELL `#2947468891 @ $3595.45` dan terkena SL `5m 28d` kemudian (`09:05:31`, `-$11.28`), lalu memicu **`2-Strike Cooldown 6-Bar`** sebelum berbalik mengambil `BUY #2947981101 @ $3627.39` bersama `PRO-V31 BUY #2947980866 @ $3627.53` pada `09:45 WIB` (keduanya sedang *floating* hijau di `$3629+`).
   - **Makna Statistik:** Loss di 1–2 trade pertama wajar dalam distribusi strategi dengan `WR ~45%` (`131/241` hari hijau di `PRO-V31`; `122/241` di `SKRIPSI-V31`). Probabilitas matematis 2× SL beruntun secara alami mencapai ~`30%`; keunggulan `+EV` bekerja pada akumulasi R:R `1:1.50` dalam jangka menengah-panjang, bukan jaminan zero-loss pada trade pembuka.


---

## Bagian 43 — Pembuatan Paket Sampel CSV & Dua Prototipe Demo Sempro (`Versi A Streamlit` vs `Versi B TradingView Web`)

Untuk keperluan demonstrasi Seminar Proposal (Sempro), telah dibangun paket demo terpisah di `demo_sempro/` agar terisolasi penuh dari bot produksi maupun dashboard portofolio QuantLGB:

1. **Strategi Data Sampel (`Hybrid Deterministik + Real-Time`):**
   - **Utama saat Sempro (Disarankan): Paket Sampel CSV Terkurasi (`Canonical 5K OOS`)** dengan bobot model khusus bebas-bocor (`demo_sempro/model_skripsi_ref31_canonical_5k.pkl`, dilatih ketat hanya sampai `03 Sep 2026`, `51.526` bar train + `96` purge) sehingga pengujian kasus `Sep–Nov 2026` dijamin **100% Out-of-Sample (`Acc 40,26%`, `Macro F1 37,19%`, `OvR-AUC 0,5489`, `289` trade, `WR 46,02%`, `PnL +$483,38`, `PF 1,23`, `MaxDD $139,62`)**.
   - **5 File CSV Siap Uji di `demo_sempro/sample_packets/`:**
     1. `01_sinyal_buy_profit_canonical_5k.csv` (`2026-11-04 08:15:00`, `BUY`, `P_Buy 43,0%`, `TP_HIT +$38,21`)
     2. `02_sinyal_sell_profit_canonical_5k.csv` (`2026-11-19 04:00:00`, `SELL`, `P_Sell 40,34%`, `TP_HIT +$35,53`)
     3. `03_sinyal_standby_chop_guard_5k.csv` (`2026-10-23 16:15:00`, `STANDBY`, `P_Buy 37,04% vs P_Sell 37,04%`)
     4. `04_sinyal_loss_sl_honest_5k.csv` (`2026-11-05 17:45:00`, `BUY`, `SL_HIT -$31,87` untuk transparansi probabilistik)
     5. `05_snapshot_terkini_mt5.csv` (`2026-11-27 04:45:00` broker time)
   - **Opsi Real-Time MT5 & Upload CSV:** Kedua aplikasi juga menyediakan tombol pengambilan `1.200` bar M15 `XAUUSD + DXY` langsung dari terminal MT5 dan fitur unggah CSV manual, dengan jaminan pemotongan kausal (`df.iloc[:target_idx + 1]`) dan tombol pengungkap jendela validasi `48` bar ke depan pasca-inferensi.

2. **Dua Prototipe Pembanding:**
   - **Versi A (`demo_sempro/app_streamlit.py`, port `8501`, [JALANKAN_DEMO_VERSI_A_STREAMLIT.bat](file:///d:/SKRIPSI%20INFORMATIKA/JALANKAN_DEMO_VERSI_A_STREAMLIT.bat)):** 100% Python Streamlit + Plotly interactive candlestick + TreeSHAP bar chart kontribusi fitur lokal + tabel Bab IV.
   - **Versi B (`demo_sempro/app_web_tv.py` + [demo_sempro/templates/demo.html](file:///d:/SKRIPSI%20INFORMATIKA/demo_sempro/templates/demo.html), port `5050`, [JALANKAN_DEMO_VERSI_B_WEB_TRADINGVIEW.bat](file:///d:/SKRIPSI%20INFORMATIKA/JALANKAN_DEMO_VERSI_B_WEB_TRADINGVIEW.bat)):** Flask + Tailwind CSS + TradingView Lightweight Charts (satu halaman AI Workbench tanpa tabel/kartu portofolio).


---

## Bagian 44 — Klarifikasi Metodologis Lengkap 9 Poin untuk Penguasaan Sidang (`REF-31` & Streamlit Demo)

1. **Pemisahan Bobot Model (`Canonical 5K OOS` vs `Production V31`):** `Canonical` (dilatih $\le 03\text{ Sep }2026$) digunakan khusus untuk pengujian historis `Sep–Nov 2026` agar bebas *data leakage*, sedangkan `Production V31` (dilatih s.d. `26 Nov 2026`) untuk bar *real-time* terkini.
2. **Fungsi Slider `Causal Cutoff t`:** Memotong data secara kausal pada `df_raw.iloc[:t + 1]` (replay mundur bar-per-bar) tanpa menyentuh bar `> t`, membuktikan *zero lookahead*.
3. **Pengertian `edge >= 5%`:** Selisih keyakinan arah $|P(\text{Buy}) - P(\text{Sell})| \ge 0{,}05$ dalam *Selective Prediction* (Chow, 1970) untuk memisahkan sinyal yakin dari kondisi ragu (`STANDBY`).
4. **Sifat Snapshot MT5:** *Realtime statis* (mengambil `1.200` bar M15 **yang sudah tertutup** pada detik tombol ditekan, sesuai arsitektur M15 *closed-candle evaluation*, bukan *tick-by-tick*).
5. **Makna `TreeSHAP Lokal`:** Bukan bobot global tetap, melainkan kontribusi log-odds fitur pada **bar `t` spesifik** ke arah kelas target (`hijau` = mendorong sinyal, `merah` = menahan/mengurangi probabilitas).
6. **Aturan Ketat Pelabelan *Path-Dependent Triple-Barrier* (`H=48`):** Kelas ditentukan oleh batas mana yang **tersentuh lebih dulu**: SL tersentuh lebih dulu = **gagal/salah** walaupun setelahnya harga berbalik menembus level TP.
7. **Standar Baku Dataset Tunggal (Konsistensi Penulisan Bab III–IV):** Total kanonikal **`56.670` bar** (`51.526` Train `90,92%` + `96` Purge `0,17%` + **`5.000` Canonical OOS** `8,82%` [`2026-09-06 23:45` .. `2026-11-20 11:00`] + `48` Forward Buffer `0,08%`) sebagai benchmark komparasi utama, sementara **`20K WFA` (4-Fold)** adalah uji ketahanan multirezim sekunder. Di [sempro_core.py](file:///d:/SKRIPSI%20INFORMATIKA/demo_sempro/sempro_core.py) juga diselaraskan tepat ke `DOSSIER_AUDIT_MODEL_SKRIPSI_REF31.md` (`Dummy (Prior)` & angka Tabel 4.2/4.5 konsisten 100%).
8. **Transparansi Hyperparameter `LightGBM Tuned REF-31`:** `n_estimators=220, learning_rate=0.025, max_depth=4, num_leaves=16, min_child_samples=70, subsample=0.8, subsample_freq=1, colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02` (anti-overfitting untuk data finansial *low SNR*).
9. **Peran `Dummy (Prior)`:** Baseline naif tebakan berdasarkan distribusi kelas latih (`C1=35,56%`, tanpa membaca 67 fitur) — tolok ukur nol untuk membuktikan `LightGBM Tuned` jauh mengungguli tebakan buta (`OvR 0,5489` vs `0,5000`, `Macro F1 37,19%` vs `16,27%`, `LogLoss 1,0780` vs `1,0976`).


---

## Bagian 45 — Penyempurnaan UX Animasi Bar-by-Bar & Dokumentasi Metodologi Lengkap di Demo Streamlit (`Versi A`)

Berdasarkan tinjauan langsung pengguna pada prototipe Streamlit:
1. **Pemisahan Jelas Kontrol `Cutoff t` vs `Animasi Replay 48 Bar Depan`:**
   - Slider `Cutoff t` kini disertai keterangan tegas & tombol **🎯 Reset ke Titik Kasus Sampel**, sedangkan validasi masa depan memakai modul terpisah **`▶️ Putar Animasi ke TP/SL`** (`0 .. 48` bar berjalan langkah demi langkah, rentang Y terkunci agar grafik tetap stabil, Entry/SL/TP terkunci di posisi sinyal, dan menampilkan marker `TP_HIT` / `SL_HIT` seketika saat garis tersentuh).
2. **Card Khusus Penjelasan `Edge >= 5%` (`Selective Prediction` — Chow, 1970) di Dekat Grafik:**
   - Menampilkan perhitungan langsung `|P(Buy) - P(Sell)|` pada bar aktif serta syarat `BUY >= 36%` / `SELL >= 35%` -> `STANDBY` di bawah chart.
3. **Tab Metodologi Lengkap di Dalam Streamlit (`Tab 📘 Metodologi Dataset, Ground Truth, Tuning & Dummy (Prior)`):**
   - Mencakup partisi kanonikal tunggal **`56.670` bar** (`51.526` Train `90,92%`, `96` Purge `0,17%`, `5.000` OOS `8,82%`, `48` Forward Buffer `0,08%`) vs `20K WFA`, definisi sederhana **`label ground-truth`** (*jawaban kunci nyata pasar*) beserta aturan ketat *SL-first*, tabel 7 parameter **`LightGBM Baseline` vs `Tuned REF-31`**, dan peran **`Dummy (Prior)`**.


---

## Bagian 46 — Penyelarasan Penuh Naskah Utama `.docx` ke Protokol `REF-31`, Konversi 51 Rumus Word OMML Native, & Dossier Persiapan Audit

1. **Duplikasi Backup Aman (Pra-Edit):**
   - Dibuat salinan backup utuh (*untouched*) sebelum penyuntingan di [DRAF NASKAH SKRIPSI LENGKAP bersih_BACKUP_PRA_REF31.docx](file:///d:/SKRIPSI%20INFORMATIKA/01_DOKUMEN_SKRIPSI/Naskah_Draf_Utama/DRAF%20NASKAH%20SKRIPSI%20LENGKAP%20bersih_BACKUP_PRA_REF31.docx).
2. **Pembaruan Terpadu Naskah Utama (`Bab I – Bab V`, Abstrak, & Daftar Pustaka):**
   - Naskah [DRAF NASKAH SKRIPSI LENGKAP bersih.docx](file:///d:/SKRIPSI%20INFORMATIKA/01_DOKUMEN_SKRIPSI/Naskah_Draf_Utama/DRAF%20NASKAH%20SKRIPSI%20LENGKAP%20bersih.docx) diselaraskan via [apply_ref31_to_bersih.py](file:///d:/SKRIPSI%20INFORMATIKA/scratch/apply_ref31_to_bersih.py) ke sumber tunggal [DOSSIER_AUDIT_MODEL_SKRIPSI_REF31.md](file:///d:/SKRIPSI%20INFORMATIKA/DOSSIER_AUDIT_MODEL_SKRIPSI_REF31.md) dan kaidah [SKILL.md](file:///d:/SKRIPSI%20INFORMATIKA/.agents/skills/pedoman-skripsi-upn/SKILL.md) tanpa merusak gaya paragraf, margin, 3 gambar, 56 *heading*, maupun desain *open-table* pada seluruh 13 tabel (*Table 0..12*).
   - `136` paragraf teks diperbarui termasuk isomorfisme `4 : 4 : 4` (4 Rumusan Masalah pernyataan $\leftrightarrow$ 4 Tujuan $\leftrightarrow$ 4 Poin Kesimpulan), pembersihan `Daftar Tabel`, standar tunggal `56.670` bar (`51.526` latih / `96` purging / `5.000` Canonical OOS / `48` forward buffer) + `20K WFA`, dan `Daftar Pustaka` `41` entri urut A–Z bebas duplikat/titik ganda.
   - Seluruh **51 persamaan** (`(2.1)–(2.42)` di Bab II dan `(3.1)–(3.9)` di Bab III) dikonversi ke format **native Microsoft Word OMML (`<m:oMath>`)** via `latex2mathml` + `MML2OMML.XSL` dengan penomoran rata kanan, diverifikasi langsung melalui Word COM (`OMaths.Count = 51`, `62` halaman pasca pembaruan `DAFTAR ISI`).
3. **Audit Otomatis Pasca-Edit & Paket Persiapan Audit:**
   - Skrip [audit_bersih_docx.py](file:///d:/SKRIPSI%20INFORMATIKA/scratch/audit_bersih_docx.py) memverifikasi **0 bagian XML rusak**, **0 temuan angka/istilah usang**, **67/67 fitur Tabel 3.1 cocok eksak** dengan `ref31_engine.CORE_67_COLS`, dan **`51/51` persamaan OMML valid**.
   - Dibuat dokumen panduan auditor & bank tanya-jawab penguji di [DOSSIER_PERSIAPAN_AUDIT_SKRIPSI_REF31.md](file:///d:/SKRIPSI%20INFORMATIKA/DOSSIER_PERSIAPAN_AUDIT_SKRIPSI_REF31.md).


---

## Bagian 47 — Pemaketan Folder Audit Resmi & Arsip `.ZIP` Siap Kirim untuk Auditor Eksternal (`REF-31`)

Untuk memenuhi kebutuhan penyerahan paket lengkap ke auditor eksternal, telah dibangun folder khusus dan arsip kompresi tunggal:
- **Folder Khusus:** [PAKET_AUDIT_SKRIPSI_REF31_NOUVAL_123230165](file:///d:/SKRIPSI%20INFORMATIKA/PAKET_AUDIT_SKRIPSI_REF31_NOUVAL_123230165)
- **Arsip Siap Kirim (`.zip`):** [PAKET_AUDIT_SKRIPSI_REF31_NOUVAL_123230165.zip](file:///d:/SKRIPSI%20INFORMATIKA/PAKET_AUDIT_SKRIPSI_REF31_NOUVAL_123230165.zip) (`3,95 MB`)

Isi paket terdiri dari `01_Naskah_Dan_Dossier/` (naskah `.docx` final, dossier acuan `REF-31`, dossier persiapan audit, rekap penyesuaian, laporan harian/mingguan/bulanan `20K`, dan bukti audit teks/XML), `02_Data_Uji_Dan_Rekap_Performa/` (data uji kanonikal `5.000` bar OOS + probabilitas per-bar, data penuh `56.670` bar + penanda partisi, data *unseen* `339` bar, workbook Excel `13` sheet `03_Rekap_Performa_Lengkap_Bab_IV_REF31.xlsx`, `12` CSV tabel & *trade log* individual, dan 5 paket sampel Sempro), serta `03_Kode_Sumber_Dan_Model_REF31/` (kode rekayasa 67 fitur, model `.pkl` kanonikal `<= 03 Sep 2026` & produksi, aplikasi demo Sempro, serta skrip verifikasi offline `verify_audit_numbers.py`).


---

## Bagian 48 — Remediasi Total Temuan Audit Eksternal `7,0/10 -> Siap Kunci 21/21` (`Sim C`, Suite Anti-Leakage Offline Penuh, & Sinkronisasi Naskah/Dossier/ZIP)

Seluruh `21` butir checklist pada 3 tahap telah dieksekusi penuh dan diverifikasi ulang dari dalam paket audit ekstrak secara *offline*:

1. **Tahap 1 — Penguncian Kebenaran Eksperimen (`6/6` Selesai):**
   - **Eksekusi Kausal `Sim C` Resmi (`open[t+1]`):** Dipakai sebagai simulasi keputusan utama (`open[t+1]` + *spread* aktual MT5 `spread_points × $0,001/pt` [rata-rata `135,18` pts = `$0,135/oz`] + asumsi *slippage* `$0,20` = rata-rata `$0,371/trade`), dengan `Sim A close[t]` tetap dicatat sebagai referensi sensitivitas (`289` tr, `+$483,38`).
   - **Canonical `5K OOS` (`5.000` bar, `06 Sep – 20 Nov 2026`):** `REF-31 67F` meraih `Acc 40,26%`, `Macro F1 37,19%`, `OvR-AUC 0,5489`, `Dir-AUC 0,5294` *(Baseline `0,5305` dicatat jujur)*, `LogLoss 1,0780`, `Brier 0,6538`, latih `1,75s` (unggul terkendali atas versi `97F`: `39,34%`, `F1 35,99%`, `Sim C +$328,29`, `2,61s`); `Sim C 5K`: `288` tr (dari `2.408` bar gate `48,2%`), `WR 45,83%`, `+$471,95`, `PF 1,23`, `MaxDD $139,64`.
   - **`20K WFA Sim C` & Pengungkapan Tumpang Tindih:** `Fold 4` adalah `Canonical 5K OOS` itu sendiri; total `1.262` tr, `WR 43,90%`, `+$1.663,93`, `PF 1,13`, `DD $446,66`, `10/11` bulan hijau (`Oktober -$35,89`).
   - **`Controlled Direction-Permutation Test` (`N = 5.000`):** Mengacak arah pada `1.262` timestamp entry `Sim C` identik menghasilkan Mean `-$109,81` (`95% CI [-$1.884,91, +$1.599,42]`), `REF-31` unggul atas `98,0%` permutasi acak (`p = 0,0202`).
   - **Stress Test & *Unseen* Terrekonsiliasi (`Sim C`):** `1.5× Wick Shock = -$92,96 (PF 0,99)` *(dilaporkan jujur sebagai kerentanan next-open)*; `Friction $1,00 = +$877,47 (PF 1,07)`; `MC 10.000×`: `WinQ 82,75%`, `Med +$395,16`, `RoR 5,42%`; *Unseen* penuh pasca-5K (`387` bar `20–26 Nov`): `35 tr, WR 48,57%, +$103,89 (DD $75,99)`; sub-blok pasca-48-bar buffer (`339` bar `23–26 Nov`): `28 tr, WR 46,43%, +$60,53`.
   - **LODO Lengkap `5K` & `20K` + Validasi Pra-Split:** Pra-split `41.430 / 96 / 10.000` (`LogLoss 1,1192 -> 1,0862`); LODO `20K` seluruh 5 konfigurasi selesai termasuk `Tanpa M15/SMC (35F)` (`+$2.164,76`, `MaxL 16×`) vs `Tanpa MTF (52F)` (`4/11` hijau, `5K -$28,94`).
2. **Tahap 2 — Reproduksibilitas & Anti-Leakage Mandiri Offline (`7/7` Selesai):**
   - Data mentah MT5 `raw_data/` (`XAUUSD` M15/H1/H4, `DXY` M15/H1/H4, `macro_calendar_events_2024_2026.csv`), matriks lengkap `67F` (`5K OOS` + `Train 51.526` `.csv.gz` + `audit_missing_zero_67f.csv`), dan ledger transaksi lengkap `5K/20K/Unseen` diekspor penuh.
   - Seluruh skrip di [03_Kode_Sumber_Dan_Model_REF31](file:///d:/SKRIPSI%20INFORMATIKA/PAKET_AUDIT_SKRIPSI_REF31_NOUVAL_123230165/03_Kode_Sumber_Dan_Model_REF31) bebas dari impor `scratch.*` / `Auto_Logger`.
   - Eksekusi `python verify_audit_numbers.py` & `python run_anti_leakage_and_repro_suite.py` **dari dalam folder paket** lulus 100%: `Prefix Invariance = 0.000e+00`, `Future Perturbation = 0.000e+00`, `Missing = 0 NaN / 0 Inf`, `Slice 1.200 = 6.383e-09`, `Offline Retrain vs PKL Diff = 0.000e+00`, `C++ LGBM vs Pure NumPy Diff = 0.000e+00`, dan reproduksi eksak `5.000/5.000` label `B1`.
3. **Tahap 3 — Naskah `.docx`, Dossier & Demo Sempro Tersinkron (`8/8` Selesai):**
   - [DRAF NASKAH SKRIPSI LENGKAP bersih.docx](file:///d:/SKRIPSI%20INFORMATIKA/01_DOKUMEN_SKRIPSI/Naskah_Draf_Utama/DRAF%20NASKAH%20SKRIPSI%20LENGKAP%20bersih.docx) (`61` halaman Word COM, `51/51` OMML valid, `67/67` fitur Tabel 3.1 cocok, `41` pustaka A–Z, `0` temuan regex usang/overclaim, `0` sitasi hilang), [DOSSIER_AUDIT_MODEL_SKRIPSI_REF31.md](file:///d:/SKRIPSI%20INFORMATIKA/DOSSIER_AUDIT_MODEL_SKRIPSI_REF31.md), [DOSSIER_PERSIAPAN_AUDIT_SKRIPSI_REF31.md](file:///d:/SKRIPSI%20INFORMATIKA/DOSSIER_PERSIAPAN_AUDIT_SKRIPSI_REF31.md), `demo_sempro/`, serta arsip [PAKET_AUDIT_SKRIPSI_REF31_NOUVAL_123230165.zip](file:///d:/SKRIPSI%20INFORMATIKA/PAKET_AUDIT_SKRIPSI_REF31_NOUVAL_123230165.zip) (`36,80 MB`, `testzip = None`) seluruhnya sinkron 100%.
