import os

path = "BUKU_BESAR_ACUAN_UTAMA_SKRIPSI.md"
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

bad_table = """| Ref ID | ID Model Sistem | Label Tampilan Slide Bar (Short Name) | Total Trade | Saldo Terkini | Status Mesin | Keterangan / Basis Arsitektur |
| :---: | :--- | :--- | :---: | :---: | :---: | :--- |
| **REF-15** | PRO-73F-REALMACRO | [REF-15] PRO 73F Makro Riil | 0 Trade | .00 | **AKTIF PRO** | 73F Real Macro + Institutional Sweep (Proprietary Master) |
| **REF-14** | SKRIPSI-65F-REALMACRO | [REF-14] Skripsi 65F Makro Riil | 0 Trade | .00 | **AKTIF SKRIPSI** | 65F Real Macro Kausal M15 (Backbone Resmi S1 Skripsi) |
| **REF-13** | PRO-73F-GEOM-CHAMP | [REF-13] PRO 73F Monolitik | 12 Trade | .02 | STANDBY | Benchmark PRO Monolitik 73F (7W 5L, WR 58.33%) |
| **REF-12** | SKRIPSI-65F-PATHDEP | [REF-12] Skripsi 65F Monolitik | 11 Trade | .81 | STANDBY | Benchmark Skripsi Monolitik 65F (6W 5L, WR 54.55%) |
| **REF-11** | MASTER-65F-HORIZON32 | [REF-11] Master 65F Horizon 32 | 4 Trade | .92 | STANDBY | Master Causal Purged Horizon 32 |
| **REF-10** | SKRIPSI-65F-OCT23 | [REF-10] Skripsi 65F v5.2 Arsip | 11 Trade | .18 | STANDBY | Arsip Forward Testing Kanonikal 65F v5.2 |
| **REF-09** | PRO-65F-OCT23 | [REF-09] PRO Multi-Thresh | 92 Trade | .89 | STANDBY | Arsip PRO 65F/77F Multi-Threshold |
| **REF-08** | PRO-73F-CHAMPION | [REF-08] PRO 73F Geom Lama | 20 Trade | .92 | STANDBY | Arsip PRO 73F Geometric Master Lama |
| **REF-07** | PRO-54F-CAUSAL-CLEAN | [REF-07] PRO 54F Causal Clean | 20 Trade | .69 | STANDBY | Arsip PRO 54F Causal Clean Zero-Leakage |
| **REF-06** | CANDIDATE-65F-PROVEN | [REF-06] Proven 65F Causal | 5 Trade | .44 | STANDBY | Arsip Kandidat 65F Proven Causal Purged |
| **REF-05** | PRE22-19T-OCT21 | [REF-05] Arsip 19 Trades | 19 Trade | .19 | STANDBY | Arsip 19 Trade Pre-22 Oktober MT5 |
| **REF-04** | PRO-73T-OCT13 | [REF-04] Arsip 73 Trades PRO | 73 Trade | .52 | STANDBY | Arsip 73 Trade PRO 1319 Oktober 2026 |
| **REF-03** | SKRIPSI-83T-OCT14 | [REF-03] Arsip 83 Trades Skripsi | 83 Trade | .77 | STANDBY | Arsip 83 Trade Skripsi 1419 Oktober 2026 |
| **REF-02** | PURE100-72T-OCT08 | [REF-02] Arsip 72 Trades Pure 100 | 72 Trade | .18 | STANDBY | Arsip 72 Trade Pure 100 Forward Testing SMC |
| **REF-01** | ARGON-FOCAL-RISK | [REF-01] Argon Focal Riset | 1 Trade | .50 | STANDBY | Riset Model Argon Focal Loss & Dynamic Barrier |"""

good_table = """| Ref ID | ID Model Sistem | Label Tampilan Slide Bar (Short Name) | Total Trade | Saldo Terkini | Status Mesin | Keterangan / Basis Arsitektur |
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
| **REF-01** | `ARGON-FOCAL-RISK` | `[REF-01] Argon Focal Riset` | 1 Trade | $493.50 | STANDBY | Riset Model Argon Focal Loss & Dynamic Barrier |"""

if bad_table in text:
    text = text.replace(bad_table, good_table)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    print("Table updated successfully with proper dollar values!")
else:
    print("Bad table not matched directly.")

