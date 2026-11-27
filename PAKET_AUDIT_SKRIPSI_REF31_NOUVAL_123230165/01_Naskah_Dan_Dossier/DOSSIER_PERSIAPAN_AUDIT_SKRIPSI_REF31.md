# Dossier Persiapan Audit & Sidang Skripsi — `REF-31` (`SKRIPSI-V31-67F`)

**Dokumen Terkait:**
- Naskah Utama Terupdate: [DRAF NASKAH SKRIPSI LENGKAP bersih.docx](file:///d:/SKRIPSI%20INFORMATIKA/01_DOKUMEN_SKRIPSI/Naskah_Draf_Utama/DRAF%20NASKAH%20SKRIPSI%20LENGKAP%20bersih.docx)
- Backup Pra-Revisi (`byte-for-byte untouched`): [DRAF NASKAH SKRIPSI LENGKAP bersih_BACKUP_PRA_REF31.docx](file:///d:/SKRIPSI%20INFORMATIKA/01_DOKUMEN_SKRIPSI/Naskah_Draf_Utama/DRAF%20NASKAH%20SKRIPSI%20LENGKAP%20bersih_BACKUP_PRA_REF31.docx)
- Sumber Kebenaran Tunggal (`Single Source of Truth`): [DOSSIER_AUDIT_MODEL_SKRIPSI_REF31.md](file:///d:/SKRIPSI%20INFORMATIKA/DOSSIER_AUDIT_MODEL_SKRIPSI_REF31.md)
- Skrip Sinkronisasi & Audit Otomatis: [apply_ref31_to_bersih.py](file:///d:/SKRIPSI%20INFORMATIKA/scratch/apply_ref31_to_bersih.py) & [audit_bersih_docx.py](file:///d:/SKRIPSI%20INFORMATIKA/scratch/audit_bersih_docx.py)
- Prototipe Demo Sempro: [app_streamlit.py](file:///d:/SKRIPSI%20INFORMATIKA/demo_sempro/app_streamlit.py) & [app_web_tv.py](file:///d:/SKRIPSI%20INFORMATIKA/demo_sempro/app_web_tv.py)

---

## 1. Ringkasan Bukti Audit Otomatis Pasca-Revisi Naskah (Tahap 3 Selesai)

Pemeriksaan struktural dan konten terhadap `DRAF NASKAH SKRIPSI LENGKAP bersih.docx` setelah sinkronisasi penuh ke protokol **`REF-31`** (`Sim C open[t+1]`) menunjukkan hasil terverifikasi bersih:

| No | Aspek yang Diaudit | Hasil Terverifikasi | Keterangan |
|---|---|---|---|
| 1 | Integritas XML `.docx` & Pembukaan Word | **0 bagian XML rusak (`61 halaman`, `17.874` kata)** | `DAFTAR ISI` dan `Fields` terbarui melalui Word COM tanpa peringatan *repair*. |
| 2 | Margin, Orientasi, Gambar, & Gaya Open-Table | **Utuh (`100%`)** | 3 gambar (`P7`, `P26`, `P395`), 56 *Heading*, dan seluruh 13 tabel (*Table 0..12*) mempertahankan desain asal. |
| 3 | Pemindaian Angka Usang & *Anti-Overclaim Scan* | **`0` temuan usang/berlebih** | Nihil `Hafizh`, `\$1,35/oz`, `50x Coin-Flip`, `Z=+2,67`, `7,408e-08`, `probabilitas terkalibrasi`, `zero leakage mutlak`, `membuktikan signifikansi`, `65 fitur`, `T+5`, atau `\(...\)`. |
| 4 | Persamaan Matematika Native Word (`<m:oMath>`) | **`51 / 51` persamaan valid** | Bab II `(2.1)–(2.42)` dan Bab III `(3.1)–(3.9)` berbasis OMML native utuh. |
| 5 | Sinkronisasi Tabel 3.1 (67 Fitur Kanonikal) | **`67 / 67` cocok eksak (`Exact set match: True`)** | Seluruh nama dan dimensi konsisten dengan `CORE_67_COLS` pada [ref31_engine.py](file:///d:/SKRIPSI%20INFORMATIKA/ref31_engine.py). |
| 6 | Isomorfisme Bab I – Bab V & Sitasi ↔ Pustaka | **`4 : 4 : 4` Tepat \| `0` Sitasi Hilang** | 4 Rumusan Masalah $\leftrightarrow$ 4 Tujuan $\leftrightarrow$ 4 Kesimpulan (`P586–P589`); seluruh sitasi tubuh naskah cocok dengan `41` entri `DAFTAR PUSTAKA` (`A–Z`). |

---

## 2. Matriks Konsistensi Lintas Dokumen (Naskah $\leftrightarrow$ Dossier $\leftrightarrow$ Demo Sempro)

| Komponen Kunci | Standar Tunggal `REF-31` | Lokasi di Naskah `.docx` |
|---|---|---|
| **Total Snapshot & Partisi** | `56.670` bar (`Train 51.526 [90,92%]` + `Purge 96 [0,17%]` + `5K OOS 5.000 [8,82%]` + `Buffer 48 [0,08%]`) + `Unseen 387` (`20–26 Nov`) / `339` pasca-buffer (`23–26 Nov`) | Abstrak, Bab I, Bab III (`P414–P416`), Bab IV (`P551–P552`) |
| **Validasi Tuning Pra-Split** | `Sub-train 41.430`, `Purge 96`, `Sub-val 10.000` (`Apr–Sep 2026`): `LogLoss 1,1192 -> 1,0862`, `Brier 0,6824 -> 0,6594`, `OvR-AUC 0,5281 -> 0,5358` | Bab III (`Tabel 3.5`), Bab IV (`P557`) |
| **Komparasi 5K OOS (`67F` vs `97F`)** | `67F`: `Acc 40,26%`, `F1 37,19%`, `OvR 0,5489`, `Dir 0,5294` (Base `0,5305`), `LL 1,0780`, `Brier 0,6538`, latih `1,75s` vs `97F` (`39,34%`, `F1 35,99%`, `OvR 0,5464`, latih `2,61s`) | Abstrak, Bab IV (`Tabel 4.2`), Bab V (`P587`) |
| **Simulasi DSS Utama (`Sim C open[t+1]`)** | `open[t+1] + spread_pts × $0,001 + $0,20 slip` (rata-rata `$0,371/tr`). `5K OOS`: `288 tr` (dari `2.408` bar gate `48,2%`), `WR 45,83%`, `+$471,95`, `PF 1,23`, `MaxDD $139,64` (ref. `Sim A`: `289 tr`, `+$483,38`) | Abstrak, Bab III (`P510–P513`), Bab IV (`Tabel 4.2, 4.3`) |
| **WFA `20K` & Permutasi Terkendali** | `4 Fold` (`Fold 4 = 5K OOS`): `1.262 tr`, `WR 43,90%`, `+$1.663,93`, `PF 1,13`, `DD $446,66`, `10/11` bulan hijau (`Oktober -$35,89`). Permutasi `N=5.000`: Mean `-$109,81`, beat-rate `2,00%` (`p = 0,0202`) | Bab IV (`Tabel 4.3, 4.6`), Bab V (`P587`) |
| **Uji Ketahanan & *Unseen* (`Sim C`)** | `1.5× Wick Shock`: `-$92,96 (PF 0,99)` *(kerentanan terukur)*; `Friction $1,00`: `+$877,47 (PF 1,07)`; `MC 10.000×`: `WinQ 82,75%`, `Med +$395,16`, `RoR 5,42%`; `Unseen 387b`: `35 tr, WR 48,57%, +$103,89` (`339b`: `28 tr, WR 46,43%, +$60,53`) | Bab IV (`Tabel 4.6`), Bab V (`P587`) |
| **LODO `5K` & `20K` Lengkap** | `All 67F`: `+$471,95 \| 20K +$1.663,93 (10/11)`; `NoDXY 55F`: `+$151,85 \| +$886,92 (9/11)`; `NoMTF 52F`: `-$28,94 \| +$462,96 (4/11)`; `NoMacro 57F`: `+$426,27 \| +$1.240,00 (7/11)`; `NoM15/SMC 35F`: `+$579,58 \| +$2.164,76 (MaxL 16×)` | Bab IV (`Tabel 4.5`), Bab V (`P589`) |
| **Anti-Leakage & Paritas** | `Prefix Invariance = 0,000e+00`, `Future Perturbation = 0,000e+00`, `Missing = 0 NaN / 0 Inf`, `Slice 1.200 = 6,383e-09`, `Pure NumPy = 0,000e+00` | Bab III (`Tabel 3.6`), Bab IV (`Tabel 4.6`), Bab V (`P586`) |

---

## 3. Bank Pertanyaan Kritis Auditor / Penguji & Jawaban Objektif

1. **Mengapa `50× Coin-Flip` lama dan `Sim A close[t]` diganti di revisi akhir ini?**
   - **Jawaban:** Eksekusi pada `close[t]` rentan dikritik mengandung asumsi pengisian instan tanpa jeda eksekusi (*intra-bar fill optimism*). Beralih ke **`Sim C` (`open[t+1]` + *spread* MT5 aktual bar berikutnya + asumsi *slippage* `$0,20`)** menyelaraskan simulasi dengan urutan waktu nyata saat sistem membaca penutupan lilin `t`. Demikian pula, mengacak probabilitas acak `50×` tidak menguji arah murni secara terkontrol; **`Controlled Direction-Permutation Test` (`N = 5.000`)** mengacak arah `BUY/SELL` tepat pada `1.262` stempel waktu entry dan proporsi kelas yang sama persis (`p = 0,0202`).
2. **Mengapa pada uji kejut `1.5× Wick Shock` di `Sim C`, PnL berubah menjadi negatif tipis `-$92,96` (`PF 0,99`)?**
   - **Jawaban:** Pada skenario ekstrem pelebaran *high-low* sebesar `1,5×` dengan kondisi masuk pada pembukaan bar berikutnya (`open[t+1]`), jarak `Zone-SL` ketat (`max(1,2×ZoneSL, $10)`) lebih mudah tersapu oleh pelebaran sumbu *wick* sebelum momentum berkembang (`1.425` transaksi, `WR 40,63%`, tepat di ambang impas `40%` untuk R:R 1:1,5). Kami melaporkan temuan ini secara jujur di Tabel 4.6 dan Bab V sebagai batas ketahanan empiris model terhadap volatilitas sumbu ekstrem.
3. **Mengapa menghilangkan domain `M15 & SMC` (`35F`) justru menaikkan PnL simulasi `5K` & `20K`?**
   - **Jawaban:** Penyetelan tetap mempertahankan domain M15/SMC (`32` fitur) karena pembuangannya memang menaikkan PnL pada jalur transaksi simulasi tertentu, namun sekaligus menurunkan metrik diskriminasi inti (`OvR-AUC` turun `0,5489 -> 0,5424`, `Macro F1` turun `37,19% -> 35,56%`, `LogLoss` memburuk `1,0780 -> 1,0851`) dan menggandakan rentetan kekalahan maksimum (`Max Lose Streak` `8× -> 16×`). Sebaliknya, pembuangan domain **`MTF H1/H4`** terbukti meruntuhkan kinerja secara konsisten (`5K` menjadi rugi `-$28,94` dan bulan hijau `20K` anjlok ke `4/11`).
4. **Mengapa nilai *Slice Parity* dicatat `6,383e-09` (bukan `7,408e-08`)?**
   - **Jawaban:** Nilai `6,383e-09` diukur ulang secara deterministik melalui skrip verifikasi audit offline menggunakan data mentah beku XAUUSD & DXY (`1.200` bar ekor vs batch `57.009` bar s.d. `26 Nov 2026 15:45`) dan masih berada jauh di bawah ambang toleransi numerik *floating-point* `1e-6`.
