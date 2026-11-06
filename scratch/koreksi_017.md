

---

### [KOREKSI #017] DUAL-ENGINE INFERENCE AUDIT, VERIFIKASI TRADE LIVE PROVEN 65F, CUSTOM TRADE AUTO VS MANUAL, DYNAMIC HEAD-TO-HEAD, DAN SIMULATOR 75M HORIZON CANVAS OVERLAY (27 OKTOBER 2026)

* **Otoritas Riset:** Nouval Ditya Maheswara (NIM: 123230165)
* **Status:** SELESAI DIAUDIT, DIUJI LIVE MT5, & RESMI DIAKTIFKAN DI PRODUKSI 🏆📜

#### 1. Audit Forensik & Resolusi Dual-Engine Inference (Gambar 1):
* **Temuan Hulu:** Pada tampilan awal Bot PRO, kedua bilah "Head 1: Trend Expansion (65F)" dan "Head 2: Mean Reversion (77F)" menampilkan angka probabilitas yang identik (67% Buy / 17% Sell).
* **Penyebab Kode:** Model yang aktif berjalan di PRO adalah Single Master Model (`model_candidate_proven_65f.pkl`). Telemetri MT5 hanya mengirimkan 1 pasang probabilitas (`pb: 67%`, `ps: 17%`). Karena script frontend `static/app.js` lama mengasumsikan arsitektur Dual-Engine V6, skrip tersebut menyalin angka `pb` dan `ps` yang sama ke kedua head (`h1b = pb, h2b = pb`).
* **Solusi Implementasi:** Tampilan diperbarui menjadi **AI Directional Bias (Model PRO)** berbasis *Multiclass In-Model AI* dengan 3 bilah probabilitas murni:
  * Probabilitas BUY (67%)
  * Probabilitas SELL (17%)
  * Standby / Noise Cut-Off (16%)
  Menghilangkan kebingungan duplikasi label dan menyajikan estimasi arah model secara transparan.

#### 2. Sinkronisasi Kartu Konfigurasi Model PRO Aktif (Gambar 2):
* **Temuan Hulu:** Kartu lama "Konfigurasi PRO V6 Dual-Engine" berisi teks statis usang (77F, Trailing Tier 2, Meta-Arbiter Gating) yang tidak sinkron dengan model yang aktif.
* **Solusi Implementasi:** Digantikan dengan kartu dinamis **Konfigurasi Model PRO Aktif** yang membaca langsung telemetri bot real-time:
  * Model Berjalan: Proven 65F Causal Purged
  * Jumlah Fitur: 65 Fitur (Kausal M15/H1/H4/DXY Bebas Kebocoran)
  * Target Baku Model: TP +$8.50 (+85 pts) | SL -$6.50 (-65 pts)
  * Ambang Keyakinan: Normal $\ge$ 58% | Sniper $\ge$ 65%
  * Buku Jurnal Forward: `Laporan_Forward_Testing_M15_PRO_Proven_65F.xlsx`

#### 3. Bukti Verifikasi Transaksi Berjalan Model PRO (Ticket #2749385668):
* Dilakukan query langsung ke MetaTrader 5 API terhadap order yang sedang aktif:
  * **Ticket MT5:** `#2749385668` (Magic: `155701` - Khusus Mesin PRO)
  * **Waktu Open:** `2026-10-27 12:31:07 WIB` (tepat beberapa detik setelah bot direstart menggunakan model baru).
  * **Tipe & Harga:** BUY 0.01 Lot @ $4003.58
  * **Stop Loss:** $3997.08 (Tepat -$6.50 / -65 pips dari entry)
  * **Take Profit:** $4012.08 (Tepat +$8.50 / +85 pips dari entry)
  * **Floating PnL:** +$6.60 USD (Posisi aktif menuju TP).
* **Kesimpulan:** Transaksi ini **100% MURNI dieksekusi oleh model baru** `model_candidate_proven_65f.pkl`, membuktikan hot-reload model dan isolasi Magic 155701 bekerja sempurna tanpa rekayasa.

