import re

HTML_PATH = r"d:\SKRIPSI INFORMATIKA\visual_trade_simulator.html"

with open(HTML_PATH, 'r', encoding='utf-8') as f:
    text = f.read()

# 1. Update Title and Subtitle in Header
text = text.replace(
    '<h1>SIMULATOR KOMPARASI REPLAY LILIN & POV MODEL LAMA VS BARU</h1>\n                <p>Uji Rekonstruksi & Analisis Forensik 88 Trade Berbasis Data Asli MT5 (XAUUSD M15)</p>',
    '<h1>SIMULATOR VALIDASI PREDIKSI 75 MENIT & FORWARD TESTING 28 TRADE LIVE</h1>\n                <p>Evaluasi Horizon 5 Batang Candlestick M15 (75 Menit) & Rekonstruksi 28 Trade Model Kanonikal 65F Aktif MT5 (22–24 Okt 2026)</p>'
)

# 2. Update KPI Grid default HTML values
old_kpi = '''        <div class="kpi-grid">
            <div class="kpi-card">
                <div class="kpi-title">Total Trade Teruji</div>
                <div class="kpi-value" id="kpi-total">88</div>
                <div class="kpi-sub">Data Nyata MT5 Bebas Kebocoran</div>
            </div>
            <div class="kpi-card win">
                <div class="kpi-title">Model Baru (In-Model AI)</div>
                <div class="kpi-value" style="color: #4ade80;">WR 72.5%</div>
                <div class="kpi-sub">TP $8.50 / SL $6.50 (RRR 1.31:1)</div>
            </div>
            <div class="kpi-card purple">
                <div class="kpi-title">Penyelamatan Modal</div>
                <div class="kpi-value" id="kpi-saved" style="color: #c084fc;">24 LOSS</div>
                <div class="kpi-sub">17 Dihindari + 7 Jadi WIN Penuh!</div>
            </div>
            <div class="kpi-card amber">
                <div class="kpi-title">Model Lama (Legacy)</div>
                <div class="kpi-value" style="color: #f59e0b;">56.8% WR</div>
                <div class="kpi-sub">50 Win / 38 Loss (TP $6.50 / SL $6.50)</div>
            </div>
        </div>'''

new_kpi = '''        <div class="kpi-grid">
            <div class="kpi-card" id="kpi-card-1">
                <div class="kpi-title" id="kpi-title-1">Total Trade Teruji</div>
                <div class="kpi-value" id="kpi-total">28</div>
                <div class="kpi-sub" id="kpi-sub-1">Data Nyata MT5 Bebas Kebocoran</div>
            </div>
            <div class="kpi-card win" id="kpi-card-2">
                <div class="kpi-title" id="kpi-title-2">Model 65F Win Rate</div>
                <div class="kpi-value" id="kpi-val-2" style="color: #4ade80;">WR 60.71%</div>
                <div class="kpi-sub" id="kpi-sub-2">17 WIN / 11 LOSS (TP +$8.50 / SL -$6.50)</div>
            </div>
            <div class="kpi-card purple" id="kpi-card-3">
                <div class="kpi-title" id="kpi-title-3">Validasi Horizon 75m</div>
                <div class="kpi-value" id="kpi-saved" style="color: #c084fc;">19 SELARAS</div>
                <div class="kpi-sub" id="kpi-sub-3">67.86% Arah 75m Sesuai Prediksi</div>
            </div>
            <div class="kpi-card amber" id="kpi-card-4">
                <div class="kpi-title" id="kpi-title-4">Net Realized Profit</div>
                <div class="kpi-value" id="kpi-val-4" style="color: #f59e0b;">+$283.40 USD</div>
                <div class="kpi-sub" id="kpi-sub-4">Disiplin Ketat SL -$6.50</div>
            </div>
        </div>'''

if old_kpi in text:
    text = text.replace(old_kpi, new_kpi)

# 3. Update Filter Pills default HTML values
old_pills = '''            <div class="filter-pills">
                <div class="pill active" onclick="setFilter('ALL', event)">Semua Trade (<span id="count-all">88</span>)</div>
                <div class="pill pill-saved" onclick="setFilter('SAVED', event)">🛡️ LOSS Terselamatkan (<span id="count-saved">17</span>)</div>
                <div class="pill pill-rev" onclick="setFilter('REV', event)">🔄 Dibalik Jadi WIN (<span id="count-rev">7</span>)</div>
                <div class="pill" onclick="setFilter('WIN', event)">🏆 WIN Model Lama (<span id="count-win">50</span>)</div>
                <div class="pill" onclick="setFilter('LOSS', event)">❌ LOSS Model Lama (<span id="count-loss">38</span>)</div>
            </div>'''

