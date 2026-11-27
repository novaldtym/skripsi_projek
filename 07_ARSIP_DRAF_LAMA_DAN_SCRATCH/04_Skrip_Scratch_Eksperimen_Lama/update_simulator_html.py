import sys, os
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

with open(r'd:\SKRIPSI INFORMATIKA\visual_trade_simulator.html', 'r', encoding='utf-8') as f:
    html = f.read()

# 1. Tambah script live_trades_28_sim_data.js di head
old_script = '<script src="visual_trade_sim_data.js"></script>'
new_script = '<script src="visual_trade_sim_data.js"></script>\n    <script src="live_trades_28_sim_data.js"></script>'

if old_script in html:
    html = html.replace(old_script, new_script, 1)
    print("✅ Head script import updated.")
else:
    print("⚠️ Could not find visual_trade_sim_data.js script tag")

# 2. Tambah CSS dataset switcher & prediction canvas
css_needle = '/* Top Header */'
dataset_css = """
        /* Dataset Switcher Bar */
        .dataset-switcher-bar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            background: linear-gradient(135deg, rgba(15, 23, 42, 0.95) 0%, rgba(30, 41, 59, 0.9) 100%);
            border: 1px solid #334155;
            border-radius: 12px;
            padding: 12px 18px;
            margin-bottom: 20px;
            flex-wrap: wrap;
            gap: 12px;
        }

        .dataset-btn-group {
            display: flex;
            gap: 10px;
            flex-wrap: wrap;
        }

        .btn-dataset {
            padding: 9px 18px;
            border-radius: 8px;
            font-size: 13px;
            font-weight: 700;
            cursor: pointer;
            background: #1e293b;
            color: var(--text-muted);
            border: 1px solid var(--card-border);
            transition: all 0.2s ease;
            display: inline-flex;
            align-items: center;
            gap: 8px;
        }

        .btn-dataset:hover {
            color: var(--text-main);
            background: #334155;
            border-color: #475569;
        }

        .btn-dataset.active {
            background: linear-gradient(135deg, #0284c7 0%, #2563eb 100%);
            color: white;
            border-color: #38bdf8;
            box-shadow: 0 0 18px rgba(2, 132, 199, 0.4);
        }

        .pulse-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: #22c55e;
            box-shadow: 0 0 8px #22c55e;
            animation: pulse-green 1.5s infinite;
        }

        @keyframes pulse-green {
            0% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(34, 197, 94, 0.7); }
            70% { transform: scale(1); box-shadow: 0 0 0 6px rgba(34, 197, 94, 0); }
            100% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(34, 197, 94, 0); }
        }

        .dataset-info-tag {
            font-size: 12px;
            color: var(--text-muted);
            display: flex;
            align-items: center;
            gap: 6px;
        }

        .horizon-badge-box {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            padding: 4px 10px;
            border-radius: 6px;
            font-size: 12px;
            font-weight: 800;
            letter-spacing: 0.3px;
        }
        .horizon-badge-selaras {
            background: rgba(34, 197, 94, 0.15);
            color: #4ade80;
            border: 1px solid rgba(34, 197, 94, 0.4);
        }
        .horizon-badge-loss-selaras {
            background: rgba(245, 158, 11, 0.15);
            color: #fbbf24;
            border: 1px solid rgba(245, 158, 11, 0.5);
        }
        .horizon-badge-gagal {
            background: rgba(239, 68, 68, 0.15);
            color: #f87171;
            border: 1px solid rgba(239, 68, 68, 0.4);
        }
"""

if css_needle in html:
    html = html.replace(css_needle, dataset_css + "\n        " + css_needle, 1)
    print("✅ CSS styles updated.")

# 3. Tambah Dataset Switcher Bar sebelum KPI Grid
kpi_needle = '<div class="kpi-grid">'
dataset_html = """
        <!-- Dataset Selector Switcher -->
        <div class="dataset-switcher-bar">
            <div class="dataset-btn-group">
                <button class="btn-dataset active" id="btn-ds-live" onclick="switchDataset('LIVE')">
                    <span class="pulse-dot"></span> 🔥 MODEL 65F AKTIF (28 Live Trades MT5)
                </button>
                <button class="btn-dataset" id="btn-ds-archive" onclick="switchDataset('ARCHIVE')">
                    📦 88 TRADE ARSIP (Komparasi Model Lama vs Baru)
                </button>
            </div>
            <div class="dataset-info-tag" id="dataset-info-tag">
                <span>⚡</span> Menampilkan <strong>28 transaksi forward testing live</strong> model 65 fitur kanonikal (22–24 Okt 2026).
            </div>
        </div>
"""

if kpi_needle in html:
    html = html.replace(kpi_needle, dataset_html + "\n        " + kpi_needle, 1)
    print("✅ Dataset Switcher HTML added.")

# 4. Bungkus chart-container dengan canvas overlay
old_chart = '<div id="chart-container"></div>'
new_chart = """<div class="chart-wrapper" style="position: relative; width: 100%; height: 520px; overflow: hidden; border-radius: 8px;">
                    <div id="chart-container" style="width: 100%; height: 100%;"></div>
                    <canvas id="prediction-box-canvas" style="position: absolute; top: 0; left: 0; width: 100%; height: 100%; pointer-events: none; z-index: 5;"></canvas>
                </div>"""

if old_chart in html:
    html = html.replace(old_chart, new_chart, 1)
    print("✅ Chart container wrapped with prediction-box-canvas.")

# 5. Tambah Legend Horizon 75m di chart-legend
old_legend = '<div class="chart-legend" id="legend-baru-row">'
new_legend = """<div class="chart-legend" id="legend-baru-row">
                            <span style="font-weight:800; color:#00e5ff;">Model Baru:</span>
                            <div class="legend-item" id="leg-entry-baru"><div class="legend-dot" style="background: #00e5ff; height:4px;"></div> Entry Baru</div>
                            <div class="legend-item" id="leg-tp-baru"><div class="legend-dot" style="background: #10b981; height:4px;"></div> TP Baru (+85 pts)</div>
                            <div class="legend-item" id="leg-sl-baru"><div class="legend-dot" style="background: #f43f5e; height:4px;"></div> SL Baru (-65 pts)</div>
                            <div class="legend-item" id="leg-box-75m" style="display:inline-flex; align-items:center; gap:6px;">
                                <div style="width:12px; height:12px; border:1.5px dashed #22c55e; background:rgba(34,197,94,0.25); border-radius:2px;"></div>
                                <span style="color:#a7f3d0; font-weight:700;">Kotak Prediksi 75m</span>
                            </div>"""

if old_legend in html:
    html = html.replace(old_legend, new_legend, 1)
    print("✅ Chart legend updated with 75m box indicator.")

with open(r'd:\SKRIPSI INFORMATIKA\visual_trade_simulator.html', 'w', encoding='utf-8') as f:
    f.write(html)

print("📝 Selesai tahap 1 modifikasi visual_trade_simulator.html")