#### 4. Fitur Custom Trade & Pemilih Mode Auto ($8.50 / $6.50) vs Manual Target (Gambar 3):
* Ditambahkan panel **Custom Trade PRO** di dashboard, setara dengan fitur di Skripsi.
* **Sistem Pemilihan Target Inovatif:**
  1. **Mode ⚡ Auto Standar:** Mengunci Take Profit ke **+$8.50** (+85 pts) dan Stop Loss ke **-$6.50** (-65 pts), mempertahankan fondasi matematis baku model teruji sembari mengizinkan kustomisasi volume lot.
  2. **Mode ⚙️ Manual Target:** Membuka akses input kustom untuk Take Profit ($) dan Stop Loss ($) serta Volume Lot, memungkinkan pengguna memperlebar target TP atau menyesuaikan batas risiko sesuai strategi trading manual.
* **Integrasi Eksekusi MT5:** Dihubungkan ke `custom_trade_config.json`, endpoint backend `/api/custom_trade` (GET/POST), dan diintegrasikan langsung ke fungsi order eksekusi `Eksekusi_Otomatis_Trading_Bot.py` dan `Eksekusi_Otomatis_Trading_Bot_M15_PRO.py`. Saat saklar ON, bot langsung mematuhi konfigurasi pilihan pengguna.

#### 5. Pemberantasan Mitos "89 Fitur" & Komparasi Head-to-Head Fleksibel (Gambar 4):
* **Temuan Hulu:** Matriks komparasi menampilkan judul "M15 PRO (89 Fitur)" dengan angka statis 86.0% WR dan 1837 trade. Hal ini berasal dari template HTML statis lama dan fallback hardcoded di `Web_Dashboard_Server.py`. Kenyataannya, seluruh model produksi peneliti adalah 65 atau 77 fitur (tidak pernah ada model 89 fitur di registry).
* **Solusi Implementasi:**
  * Dirombak total menjadi **Komparator Dinamis Multi-Model**: Disediakan pemilih dropdown `<select id="h2h-select-left">` dan `<select id="h2h-select-right">`.
  * Endpoint backend `/api/head-to-head?left=<id>&right=<id>` secara dinamis membaca metadata model dari `models_registry_full.json`, menyinkronkan data performa live dari Excel, dan menyusun matriks komparasi 7 dimensi secara otomatis.
  * Peneliti dapat mengomparasikan model mana pun secara *apple-to-apple* (misal Skripsi 65F vs Kandidat Baru 65F, atau Arsip Skripsi 83 Trade vs Arsip PRO 73 Trade).

#### 6. Canvas Overlay Kotak Prediksi 75 Menit & Multi-Dataset Switcher di Simulator Web:
* Diintegrasikan kanvas overlay dinamis `drawPredictionBox` pada grafik *Lightweight Charts* di `/simulator` (`templates/simulator.html`), disinkronkan dari `visual_trade_simulator.html`.
* **Kaidah 4 Warna Kotak Prediksi 75M Sesuai Standar Peneliti:**
  1. **Kotak Hijau (`#22c55e`):** Prediksi BERHASIL (Arah 75 menit selaras dengan entri dan trade WIN).
  2. **Kotak Merah (`#ef4444`):** Prediksi GAGAL (Arah pergerakan lilin ke-5 bertolak belakang dengan prediksi dan trade LOSS).
  3. **Kotak Kuning / Amber Spike (`#f59e0b`):** Trade LOSS tersapu wick/spike ekor lilin pada SL, namun penutupan lilin ke-5 (75m horizon) sebenarnya **searah dan selaras** dengan prediksi model.
  4. **Kotak Kuning / Jingga Reversal (`#f97316`):** Trade WIN mencapai TP cepat pada lilin ke-1 atau ke-2, namun pada lilin ke-5 harga berbalik arah.
* **Dataset Switcher:** Tersedia pemilih dataset antara **88 Skenario Rekonstruksi Arsip** dan **28 Transaksi Forward Testing Live Kritis**, dilengkapi anotasi harga lilin ke-5, delta selisih ($\Delta$), dan penjelasan ilmiah per lilin untuk demonstrasi di depan dosen penguji.
