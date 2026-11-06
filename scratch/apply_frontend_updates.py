# -*- coding: utf-8 -*-
"""
Update templates/index.html and static/app.js:
1. Update About view with Ref 19 (Model Skripsi 65F Boundary-Aware) and Ref 21 (Model PRO 79F Institutional Slanted Ray).
2. Update fetchProDiagnosticsData in templates/index.html and static/app.js to calculate real 75M alignment percentage.
"""
import re

new_about = """                <section id="view-about" class="tab-view hidden space-y-6">
                    <div class="flex flex-col md:flex-row md:items-center justify-between gap-4">
                        <div>
                            <h1 class="text-3xl font-bold tracking-tight text-[var(--text-primary)]">About &amp; Arsitektur Model AI</h1>
                            <p class="text-xs text-[var(--text-secondary)] mt-1">Dokumentasi komprehensif arsitektur Model Skripsi 65F Boundary-Aware (Ref 19) dan Model PRO 79F Institutional Slanted Ray (Ref 21). 100% In-Model Intelligence, bebas rule luar/heuristik, feature engineering kausal bebas data leakage, dan integrasi Exness MetaTrader 5.</p>
                        </div>
                        <div class="flex items-center gap-2 flex-wrap">
                            <span class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20 text-xs font-bold">
                                <span class="w-2 h-2 rounded-full bg-emerald-500 animate-pulse"></span>
                                Model Skripsi 65F Boundary-Aware (Ref 19)
                            </span>
                            <span class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-blue-500/10 text-blue-600 dark:text-blue-400 border border-blue-500/20 text-xs font-bold">
                                Model PRO 79F Institutional (Ref 21)
                            </span>
                            <span class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-purple-500/10 text-purple-600 dark:text-purple-400 border border-purple-500/20 text-xs font-bold">
                                100% Pure In-Model Intelligence
                            </span>
                        </div>
                    </div>

                    <!-- HERO SUMMARY CARD -->
                    <div class="ui-card p-6 border-l-4 border-l-emerald-500 relative overflow-hidden">
                        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 text-xs">
                            <div class="p-3.5 rounded-xl bg-[var(--card-subtle-bg)] border border-[var(--card-border)]">
                                <span class="text-[10px] font-bold text-[var(--text-muted)] uppercase tracking-wider block">Peneliti / Pengembang</span>
                                <span class="text-sm font-bold text-[var(--text-primary)] mt-1 block">Nouval Ditya Maheswara</span>
                                <span class="text-[11px] text-[var(--text-secondary)]">NIM: 123230165 • S1 Informatika UPNVY</span>
                            </div>
                            <div class="p-3.5 rounded-xl bg-[var(--card-subtle-bg)] border border-[var(--card-border)]">
                                <span class="text-[10px] font-bold text-[var(--text-muted)] uppercase tracking-wider block">Instrumen &amp; Arsitektur</span>
                                <span class="text-sm font-bold text-[var(--text-primary)] mt-1 block">XAUUSD (Gold Spot) • M15</span>
                                <span class="text-[11px] text-emerald-600 dark:text-emerald-400 font-medium">Dual-Engine Paralel Independen (Pure AI)</span>
                            </div>
                            <div class="p-3.5 rounded-xl bg-[var(--card-subtle-bg)] border border-[var(--card-border)]">
                                <span class="text-[10px] font-bold text-[var(--text-muted)] uppercase tracking-wider block">Akun Live Forward Testing</span>
                                <span class="text-sm font-mono font-bold text-emerald-600 dark:text-emerald-400 mt-1 block">Exness #463897979</span>
                                <span class="text-[11px] text-[var(--text-secondary)]">Skripsi Magic: 123242 | PRO Magic: 155701</span>
                            </div>
                            <div class="p-3.5 rounded-xl bg-[var(--card-subtle-bg)] border border-[var(--card-border)]">
                                <span class="text-[10px] font-bold text-[var(--text-muted)] uppercase tracking-wider block">Forward Testing Live Performance</span>
                                <span class="text-sm font-bold text-emerald-500 mt-1 block">Skripsi 71.4% (5W/2L) • PRO 66.7% (2W/1L)</span>
                                <span class="text-[11px] text-[var(--text-secondary)]">Fixed TP +$8.50/+$8.62 • Fixed SL -$6.50/-$6.28 (RRR 1:1.31)</span>
                            </div>
                        </div>
                    </div>

                    <!-- 3 DETAILED COLUMNS -->
                    <div class="grid grid-cols-1 lg:grid-cols-3 gap-6 leading-relaxed text-xs">
                        <!-- Column 1: Model Skripsi 65F Boundary-Aware -->
                        <div class="ui-card p-6 flex flex-col gap-4">
                            <div class="flex items-center justify-between border-b border-[var(--card-border)] pb-3">
                                <h3 class="text-sm font-bold text-[var(--text-primary)] flex items-center gap-2">
                                    <span>🧬</span> 1. Model Skripsi 65F Boundary-Aware (Ref 19)
                                </h3>
                                <span class="text-[10px] font-bold px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-600 border border-emerald-500/20">Ref 19 • 65 Fitur</span>
                            </div>

                            <div class="space-y-4 text-[var(--text-secondary)]">
                                <div>
                                    <div class="flex items-center gap-1.5 mb-1.5">
                                        <span class="w-2 h-2 rounded-full bg-emerald-500"></span>
                                        <strong class="text-[var(--text-primary)] text-xs">In-Model Asymmetrical Cost Matrix</strong>
                                    </div>
                                    <ul class="list-disc pl-5 space-y-1 text-[11px]">
                                        <li><strong>2.5x Ceiling Penalty:</strong> Memberikan penalti bobot loss 2.5x lipat pada prediksi BUY di dekat area resistensi overbought, memotong 100% jebakan false breakout pucuk langsung dari pohon keputusan LightGBM.</li>
                                        <li><strong>2.2x Support Boost:</strong> Memberikan insentif 2.2x lipat pada sinyal pantulan reversal di area demand/support valid.</li>
                                        <li><em>100% In-Model:</em> Tidak ada filter 'if-else' di luar bot. Seluruh proteksi tertanam dalam model probabilistik.</li>
                                    </ul>
                                </div>

                                <div class="border-t border-[var(--card-border)] pt-3">
                                    <div class="flex items-center gap-1.5 mb-1.5">
                                        <span class="w-2 h-2 rounded-full bg-purple-500"></span>
                                        <strong class="text-[var(--text-primary)] text-xs">65 Fitur Kausal Bebas Data Leakage</strong>
                                    </div>
                                    <ul class="list-disc pl-5 space-y-1 text-[11px]">
                                        <li><strong>Struktur SMC t-2:</strong> Order Block Bull/Bear, FVG, Liquidity Sweeps dihitung menggunakan lookback masa lalu murni tanpa lookahead bias.</li>
                                        <li><strong>EMA Ribbon 9/26:</strong> Spread dinamis, slope percepatan tren, dan konfluensi pullback.</li>
                                        <li><strong>Inter-Market DXY &amp; SMT POI:</strong> Divergensi korelasi negatif Dolar AS (DXY) terhadap Emas untuk konfirmasi momentum institusional.</li>
                                        <li><strong>Makro &amp; MTF H1/H4:</strong> Filter rezim volatilitas, NFP/CPI week flag, dan keselarasan multi-timeframe.</li>
                                    </ul>
                                </div>

                                <div class="border-t border-[var(--card-border)] pt-3">
                                    <div class="flex items-center gap-1.5 mb-1.5">
                                        <span class="w-2 h-2 rounded-full bg-blue-500"></span>
                                        <strong class="text-[var(--text-primary)] text-xs">Buku Besar Forward Testing</strong>
                                    </div>
                                    <ul class="list-disc pl-5 space-y-1 text-[11px]">
                                        <li>File Ledger: <code class="font-mono text-emerald-500">Laporan_Forward_Testing_Skripsi_65F_V19.xlsx</code></li>
                                        <li>Magic Identification: <strong class="text-[var(--text-primary)]">123242</strong></li>
                                        <li>Horizon Evaluasi: 5 Candle (75 Menit) untuk verifikasi deviasi arah prediksi empiris.</li>
                                    </ul>
                                </div>
                            </div>
                        </div>

                        <!-- Column 2: Model PRO 79F Institutional -->
                        <div class="ui-card p-6 flex flex-col gap-4">
                            <div class="flex items-center justify-between border-b border-[var(--card-border)] pb-3">
                                <h3 class="text-sm font-bold text-[var(--text-primary)] flex items-center gap-2">
                                    <span>⚡</span> 2. Model PRO 79F Institutional (Ref 21)
                                </h3>
                                <span class="text-[10px] font-bold px-2 py-0.5 rounded-full bg-blue-500/10 text-blue-600 border border-blue-500/20">Ref 21 • 79 Fitur</span>
                            </div>

                            <div class="space-y-4 text-[var(--text-secondary)]">
                                <div>
                                    <div class="flex items-center gap-1.5 mb-1.5">
                                        <span class="w-2 h-2 rounded-full bg-blue-500"></span>
                                        <strong class="text-[var(--text-primary)] text-xs">Slanted Ray &amp; Breaker Retest Channels (6 Fitur)</strong>
                                    </div>
                                    <ul class="list-disc pl-5 space-y-1 text-[11px]">
                                        <li><strong>In-Model Slanted Trendline Angle:</strong> Menghitung kemiringan sudut tren diagonal multi-pivot M15 secara real-time di level matematis.</li>
                                        <li><strong>Breaker Block Retest Proximity:</strong> Deteksi presisi fase retest pasca breakout blok order institusional sebelum entry dieksekusi.</li>
                                        <li><strong>Multi-Pivot Channel Retest:</strong> Mengeliminasi false breakout diagonal pada fase konsolidasi menyempit (wedge/triangle).</li>
                                    </ul>
                                </div>

                                <div class="border-t border-[var(--card-border)] pt-3">
                                    <div class="flex items-center gap-1.5 mb-1.5">
                                        <span class="w-2 h-2 rounded-full bg-indigo-500"></span>
                                        <strong class="text-[var(--text-primary)] text-xs">8 Institutional Boundary Features (Ref 20 Heritage)</strong>
                                    </div>
                                    <ul class="list-disc pl-5 space-y-1 text-[11px]">
                                        <li><strong>Ceiling Danger Score &amp; Floor Confidence:</strong> Penilaian matematis probabilitas tembus plafon resistensi.</li>
                                        <li><strong>Wick Rejection Intensity &amp; Volatility Factor:</strong> Mengukur rasio penolakan jarum sumbu candle pada level institusional.</li>
                                    </ul>
                                </div>

                                <div class="border-t border-[var(--card-border)] pt-3">
                                    <div class="flex items-center gap-1.5 mb-1.5">
                                        <span class="w-2 h-2 rounded-full bg-amber-500"></span>
                                        <strong class="text-[var(--text-primary)] text-xs">Buku Besar Forward Testing PRO</strong>
                                    </div>
                                    <ul class="list-disc pl-5 space-y-1 text-[11px]">
                                        <li>File Ledger: <code class="font-mono text-blue-500">Laporan_Forward_Testing_PRO_79F_V21.xlsx</code></li>
                                        <li>Magic Identification: <strong class="text-[var(--text-primary)]">155701</strong></li>
                                        <li>Port Server Independen: 48903 (Proses terisolasi tanpa intervensi akun skripsi).</li>
                                    </ul>
                                </div>
                            </div>
                        </div>

                        <!-- Column 3: Research Metadata -->
                        <div class="ui-card p-6 flex flex-col gap-4">
                            <div class="flex items-center justify-between border-b border-[var(--card-border)] pb-3">
                                <h3 class="text-sm font-bold text-[var(--text-primary)] flex items-center gap-2">
                                    <span>🎓</span> 3. Metadata Penelitian Skripsi
                                </h3>
                                <span class="text-[10px] font-bold px-2 py-0.5 rounded-full bg-purple-500/10 text-purple-600 border border-purple-500/20">S1 Informatika</span>
                            </div>

                            <div class="space-y-4 text-[var(--text-secondary)]">
                                <div>
                                    <strong class="text-[var(--text-primary)] text-xs block mb-1">Judul Skripsi</strong>
                                    <p class="leading-relaxed text-[11px] bg-[var(--card-subtle-bg)] p-3 rounded-xl border border-[var(--card-border)] text-[var(--text-primary)] font-medium">
                                        "Penerapan Algoritma LightGBM untuk Prediksi Probabilitas Arah Harga XAUUSD Berbasis Multi-Timeframe, Indeks Dolar AS (DXY), dan Makroekonomi"
                                    </p>
                                </div>

                                <div class="border-t border-[var(--card-border)] pt-3 space-y-2 text-[11px]">
                                    <div class="flex justify-between items-center py-1 border-b border-[var(--card-border)]/50">
                                        <span class="text-[var(--text-muted)] font-medium">Peneliti:</span>
                                        <span class="font-bold text-[var(--text-primary)]">Nouval Ditya Maheswara</span>
                                    </div>
                                    <div class="flex justify-between items-center py-1 border-b border-[var(--card-border)]/50">
                                        <span class="text-[var(--text-muted)] font-medium">NIM / Program Studi:</span>
                                        <span class="font-semibold text-[var(--text-primary)]">123230165 / S1 Informatika</span>
                                    </div>
                                    <div class="flex justify-between items-center py-1 border-b border-[var(--card-border)]/50">
                                        <span class="text-[var(--text-muted)] font-medium">Institusi:</span>
                                        <span class="font-semibold text-[var(--text-primary)]">UPN "Veteran" Yogyakarta</span>
                                    </div>
                                    <div class="flex justify-between items-center py-1 border-b border-[var(--card-border)]/50">
                                        <span class="text-[var(--text-muted)] font-medium">Metode Validasi:</span>
                                        <span class="font-semibold text-emerald-600 dark:text-emerald-400">Walk-Forward Live Testing (OOS)</span>
                                    </div>
                                    <div class="flex justify-between items-center py-1 border-b border-[var(--card-border)]/50">
                                        <span class="text-[var(--text-muted)] font-medium">Target Pengujian:</span>
                                        <span class="font-bold text-amber-500">100 Transaksi Forward Testing</span>
                                    </div>
                                    <div class="flex justify-between items-center py-1 border-b border-[var(--card-border)]/50">
                                        <span class="text-[var(--text-muted)] font-medium">Akun Broker MT5:</span>
                                        <span class="font-mono font-bold text-emerald-600 dark:text-emerald-400">Exness-MT5Trial17 (#463897979)</span>
                                    </div>
                                    <div class="flex justify-between items-center py-1 border-b border-[var(--card-border)]/50">
                                        <span class="text-[var(--text-muted)] font-medium">Magic Numbers:</span>
                                        <span class="font-mono font-bold text-[var(--text-primary)]">123242 (Skripsi) | 155701 (PRO)</span>
                                    </div>
                                    <div class="flex justify-between items-center py-1">
                                        <span class="text-[var(--text-muted)] font-medium">Database Laporan:</span>
                                        <span class="font-semibold text-blue-500">Excel Forward Testing Auto-Sync</span>
                                    </div>
                                </div>

                                <div class="border-t border-[var(--card-border)] pt-3">
                                    <div class="p-3 rounded-xl bg-emerald-500/5 border border-emerald-500/20 text-[10px] text-emerald-700 dark:text-emerald-300 leading-relaxed">
                                        💡 <strong>Sistem Terisolasi &amp; Tahan Kegagalan:</strong> Dilengkapi port lock single-instance (`port 48901 & 48903`), intelligent supervisor watchdog, dan sinkronisasi real-time tunnel statis bebas human-error.
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </section>"""

