# DOKUMEN REVISI RESMI SEKSI 8: CONTOH HITUNGAN NYATA 1 BAR M15
## Panduan Presentasi & Alur Kerja Model Skripsi LightGBM V5.2 (65 Fitur Balanced)
**Peneliti:** Nouval Ditya Maheswara (NIM: 123230165)  
**Program Studi:** S1 Informatika, UPN "Veteran" Yogyakarta  
**File Excel Terkait:** [`Revisi_Section8_Contoh_Hitungan_Nyata_65F.xlsx`](file:///d:/SKRIPSI%20INFORMATIKA/Revisi_Section8_Contoh_Hitungan_Nyata_65F.xlsx)  
*(Juga tersedia di folder [`03_DATA_DAN_HASIL_EVALUASI/Revisi_Section8_Contoh_Hitungan_Nyata_65F.xlsx`](file:///d:/SKRIPSI%20INFORMATIKA/03_DATA_DAN_HASIL_EVALUASI/Revisi_Section8_Contoh_Hitungan_Nyata_65F.xlsx))*

---

## 1. Rasional dan Latar Belakang Revisi
Pada draf dokumen presentasi sebelumnya, nilai numerik yang disajikan sebagai contoh masih menggunakan data harga emas lama di kisaran **$2,650.00**. Namun, berdasarkan data pengujian pasar riil (*Forward Testing Live*) di broker Exness akun `463897979` pada tanggal **15 Oktober 2026**, harga emas dunia (XAUUSD) telah berada di kisaran **$4,150.00 s/d $4,166.00 USD**.

Untuk menyajikan gambaran sistem yang objektif, transparan, dan dapat dipertanggungjawabkan secara ilmiah di hadapan Dosen Penguji, Seksi 8 kini menyajikan **Tiga Studi Kasus Nyata** yang merefleksikan seluruh spektrum dinamika pasar finansial:
1. **Kasus 1 (Model Berhasil & 75M Selaras — WIN +$8.50):** Menunjukkan presisi prediksi model LightGBM saat konfluensi teknikal, SMC, dan tren makro selaras sempurna hingga menyentuh target *Take Profit* (TP).
2. **Kasus 2 (Model Gagal Prediksi 75M, tapi Tetap Profit via Layer C — WIN +$4.50):** Menunjukkan keunggulan arsitektur 3-Layer skripsi di mana saat pergerakan harga berbalik arah sebelum 75 menit habis, mesin *Layer C (Dynamic Trailing Lock Tier 3)* menyelamatkan posisi dan mengunci keuntungan **+$4.50 USD**.
3. **Kasus 3 (Model Salah Prediksi & 75M Tidak Searah — LOSS -$6.44):** Menunjukkan kejujuran ilmiah bahwa model probabilistik dapat salah arah, sekaligus membuktikan disiplin mesin *Layer C (Fixed Stop Loss -$6.50)* yang membatasi kerugian secara ketat dan melindungi akun dari risiko *margin call*.

---

## 2. Tabel Ringkasan Komparasi Tiga Studi Kasus Nyata (Harga Emas $4,000-an)

| Parameter Evaluasi | Kasus 1: Model Berhasil & 75M Selaras | Kasus 2: Gagal 75M tapi Tetap Profit (Layer C) | Kasus 3: Model Salah & 75M Tidak Searah |
| :--- | :--- | :--- | :--- |
| **Identitas Transaksi MT5** | **Trade #32** (Ticket `#2694356172`) | **Trade #37** (Ticket `#2694963697`) | **Trade #35** (Ticket `#2694740843`) |
| **Waktu Sinyal Lilin (WIB)** | **15 Oktober 2026, 20:15:00 WIB** | **15 Oktober 2026, 21:30:01 WIB** | **15 Oktober 2026, 21:00:00 WIB** |
| **Waktu Bar Server MT5** | 2026-10-15 13:00:00 (Bar Tutup 13:15) | 2026-10-15 14:15:00 (Bar Tutup 14:30) | 2026-10-15 13:45:00 (Bar Tutup 14:00) |
| **Harga Lilin Acuan ($t$)** | Open: 4151.95 \| High: 4157.80<br>Low: 4144.38 \| **Close: 4157.47** | Open: 4148.68 \| High: 4161.94<br>Low: 4144.86 \| **Close: 4156.80** | Open: 4157.61 \| High: 4161.06<br>Low: 4152.09 \| **Close: 4154.74** |
| **Harga Entry Pasar MT5** | **$4,158.092** (BUY 0.01 micro lot) | **$4,157.388** (BUY 0.01 micro lot) | **$4,155.448** (BUY 0.01 micro lot) |
| **SL & TP Awal (Layer C)** | SL: $4,151.590 (-$6.50) \| TP: $4,166.590 (+$8.50) | SL: $4,150.890 (-$6.50) \| TP: $4,165.890 (+$8.50) | SL: $4,149.010 (-$6.50) \| TP: $4,166.510 (+$11.00) |
| **Skor Logit Mentah $F(X_t)$** | **$+0.5928$** (Akumulasi 400 Pohon) | **$+0.4263$** (Akumulasi 400 Pohon) | **$+0.6367$** (Akumulasi 400 Pohon) |
| **Probabilitas $P(\text{BUY})$** | **$64.40\%$** ($P(\text{SELL}) = 35.60\%$) | **$60.50\%$** ($P(\text{SELL}) = 39.50\%$) | **$65.40\%$** ($P(\text{SELL}) = 34.60\%$) |
| **Confidence & Layer B** | **Confidence: 64.40%** ($\ge 60\% \rightarrow$ **LOLOS**) | **Confidence: 60.50%** ($\ge 60\% \rightarrow$ **LOLOS**) | **Confidence: 65.40%** ($\ge 65\% \rightarrow$ **SNIPER BUY**) |
| **Harga Exit Riil MT5** | **$4,166.590** (Pukul 20:17:20 WIB / 2m 20d) | **$4,161.890** (Pukul 21:42:55 WIB / 12m 54d) | **$4,149.010** (Pukul 21:10:15 WIB / 10m 15d) |
| **Realisasi Keuntungan/Rugi** | **+$8.50 USD (WIN)** | **+$4.50 USD (WIN)** | **-$6.44 USD (LOSS)** |
| **Mekanisme Penutupan** | Hit Take Profit (TP Adaptif RRR 1:1.31) | Hit Tier 3 Trailing Lock (+ $4.50 Dikunci) | Hit Stop Loss (Fixed SL -$6.50) |
| **Harga Close 75M ($T+5$)** | **$4,165.970** | **$4,156.810** | **$4,149.000** |
| **Validasi Prediksi 75M** | **BERHASIL (SELARAS 100%)** ($\text{Close}_{75} > \text{Entry}$) | **GAGAL (TIDAK SELARAS)** ($\text{Close}_{75} < \text{Entry}$) | **GAGAL (TIDAK SEARAH)** ($\text{Close}_{75} \ll \text{Entry}$) |
| **Peran Layer C** | Memastikan target keuntungan tereksekusi rapi | **Penyelamat Modal:** Mengunci profit sebelum *dump* | **Disiplin Cut-Loss:** Mencegah kerugian membesar |

---

## 3. Teks Revisi untuk Bagian No. 8 Dokumen Presentasi

Berikut adalah naskah lengkap yang dapat langsung disalin ke **Seksi 8** dokumen `Panduan Presentasi & Alur Kerja Model Skripsi LightGBM V5.2.pdf`:

```text
========================================================================================
8. CONTOH HITUNGAN NYATA 3 KASUS EMPIRIS M15 (UNTUK DIDEMOKAN DI DEPAN DOSEN)
[Studi Kasus Konkret Berdasarkan Forward Testing Live Exness Akun 463897979]
========================================================================================

KASUS 1: PREDIKSI MODEL BERHASIL & HORIZON 75 MENIT SELARAS (TRADE #32)
Simulasi Numerik: Penutupan Lilin XAUUSD M15 pada Harga $4,157.47 (Waktu 20:15 WIB)
1. Kondisi Pasar (Tahap 1 & 2): Emas baru saja melakukan rejection kuat di area support 
   dengan ekor bawah panjang (x2 = 0.5643) dan body padat (x1 = 0.4113). Sistem mendeteksi 
   Bullish Order Block (x14 = 1.0) di zona pantulan Zone B Prox (x34 = 1.0) dengan ruang gerak 
   ke resistensi yang sangat aman (x36 = 1.0). Tren makro H1 & H4 terkonfirmasi Bullish kuat 
   di atas EMA 50 (x57 = 1.0, x60 = 1.0).
2. Akumulasi 400 Pohon (Tahap 3a): Berkat parameter class_weight='balanced' (F0 = 0.00) dan 
   laju belajar eta = 0.02, akumulasi 400 pohon menghasilkan skor Logit F(Xt) = +0.5928.
3. Konversi Sigmoid (Tahap 3b):
   P(BUY)  = 1 / (1 + e^-0.5928) = 1 / (1 + 0.5528) = 0.6440 (64.40%).
   P(SELL) = 1.00 - 0.6440 = 0.3560 (35.60%).
   Confidence = max(64.40%, 35.60%) = 64.40% (>= 60.0% -> Sinyal LOLOS Layer B).
4. Eksekusi Pasar & Hasil 75 Menit (Layer C): Posisi BUY dieksekusi di harga $4,158.092. 
   Dalam 2 menit 20 detik, harga emas melonjak menyentuh Take Profit di $4,166.590 
   (Profit: +$8.50 USD WIN). Pada penutupan lilin ke-5 (menit ke-75), harga emas bertengger 
   di $4,165.970 (> Entry $4,158.092). Model dinyatakan BERHASIL dan SELARAS 100%.

----------------------------------------------------------------------------------------

KASUS 2: PREDIKSI GAGAL 75 MENIT, TETAPI TETAP PROFIT BERKAT PROTEKSI LAYER C (TRADE #37)
Simulasi Numerik: Penutupan Lilin XAUUSD M15 pada Harga $4,156.80 (Waktu 21:30 WIB)
1. Kondisi Pasar (Tahap 1 & 2): Emas membentuk pola bullish rebound (x1 = 0.4753, x14 = 1.0, 
   x57 = 1.0). Namun, terdapat resistensi tersembunyi yang ditandai oleh ekor atas sepanjang 
   30.1% (x3 = 0.3011).
2. Akumulasi 400 Pohon (Tahap 3a): Evaluasi 400 pohon menghasilkan skor Logit yang lebih 
   moderat, yaitu F(Xt) = +0.4263.
3. Konversi Sigmoid (Tahap 3b):
   P(BUY)  = 1 / (1 + e^-0.4263) = 1 / (1 + 0.6529) = 0.6050 (60.50%).
   P(SELL) = 1.00 - 0.6050 = 0.3950 (39.50%).
   Confidence = 60.50% (>= 60.0% -> LOLOS tipis di atas batas seleksi Layer B).
4. Eksekusi Pasar & Penyelamatan Modal (Layer C): Order BUY dieksekusi di harga $4,157.388. 
   Pada menit ke-5 hingga ke-10, harga emas sempat menguat ke puncak $4,164.915 (+ $7.02 floating). 
   Mekanisme Tier 3 Trailing Lock langsung aktif dan menaikkan Stop Loss ke $4,161.890. 
   Saat pasar berbalik arah turun tajam pada menit ke-12, posisi tertutup otomatis di 
   $4,161.890 dan MENGUNCI KEUNTUNGAN BERSIH +$4.50 USD.
5. Evaluasi Kausal 75 Menit: Pada lilin ke-5 (menit ke-75), harga emas anjlok ke $4,156.810 
   (< Entry $4,157.388). Secara horizon 75M, prediksi model GAGAL (TIDAK SELARAS).
   Namun berkat Layer C, posisi tidak berakhir rugi, melainkan tetap untung +$4.50 USD.

----------------------------------------------------------------------------------------

KASUS 3: MODEL SALAH & TIDAK SEARAH, DISIPLIN STOP LOSS LAYER C BEKERJA (TRADE #35)
Simulasi Numerik: Penutupan Lilin XAUUSD M15 pada Harga $4,154.74 (Waktu 21:00 WIB)
1. Kondisi Pasar (Tahap 1 & 2): Emas mencatat candle body ratio 32% (x1 = 0.3202) dengan 
   konfluensi tren makro H1 & H4 masih Bullish (x57 = 1.0, x60 = 1.0). Namun, lilin memiliki 
   ekor atas cukup panjang 38.4% (x3 = 0.3843) yang menandakan adanya aksi jual institusi.
2. Akumulasi 400 Pohon (Tahap 3a): Pohon keputusan menghasilkan skor Logit F(Xt) = +0.6367.
3. Konversi Sigmoid (Tahap 3b):
   P(BUY)  = 1 / (1 + e^-0.6367) = 1 / (1 + 0.5290) = 0.6540 (65.40%).
   P(SELL) = 1.00 - 0.6540 = 0.3460 (34.60%).
   Confidence = 65.40% (>= 65.0% -> Memicu kategori sinyal AI Sniper Buy).
4. Eksekusi Pasar & Dinamika Pembalikan (Layer C): Posisi BUY dieksekusi di harga $4,155.448 
   dengan Stop Loss ketat di $4,149.010 (-$6.50). Beberapa saat setelah posisi terbuka, 
   lonjakan volume penjualan institusional tiba-tiba memicu pembalikan arah tajam (flash drop). 
   Pada menit ke-10, harga emas menabrak batas Stop Loss di $4,149.010, dan posisi otomatis 
   di-cut-loss dengan REALISASI LOSS: -$6.44 USD.
5. Evaluasi Kausal 75 Menit & Signifikansi Akademis: Pada menit ke-75, harga emas tetap tertekan 
   di $4,149.000 (jauh di bawah entry $4,155.448). Prediksi model terbukti SALAH dan TIDAK SEARAH.
   Poin Kritis untuk Sidang: Kasus 3 membuktikan kejujuran ilmiah bahwa model AI probabilistik 
   bisa salah, sekaligus menunjukkan keberhasilan Layer C dalam membatasi kerugian secara 
   terukur (-$6.44 USD) demi melindungi portofolio dari kehancuran fatal (anti-margin call).
========================================================================================
```

---

## 4. Narasi Lisan untuk Presentasi di Hadapan Dosen Penguji

> *"Bapak/Ibu Dosen Penguji yang saya hormati, pada Seksi 8 ini saya membawa **tiga studi kasus nyata** dari pengujian bot live kami di broker Exness dengan harga emas riil saat ini ($4,150-an). Ketiga kasus ini sengaja dipilih untuk merefleksikan seluruh spektrum kemungkinan hasil pasar:
> 
> 1. **Kasus Pertama (Trade #32): Kemenangan Sempurna AI.**  
>    Model memprediksi BUY dengan keyakinan 64.40%, harga langsung melesat dan menyentuh Take Profit di $4,166.590 (+ $8.50 USD) dalam 2 menit. Pada menit ke-75 harga tetap bertahan di atas entry, membuktikan prediksi selaras 100%.
> 
> 2. **Kasus Kedua (Trade #37): Penyelamatan Heroik Modal oleh Layer C.**  
>    Model memprediksi BUY dengan keyakinan 60.50%. Harga sempat naik ke $4,164.915, tetapi di menit ke-75 harga anjlok di bawah entry. Jika bot ini hanya berupa AI naif tanpa Layer C (Buy & Hold 75M), transaksi ini pasti berakhir rugi. Namun berkat **Layer C (Tier 3 Trailing Lock)**, saat profit mencapai +$7.00 di tengah jalan, sistem langsung mengunci SL di +$4.50. Ketika harga berbalik turun, kita tetap pulang membawa keuntungan bersih **+$4.50 USD**.
> 
> 3. **Kasus Ketiga (Trade #35): Kejujuran Ilmiah & Disiplin Stop Loss.**  
>    Model memicu sinyal Sniper BUY (65.40%), namun pasar mengalami flash drop tak terduga. Di menit ke-75 harga anjlok ke $4,149.00, membuktikan prediksi salah dan tidak searah. Namun yang terpenting: **Layer C bekerja tanpa kompromi**. Kerugian langsung dipotong di level Stop Loss (-$6.44 USD), mencegah floating loss berlanjut hingga puluhan dolar.
> 
> *Inilah bukti bahwa skripsi kami tidak hanya merancang model klasifikasi matematis, melainkan membangun sebuah **sistem perdagangan otonom berstandar industri** dengan manajemen risiko yang tangguh."*

---

## 5. Struktur Spreadsheet Excel Terlampir (`Revisi_Section8_Contoh_Hitungan_Nyata_65F.xlsx`)

File Excel telah diperbarui dengan struktur **93 kolom** dan **3 data baris**:

1. **Tab 1: `3_Kasus_Data_Row_65F`**
   - **Row 2:** Header 93 Kolom (`No_Studi_Kasus` s/d `x65_Is_FOMC_Week`).
   - **Row 3:** Kasus 1 (Trade #32, Tiket `#2694356172`, Status 75M: `BERHASIL (SELARAS)`, Hasil: `WIN +$8.50`).
   - **Row 4:** Kasus 2 (Trade #37, Tiket `#2694963697`, Status 75M: `GAGAL (TIDAK SELARAS)`, Hasil: `WIN +$4.50`).
   - **Row 5:** Kasus 3 (Trade #35, Tiket `#2694740843`, Status 75M: `GAGAL (TIDAK SEARAH)`, Hasil: `LOSS -$6.44`).
2. **Tab 2: `Kamus_Kompilasi_65_Fitur`**
   - Menampilkan perbandingan nilai ke-65 fitur untuk Kasus 1, Kasus 2, dan Kasus 3 beserta rumus kausal dan makna akademisnya.
3. **Tab 3: `Naskah_Revisi_Seksi_8`**
   - Naskah siap salin untuk laporan skripsi, slide sidang, maupun revisi dokumen PDF.
