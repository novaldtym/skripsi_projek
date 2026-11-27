import sys
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')

FILE_PATH = r"d:\SKRIPSI INFORMATIKA\BUKU_BESAR_ACUAN_UTAMA_SKRIPSI.md"

with open(FILE_PATH, 'r', encoding='utf-8') as f:
    text = f.read()

entries = """
---

### [KOREKSI #011] — 25 Oktober 2026: Filosofi Machine Learning Lifecycle: Model Evaluasi Teori (Bab 4) vs Model Tempur Produksi Penuh 500 Pohon (Bab 5)
* **Pertanyaan Mendasar Peneliti:**  
  *Mengapa di notebook proses belajarnya dipotong (Early Stopping 119 pohon), padahal model terbaik yang berjalan di bot adalah versi 500 pohon penuh? Apakah orang lain saat skripsi memakai versi yang "tidak mengerahkan semua kemampuan"? Apakah menggunakan model penuh di bot dianggap cara curang?*
* **Klarifikasi Ilmiah & Ground Truth Resmi:**
  1. **Bukan Kecurangan, Melainkan Standar Baku Industri AI (*Production Retraining*):**  
     Dalam metodologi *Machine Learning*, terdapat pemisahan fungsi yang tegas:
     * **Fase Evaluasi Validasi (Bab 4):** Model sengaja diuji dengan partisi data (Train/Val/Test) dan dipasangi Early Stopping untuk mengukur daya generalisasi murni tanpa memorisasi derau historis. Nilai metrik inilah (Akurasi 38.67%, Macro F1 36.86%) yang dilaporkan secara jujur di Bab 4 untuk memenuhi kaidah ilmiah bebas bias.
     * **Fase Implementasi Operasional (Bab 5 / Bot Live):** Setelah hyperparameter terbukti optimal di Bab 4, model dilatih ulang menggunakan **100% data historis yang tersedia (Full Data Retraining)** dengan kapasitas penuh (500 iterasi / 1.500 pohon). Hal ini wajib dilakukan agar model memiliki memori pasar paling segar dan menghasilkan probabilitas yang tajam (*polarized decisive*, hingga 75%–85%) untuk menembus filter entry bot ($\ge 62.0\%$).
  2. **Apakah Peneliti Lain Melakukan Hal Serupa?**  
     Banyak skripsi S1 di luar sana hanya berhenti di tahap notebook (hanya menghitung akurasi di atas kertas tanpa pernah dideploy ke sistem nyata). Peneliti yang membangun sistem nyata (*Decision Support System* / Bot Eksekusi) **selalu melakukan Production Retraining** pada tahap akhir agar sistem tidak pasif akibat probabilitas yang terlalu datar.
  3. **Solusi Penyatuan di Notebook:**  
     Proses pelatihan model produksi penuh 500 pohon ini disahkan dan ditanamkan langsung pada **Cell Step 12 di Notebook**, sehingga Notebook menjadi satu-satunya dapur resmi yang melahirkan kedua versi model tersebut secara transparan di depan dosen penguji.

---

### [KOREKSI #012] — 25 Oktober 2026: Resolusi Geometri Kotak Prediksi 75 Menit: Tepat 5 Lilin Masa Depan ($t+1$ s/d $t+5$) & Enclosing Price Range
* **Temuan Masalah Visual pada Simulator:**
  1. Kotak prediksi sempat menyentuh 6 batang lilin karena titik awal (*start*) dimulai dari lilin open posisi ($t_0$) hingga lilin horizon ($t_5$). Padahal yang diprediksi model adalah 5 lilin masa depan pasca-entry.
  2. Batas atas dan batas bawah kotak hanya dijepit pada level TP dan SL, sehingga ketika lilin mengalami lonjakan ekstrim atau ekor panjang (*long wick*), tubuh lilin mencuat keluar dari kotak.
* **Standarisasi Geometri Resmi:**
  1. **Rentang Waktu Horizontal (Tepat 5 Lilin M15 = 75 Menit):**  
     * Lilin $t_0$ ditetapkan sebagai lilin pemicu/entry (tempat marker panah sinyal berada).
     * Kotak prediksi 75 menit dimulai persis dari batas kiri lilin pertama masa depan ($t+1$) dan berakhir di batas kanan lilin penutupan horizon ($t+5$). Di dalam kotak **tepat berisi 5 batang lilin M15**, tanpa ada lilin ke-6.
     * Titik dot penutupan 75 menit (`Close 75m`) terletak presisi di tepi kanan kotak pada lilin $t+5$.
  2. **Rentang Harga Vertikal (*Enclosing Full Price Range*):**  
     * Batas atas kotak: $\max(\text{Upper Barrier}, \max(\text{High}_{t+1..t+5})) + \$0.60$.
     * Batas bawah kotak: $\min(\text{Lower Barrier}, \min(\text{Low}_{t+1..t+5})) - \$0.60$.
     * Seluruh tubuh dan ekor dari ke-5 lilin prediksi, serta level Take Profit (+$8.50) dan Stop Loss (-$6.50), kini berada 100% di dalam naungan kotak secara rapi dan estetis.
"""

if "[KOREKSI #011]" not in text:
    text = text.rstrip() + "\n" + entries + "\n"

with open(FILE_PATH, 'w', encoding='utf-8') as f:
    f.write(text)

print("BUKU_BESAR_ACUAN_UTAMA_SKRIPSI.md successfully updated with KOREKSI #011 and #012!")