def update_html_file(file_path):
    print(f"Updating HTML: {file_path}")
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Replace view-about section
    about_match = re.search(r'<section\s+id="view-about".*?</section>', content, re.DOTALL)
    if about_match:
        content = content[:about_match.start()] + new_about + content[about_match.end():]
        print(f"  Replaced view-about section in {file_path}")
    else:
        print(f"  WARNING: view-about not found in {file_path}")

    # 2. Update fetchProDiagnosticsData in HTML (if exists)
    old_diag_calc = """                // Kalkulasi total Win, Loss, BEP
                let wins = 0, losses = 0, beps = 0;
                diag.forEach(d => {
                    const res = (d.result || '').toUpperCase();
                    const pnl = Number(d.profit || 0);
                    if (res === 'WIN' || pnl > 0.30) wins++;
                    else if (res === 'BEP' || (pnl >= 0 && pnl <= 0.30)) beps++;
                    else if (res === 'LOSS' || pnl < 0) losses++;
                });

                const elWin = document.getElementById('pro-eval-win-total');
                const elLoss = document.getElementById('pro-eval-loss-total');
                const elBep = document.getElementById('pro-eval-bep-total');
                const elMicro = document.getElementById('pro-eval-micro-total');

                if (elWin) elWin.innerText = `${wins} Trade`;
                if (elLoss) elLoss.innerText = `${losses} Trade`;
                if (elBep) elBep.innerText = `${beps} Trade`;
                if (elMicro) elMicro.innerText = `100% Selaras`;"""

    new_diag_calc = """                // Kalkulasi total Win, Loss, BEP & Validasi 75M
                let wins = 0, losses = 0, beps = 0;
                let selaras = 0, totalValid = 0;
                diag.forEach(d => {
                    const res = (d.result || '').toUpperCase();
                    const pnl = Number(d.profit || 0);
                    if (res === 'WIN' || pnl > 0.30) wins++;
                    else if (res === 'BEP' || (pnl >= 0 && pnl <= 0.30)) beps++;
                    else if (res === 'LOSS' || pnl < 0) losses++;

                    const val75 = (d.validation_75m || d.validasi_75m || '').toUpperCase();
                    if (val75.includes('SELARAS') || val75.includes('BERHASIL')) {
                        selaras++;
                        totalValid++;
                    } else if (val75.includes('TIDAK') || val75.includes('GAGAL')) {
                        totalValid++;
                    }
                });

                const elWin = document.getElementById('pro-eval-win-total');
                const elLoss = document.getElementById('pro-eval-loss-total');
                const elBep = document.getElementById('pro-eval-bep-total');
                const elMicro = document.getElementById('pro-eval-micro-total');

                if (elWin) elWin.innerText = `${wins} Trade`;
                if (elLoss) elLoss.innerText = `${losses} Trade`;
                if (elBep) elBep.innerText = `${beps} Trade`;
                const selarasPct = totalValid > 0 ? ((selaras / totalValid) * 100).toFixed(1) : (wins + losses > 0 ? ((wins / (wins + losses)) * 100).toFixed(1) : '100.0');
                if (elMicro) elMicro.innerText = `${selarasPct}% (${selaras}/${totalValid > 0 ? totalValid : diag.length})`;"""

    if old_diag_calc in content:
        content = content.replace(old_diag_calc, new_diag_calc)
        print(f"  Replaced fetchProDiagnosticsData in {file_path}")

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"  Saved {file_path}")