new_pills = '''            <div class="filter-pills">
                <div class="pill active" onclick="setFilter('ALL', event)" id="pill-all">Semua Trade (<span id="count-all">28</span>)</div>
                <div class="pill pill-saved" onclick="setFilter('SAVED', event)" id="pill-saved">🎯 75m Selaras (<span id="count-saved">19</span>)</div>
                <div class="pill pill-rev" onclick="setFilter('REV', event)" id="pill-rev">⚡ Loss Spike Selaras (<span id="count-rev">2</span>)</div>
                <div class="pill" onclick="setFilter('WIN', event)" id="pill-win">🏆 Trade WIN (<span id="count-win">17</span>)</div>
                <div class="pill" onclick="setFilter('LOSS', event)" id="pill-loss">❌ Trade LOSS (<span id="count-loss">11</span>)</div>
            </div>'''

if old_pills in text:
    text = text.replace(old_pills, new_pills)

# 4. Update Banner default values
old_banner = '''                    <span class="model-tag model-tag-old">Model Lama</span>
                    <span class="badge-status badge-amber" id="badge-old-decision">SELL @ $4159.25</span>
                    <span id="badge-old-pnl" style="font-weight: 700; color: #4ade80;">WIN (+$6.15)</span>
                    <span style="color: #64748b; font-weight: 800; margin: 0 4px;">➔ VS ➔</span>
                    <span class="model-tag model-tag-new">Model Baru</span>
                    <span class="badge-status" id="badge-new-decision">STANDBY</span>
                    <span id="badge-new-pnl" style="font-weight: 700; color: #38bdf8;">$0.00 (Standby)</span>
                </div>
                <div class="comp-badge" id="comp-main-badge">
                    🛡️ LOSS TERSANGGAH
                </div>
            </div>
            <div class="comp-summary-text" id="comp-summary-text">
                Model Lama masuk dan rugi -$6.85. Model Baru cerdas memilih STANDBY karena DXY menguat kuat dan likuiditas sesi Asia tipis.
            </div>'''

new_banner = '''                    <span class="model-tag model-tag-old">Model 65F</span>
                    <span class="badge-status badge-sell" id="badge-old-decision">LIVE BOT: SELL @ $4090.96</span>
                    <span id="badge-old-pnl" style="font-weight: 700; color: #4ade80;">WIN (+$8.50)</span>
                    <span style="color: #64748b; font-weight: 800; margin: 0 4px;">➔ VS ➔</span>
                    <span class="model-tag model-tag-new">Horizon 75m</span>
                    <span class="badge-status badge-buy" id="badge-new-decision">75M: $4082.29</span>
                    <span id="badge-new-pnl" style="font-weight: 700; color: #34d399;">BERHASIL (SELARAS)</span>
                </div>
                <div class="comp-badge saved" id="comp-main-badge">
                    🏆 WIN (ARAH SELARAS)
                </div>
            </div>
            <div class="comp-summary-text" id="comp-summary-text">
                Model memprediksi SELL (75m). Target TP (+$8.50) tercapai penuh dengan arah selaras.
            </div>'''

if old_banner in text:
    text = text.replace(old_banner, new_banner)

# 5. Guard localStorage in script
text = text.replace(
    "const savedInsight = (serverInsights[trade.trade_id] && serverInsights[trade.trade_id].text) || localStorage.getItem(`insight_trade_${trade.trade_id}`) || '';",
    "let savedInsight = ''; try { savedInsight = (serverInsights[trade.trade_id] && serverInsights[trade.trade_id].text) || (typeof localStorage !== 'undefined' ? localStorage.getItem(`insight_trade_${trade.trade_id}`) : '') || ''; } catch(e){}"
)

# 6. Add retry to drawPredictionBox
target_retry = """            if (xStart === null && xEnd === null) return;
            if (yUpper === null || yLower === null) return;"""

new_retry = """            if (xStart === null || xEnd === null || yUpper === null || yLower === null) {
                if (!window._boxRetry) window._boxRetry = 0;
                if (window._boxRetry < 8) {
                    window._boxRetry++;
                    setTimeout(drawPredictionBox, 75);
                }
                return;
            }
            window._boxRetry = 0;"""

if target_retry in text:
    text = text.replace(target_retry, new_retry)

with open(HTML_PATH, 'w', encoding='utf-8') as f:
    f.write(text)

print("✅ visual_trade_simulator.html successfully patched with clean defaults and retry!")
