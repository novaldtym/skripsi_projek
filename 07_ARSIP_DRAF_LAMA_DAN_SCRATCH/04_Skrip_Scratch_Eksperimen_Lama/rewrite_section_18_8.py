path = "BUKU_BESAR_ACUAN_UTAMA_SKRIPSI.md"
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

idx = text.find("### 18.8")
if idx != -1:
    text = text[:idx]

section_18_8 = """### 18.8 Resolusi Pemisahan Data Riil, Pemulihan File Monolitik, Akun Baru Bebas Bias (Ref 14 & 15), dan Standarisasi Nomenklatur Ref-MDL

#### 1. Akar Masalah Kontaminasi Data (Data Cross-Contamination)
Dalam arsitektur sinkronisasi sebelumnya di `Web_Dashboard_Server.py` dan `Eksekusi_Otomatis_Trading_Bot.py`:
- Model `SKRIPSI-65F-REALMACRO` (Ref 14) dipetakan ke file Excel yang sama dengan `SKRIPSI-65F-PATHDEP` (Ref 12 Monolitik), yaitu `Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx`.
- Model `PRO-73F-REALMACRO` (Ref 15) dipetakan ke file Excel yang sama dengan `PRO-73F-GEOM-CHAMP` (Ref 13 Monolitik), yaitu `Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx`.
- Setiap 10–25 detik, daemon sinkronisasi memindai transaksi MT5 sejak `2026-11-02 00:00:00` dan menumpuk transaksi baru ke file Monolitik yang sama.
- Akibatnya:
  1. File Skripsi Monolitik yang seharusnya berhenti di 11 trade ($518.81 USD) tertumpuk hingga 22 trade ($489.76 USD).
  2. File PRO Monolitik yang seharusnya berhenti di 12 trade ($527.02 USD) tertumpuk hingga 34 trade ($531.67 USD).
  3. Profil model makro baru dan model monolitik di Dashboard menampilkan statistik dan kurva equity yang identik karena membaca sumber data yang sama.

#### 2. Tindakan Rekayasa Isolasi Total (Complete Physical Data Isolation)
Untuk menjamin kejujuran akademis, kebebasan dari bias, dan keterpisahan portofolio:
1. **Pemulihan File Excel Monolitik Asli (Restored to Pristine Benchmark State):**
   - `Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx`: Dipangkas kembali ke baris 1 s/d 12 (1 baris header + 11 trade historis asli periode 2–3 November 2026). Saldo resmi: **$518.81 USD** (Net PnL +$18.81 USD, 6 WIN / 5 LOSS, Win Rate 54.55%, Profit Factor 1.58).
   - `Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx`: Dipangkas kembali ke baris 1 s/d 13 (1 baris header + 12 trade historis asli periode 2–3 November 2026). Saldo resmi: **$527.02 USD** (Net PnL +$27.02 USD, 7 WIN / 5 LOSS, Win Rate 58.33%, Profit Factor 1.83).
2. **Pembuatan File Excel Portofolio Baru Bersih (Fresh Zero-Bias Account):**
   - `Laporan_Forward_Testing_Skripsi_65F_RealMacro.xlsx`: Didedikasikan khusus untuk **[REF-14] Model Skripsi 65F Makro Riil Kausal (Backbone Resmi S1)**. Dimulai dengan saldo awal **$500.00 USD, 0 trade, 0 bias**. Tanggal cut-off filter MT5: `2026-11-04 18:00:00 WIB`.
   - `Laporan_Forward_Testing_PRO_73F_RealMacro.xlsx`: Didedikasikan khusus untuk **[REF-15] Model PRO 73F Institutional Makro Riil (Proprietary Master)**. Dimulai dengan saldo awal **$500.00 USD, 0 trade, 0 bias**. Tanggal cut-off filter MT5: `2026-11-04 18:00:00 WIB`.
3. **Pemisahan Pipeline Kode Eksekusi & Server:**
   - `Eksekusi_Otomatis_Trading_Bot.py`: Fungsi `get_active_skripsi_config()` dan `get_skripsi_sync_params()` sepenuhnya memisahkan branch `SKRIPSI-65F-REALMACRO` (`Laporan_Forward_Testing_Skripsi_65F_RealMacro.xlsx`) dari `SKRIPSI-65F-PATHDEP` (`Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx`).
   - `Eksekusi_Otomatis_Trading_Bot_M15_PRO.py`: Fungsi `get_active_pro_config()` memisahkan branch `PRO-73F-REALMACRO` (`Laporan_Forward_Testing_PRO_73F_RealMacro.xlsx`) dari `PRO-73F-GEOM-CHAMP` (`Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx`).
   - `Web_Dashboard_Server.py`: Fungsi `ensure_trades_synced()`, `get_recent_trade_logs()`, `get_portfolio_summary()`, `sync_live_model_trades()`, dan `api_trades()` sepenuhnya memetakan setiap model ID ke file Excel uniknya masing-masing.

#### 3. Standarisasi Nomenklatur Profil Slide Bar: Format Resmi [REF-XX]
Seluruh tombol profil pada slide bar atas (`model-selector-container`), registri model (`models_registry_full.json`), silsilah model (`model_lineage_registry.json`), dan template antarmuka (`templates/index.html`) kini distandarisasi dengan nomor referensi eksplisit:

| Ref ID | ID Model Sistem | Label Tampilan Slide Bar (Short Name) | Total Trade | Saldo Terkini | Status Mesin | Keterangan / Basis Arsitektur |
| :---: | :--- | :--- | :---: | :---: | :---: | :--- |
| **REF-15** | `PRO-73F-REALMACRO` | `[REF-15] PRO 73F Makro Riil` | 0 Trade | $500.00 | **AKTIF PRO** | 73F Real Macro + Institutional Sweep (Proprietary Master) |
| **REF-14** | `SKRIPSI-65F-REALMACRO` | `[REF-14] Skripsi 65F Makro Riil` | 0 Trade | $500.00 | **AKTIF SKRIPSI** | 65F Real Macro Kausal M15 (Backbone Resmi S1 Skripsi) |
| **REF-13** | `PRO-73F-GEOM-CHAMP` | `[REF-13] PRO 73F Monolitik` | 12 Trade | $527.02 | STANDBY | Benchmark PRO Monolitik 73F (7W 5L, WR 58.33%) |
| **REF-12** | `SKRIPSI-65F-PATHDEP` | `[REF-12] Skripsi 65F Monolitik` | 11 Trade | $518.81 | STANDBY | Benchmark Skripsi Monolitik 65F (6W 5L, WR 54.55%) |
| **REF-11** | `MASTER-65F-HORIZON32` | `[REF-11] Master 65F Horizon 32` | 4 Trade | $488.92 | STANDBY | Master Causal Purged Horizon 32 |
| **REF-10** | `SKRIPSI-65F-OCT23` | `[REF-10] Skripsi 65F v5.2 Arsip` | 11 Trade | $486.18 | STANDBY | Arsip Forward Testing Kanonikal 65F v5.2 |
| **REF-09** | `PRO-65F-OCT23` | `[REF-09] PRO Multi-Thresh` | 92 Trade | $512.89 | STANDBY | Arsip PRO 65F/77F Multi-Threshold |
| **REF-08** | `PRO-73F-CHAMPION` | `[REF-08] PRO 73F Geom Lama` | 20 Trade | $515.92 | STANDBY | Arsip PRO 73F Geometric Master Lama |
| **REF-07** | `PRO-54F-CAUSAL-CLEAN` | `[REF-07] PRO 54F Causal Clean` | 20 Trade | $430.69 | STANDBY | Arsip PRO 54F Causal Clean Zero-Leakage |
| **REF-06** | `CANDIDATE-65F-PROVEN` | `[REF-06] Proven 65F Causal` | 5 Trade | $482.44 | STANDBY | Arsip Kandidat 65F Proven Causal Purged |
| **REF-05** | `PRE22-19T-OCT21` | `[REF-05] Arsip 19 Trades` | 19 Trade | $473.19 | STANDBY | Arsip 19 Trade Pre-22 Oktober MT5 |
| **REF-04** | `PRO-73T-OCT13` | `[REF-04] Arsip 73 Trades PRO` | 73 Trade | $483.52 | STANDBY | Arsip 73 Trade PRO 13–19 Oktober 2026 |
| **REF-03** | `SKRIPSI-83T-OCT14` | `[REF-03] Arsip 83 Trades Skripsi` | 83 Trade | $515.77 | STANDBY | Arsip 83 Trade Skripsi 14–19 Oktober 2026 |
| **REF-02** | `PURE100-72T-OCT08` | `[REF-02] Arsip 72 Trades Pure 100` | 72 Trade | $503.18 | STANDBY | Arsip 72 Trade Pure 100 Forward Testing SMC |
| **REF-01** | `ARGON-FOCAL-RISK` | `[REF-01] Argon Focal Riset` | 1 Trade | $493.50 | STANDBY | Riset Model Argon Focal Loss & Dynamic Barrier |
"""

text = text + section_18_8

with open(path, "w", encoding="utf-8") as f:
    f.write(text)

print("[OK] BUKU_BESAR_ACUAN_UTAMA_SKRIPSI.md cleanly written with Section 18.8 and correct dollar values!")