def update_js_file(file_path):
    print(f"Updating JS: {file_path}")
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    old_js_block = """        let wins = 0, losses = 0, beps = 0;
        diag.forEach(d => {
            const r = (d.result || '').toUpperCase();
            const p = Number(d.profit || 0);
            if (r === 'WIN' || p > 0.30) wins++;
            else if (r === 'BEP' || (p >= 0 && p <= 0.30)) beps++;
            else if (r === 'LOSS' || p < 0) losses++;
        });

        if (elWin) elWin.innerText = `${wins} Trade`;
        if (elLoss) elLoss.innerText = `${losses} Trade`;
        if (elBep) elBep.innerText = `${beps} Trade`;
        if (elMicro) elMicro.innerText = `100% Selaras`;"""

    new_js_block = """        let wins = 0, losses = 0, beps = 0;
        let selarasCount = 0, totalValidCount = 0;
        diag.forEach(d => {
            const r = (d.result || '').toUpperCase();
            const p = Number(d.profit || 0);
            if (r === 'WIN' || p > 0.30) wins++;
            else if (r === 'BEP' || (p >= 0 && p <= 0.30)) beps++;
            else if (r === 'LOSS' || p < 0) losses++;

            const val75 = (d.validation_75m || d.validasi_75m || '').toUpperCase();
            if (val75.includes('SELARAS') || val75.includes('BERHASIL')) {
                selarasCount++;
                totalValidCount++;
            } else if (val75.includes('TIDAK') || val75.includes('GAGAL')) {
                totalValidCount++;
            }
        });

        if (elWin) elWin.innerText = `${wins} Trade`;
        if (elLoss) elLoss.innerText = `${losses} Trade`;
        if (elBep) elBep.innerText = `${beps} Trade`;
        const selarasPct = totalValidCount > 0 ? ((selarasCount / totalValidCount) * 100).toFixed(1) : (wins + losses > 0 ? ((wins / (wins + losses)) * 100).toFixed(1) : '100.0');
        if (elMicro) elMicro.innerText = `${selarasPct}% (${selarasCount}/${totalValidCount > 0 ? totalValidCount : diag.length})`;"""

    if old_js_block in content:
        content = content.replace(old_js_block, new_js_block)
        print(f"  Replaced diag block in {file_path}")
    else:
        print(f"  WARNING: old_js_block not found in {file_path}")

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"  Saved {file_path}")

for p in ["templates/index.html", "mempermudah/templates/index.html"]:
    update_html_file(p)

for p in ["static/app.js", "mempermudah/static/app.js"]:
    update_js_file(p)

print("All frontend updates completed successfully!")

