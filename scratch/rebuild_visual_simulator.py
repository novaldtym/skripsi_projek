import os, sys
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')

HTML_PATH = r"d:\SKRIPSI INFORMATIKA\visual_trade_simulator.html"

# Read original backup or reconstruct clean html
with open(HTML_PATH, 'r', encoding='utf-8') as f:
    raw = f.read()

# Locate style block
style_start = raw.find("<style>")
style_end = raw.find("</style>") + len("</style>")
style_content = raw[style_start:style_end]

# Extract body content between <body> and the last <script>
body_start = raw.find("<body>") + len("<body>")
last_script_start = raw.rfind("<script>")
body_content = raw[body_start:last_script_start]

# Clean up duplicate script in head
clean_head = f'''<!DOCTYPE html>
<html lang="id">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Simulator Komparasi Replay Lilin & POV Model Lama vs Baru | Skripsi Informatika</title>
    <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500;700&display=swap" rel="stylesheet">
    <script src="lightweight-charts.standalone.production.js"></script>
    <script>
        if (typeof LightweightCharts === 'undefined') {{
            document.write('<script src="https://unpkg.com/lightweight-charts@4.1.3/dist/lightweight-charts.standalone.production.js"><\\/script>');
        }}
    </script>
    <script src="visual_trade_sim_data.js"></script>
    <script src="live_trades_28_sim_data.js"></script>
    {style_content}
</head>
<body>'''

# Clean body content duplicate legend if present
clean_body = body_content

# Make sure canvas has z-index 20
if 'id="prediction-box-canvas"' in clean_body:
    clean_body = clean_body.replace(
        'id="prediction-box-canvas" style="position: absolute; top: 0; left: 0; width: 100%; height: 100%; pointer-events: none; z-index: 5;"',
        'id="prediction-box-canvas" style="position: absolute; top: 0; left: 0; width: 100%; height: 100%; pointer-events: none; z-index: 20;"'
    )
    clean_body = clean_body.replace(
        'id="prediction-box-canvas" style="position: absolute; top: 0; left: 0; width: 100%; height: 100%; pointer-events: none; z-index: 10;"',
        'id="prediction-box-canvas" style="position: absolute; top: 0; left: 0; width: 100%; height: 100%; pointer-events: none; z-index: 20;"'
    )

# Clean script implementation
clean_script = '''    <script>
        let chart = null;
        let candleSeries = null;
        let entryPriceLineLama = null, tpPriceLineLama = null, slPriceLineLama = null;
        let entryPriceLineBaru = null, tpPriceLineBaru = null, slPriceLineBaru = null;

        let currentDataset = 'LIVE'; // Default: 'LIVE' (28 Trades) or 'ARCHIVE' (88 Trades)
        let allTrades = [];
        let filteredTrades = [];
        let currentIndex = 0;
        let serverInsights = {};

        function initChart() {
            const container = document.getElementById('chart-container');
            if (!container) return;
            if (typeof LightweightCharts === 'undefined') {
                container.innerHTML = '<div style="display:flex;align-items:center;justify-content:center;height:100%;color:#f87171;font-weight:700;padding:20px;text-align:center;">Library grafik belum termuat.<br>Pastikan berkas lightweight-charts.standalone.production.js ada di direktori yang sama.</div>';
                return;
            }
            container.innerHTML = '';
            const w = container.clientWidth > 100 ? container.clientWidth : 960;
            const h = container.clientHeight > 100 ? container.clientHeight : 520;
            
            chart = LightweightCharts.createChart(container, {
                width: w,
                height: h,
                layout: {
                    background: { color: '#0d131f' },
                    textColor: '#94a3b8',
                },
                grid: {
                    vertLines: { color: 'rgba(30, 41, 59, 0.4)' },
                    horzLines: { color: 'rgba(30, 41, 59, 0.4)' },
                },
                crosshair: {
                    mode: LightweightCharts.CrosshairMode.Normal,
                },
                rightPriceScale: {
                    borderColor: '#1e293b',
                },
                timeScale: {
                    borderColor: '#1e293b',
                    timeVisible: true,
                    secondsVisible: false,
                },
            });

            candleSeries = chart.addCandlestickSeries({
                upColor: '#22c55e',
                downColor: '#ef4444',
                borderVisible: false,
                wickUpColor: '#22c55e',
                wickDownColor: '#ef4444',
            });

            // Re-draw prediction box overlay whenever user zooms or scrolls
            chart.timeScale().subscribeVisibleTimeRangeChange(() => {
                requestAnimationFrame(drawPredictionBox);
            });

            window.addEventListener('resize', () => {
                if (chart && container) {
                    chart.applyOptions({ width: container.clientWidth, height: container.clientHeight });
                    requestAnimationFrame(drawPredictionBox);
                }
            });
        }

        // ==========================================
        // OVERLAY KOTAK PREDIKSI HORIZON 75 MENIT
        // ==========================================
        function drawPredictionBox() {
            const canvas = document.getElementById('prediction-box-canvas');
            const container = document.getElementById('chart-container');
            if (!canvas || !container || !chart || !candleSeries) return;

            const w = container.clientWidth;
            const h = container.clientHeight;
            if (canvas.width !== w || canvas.height !== h) {
                canvas.width = w;
                canvas.height = h;
            }

            const ctx = canvas.getContext('2d');
            ctx.clearRect(0, 0, w, h);

            if (!filteredTrades || filteredTrades.length === 0) return;
            const trade = filteredTrades[currentIndex];
            if (!trade || !trade.prediction_box) return;

            const box = trade.prediction_box;
            if (!box.start_time || !box.end_time) return;

            const xStart = chart.timeScale().timeToCoordinate(box.start_time);
            const xEnd = chart.timeScale().timeToCoordinate(box.end_time);
            const yUpper = candleSeries.priceToCoordinate(box.upper_price);
            const yLower = candleSeries.priceToCoordinate(box.lower_price);
            const yEntry = candleSeries.priceToCoordinate(box.entry_price);
            const yClose75 = box.close_75m ? candleSeries.priceToCoordinate(box.close_75m) : null;

            if (xStart === null && xEnd === null) return;
            if (yUpper === null || yLower === null) return;

            const x1 = (xStart !== null) ? xStart : 0;
            const x2 = (xEnd !== null) ? xEnd : w;
            const minX = Math.min(x1, x2);
            const maxX = Math.max(x1, x2);
            const boxW = Math.max(maxX - minX, 18);
            const minY = Math.min(yUpper, yLower);
            const maxY = Math.max(yUpper, yLower);
            const boxH = Math.max(maxY - minY, 18);

            const isSelaras = box.is_selaras;
            const isLoss = (trade.outcome === 'LOSS' || (trade.model_lama && trade.model_lama.outcome === 'LOSS'));
            const isLossSpike = (isLoss && isSelaras) || (box.status === 'SELARAS_LOSS');

            ctx.save();

            // 1. Fill Kotak Area Transparan
            let fillColor = 'rgba(34, 197, 94, 0.14)';
            let strokeColor = '#22c55e';
            let badgeBg = '#064e3b';
            let badgeBorder = '#22c55e';
            let statusText = '🎯 PREDIKSI 75M: BERHASIL (SELARAS)';

            if (isLossSpike) {
                fillColor = 'rgba(245, 158, 11, 0.18)';
                strokeColor = '#f59e0b';
                badgeBg = '#78350f';
                badgeBorder = '#f59e0b';
                statusText = '⚡ PREDIKSI 75M: ARAH SELARAS (LOSS SPIKE)';
            } else if (!isSelaras) {
                fillColor = 'rgba(239, 68, 68, 0.14)';
                strokeColor = '#ef4444';
                badgeBg = '#7f1d1d';
                badgeBorder = '#ef4444';
                statusText = '❌ PREDIKSI 75M: GAGAL (TIDAK SELARAS)';
            }

            ctx.fillStyle = fillColor;
            ctx.fillRect(minX, minY, boxW, boxH);

            // 2. Garis Batas Kotak Putus-Putus
            ctx.strokeStyle = strokeColor;
            ctx.lineWidth = 2;
            ctx.setLineDash([5, 4]);
            ctx.strokeRect(minX, minY, boxW, boxH);

            // 3. Garis Centerline Harga Entry
            if (yEntry !== null) {
                ctx.beginPath();
                ctx.setLineDash([3, 3]);
                ctx.strokeStyle = 'rgba(255, 255, 255, 0.6)';
                ctx.lineWidth = 1;
                ctx.moveTo(minX, yEntry);
                ctx.lineTo(minX + boxW, yEntry);
                ctx.stroke();
            }

            // 4. Dot Titik Penutupan 75 Menit
            if (yClose75 !== null) {
                ctx.beginPath();
                ctx.setLineDash([]);
                ctx.fillStyle = isSelaras ? '#4ade80' : '#f87171';
                ctx.arc(minX + boxW, yClose75, 5, 0, 2 * Math.PI);
                ctx.fill();
                ctx.strokeStyle = '#ffffff';
                ctx.lineWidth = 1.5;
                ctx.stroke();
            }

            // 5. Header Badge Kotak
            ctx.setLineDash([]);
            ctx.font = 'bold 11px "Plus Jakarta Sans", Inter, sans-serif';
            const textWidth = ctx.measureText(statusText).width;
            const badgeW = textWidth + 20;
            const badgeH = 22;
            const badgeX = Math.max(minX + 4, 10);
            const badgeY = Math.max(minY - badgeH - 4, 10);

            ctx.fillStyle = badgeBg;
            ctx.strokeStyle = badgeBorder;
            ctx.lineWidth = 1.2;
            ctx.beginPath();
            if (ctx.roundRect) {
                ctx.roundRect(badgeX, badgeY, badgeW, badgeH, 4);
            } else {
                ctx.rect(badgeX, badgeY, badgeW, badgeH);
            }
            ctx.fill();
            ctx.stroke();

            ctx.fillStyle = '#ffffff';
            ctx.fillText(statusText, badgeX + 10, badgeY + 15);

            // 6. Label Keterangan Baris Bawah Kotak
            const footerText = `⏳ 5 Candle M15 (75 Menit) | Close 75m: $${box.close_75m ? box.close_75m.toFixed(2) : '-'}`;
            ctx.font = '10px "JetBrains Mono", monospace';
            ctx.fillStyle = 'rgba(255, 255, 255, 0.85)';
            ctx.fillText(footerText, minX + 8, minY + boxH - 8);

            ctx.restore();
        }

        // ==========================================
        // GANTI DATASET: LIVE (28) VS ARSIP (88)
        // ==========================================
        function switchDataset(mode) {
            currentDataset = mode;
            const btnLive = document.getElementById('btn-ds-live');
            const btnArchive = document.getElementById('btn-ds-archive');
            const infoTag = document.getElementById('dataset-info-tag');

            if (mode === 'LIVE') {
                if (btnLive) btnLive.classList.add('active');
                if (btnArchive) btnArchive.classList.remove('active');
                if (infoTag) infoTag.innerHTML = '<span>⚡</span> Menampilkan <strong>28 transaksi forward testing live</strong> model 65 fitur kanonikal aktif (22–24 Okt 2026).';
                
                // Ubah label filter pills untuk Live Mode
                const pAll = document.getElementById('pill-all') || document.querySelectorAll('.filter-pills .pill')[0];
                const pSaved = document.getElementById('pill-saved') || document.querySelectorAll('.filter-pills .pill')[1];
                const pRev = document.getElementById('pill-rev') || document.querySelectorAll('.filter-pills .pill')[2];
                const pWin = document.getElementById('pill-win') || document.querySelectorAll('.filter-pills .pill')[3];
                const pLoss = document.getElementById('pill-loss') || document.querySelectorAll('.filter-pills .pill')[4];

                if (pSaved) pSaved.innerHTML = '🎯 75m Selaras (<span id="count-saved">19</span>)';
                if (pRev) pRev.innerHTML = '⚡ Loss Spike Selaras (<span id="count-rev">2</span>)';
                if (pWin) pWin.innerHTML = '🏆 Trade WIN (<span id="count-win">17</span>)';
                if (pLoss) pLoss.innerHTML = '❌ Trade LOSS (<span id="count-loss">11</span>)';

                // Update KPI Cards Header
                const kpiCards = document.querySelectorAll('.kpi-card');
                if (kpiCards[1]) {
                    kpiCards[1].querySelector('.kpi-title').innerText = 'Model 65F Win Rate';
                    kpiCards[1].querySelector('.kpi-value').innerText = 'WR 60.71%';
                    kpiCards[1].querySelector('.kpi-sub').innerText = '17 WIN / 11 LOSS (TP +$8.50 / SL -$6.50)';
                }
                if (kpiCards[2]) {
                    kpiCards[2].querySelector('.kpi-title').innerText = 'Validasi Horizon 75m';
                    kpiCards[2].querySelector('.kpi-value').innerText = '19 SELARAS';
                    kpiCards[2].querySelector('.kpi-sub').innerText = '67.86% Arah 75m Sesuai Prediksi';
                }
                if (kpiCards[3]) {
                    kpiCards[3].querySelector('.kpi-title').innerText = 'Net Realized Profit';
                    kpiCards[3].querySelector('.kpi-value').innerText = '+$283.40 USD';
                    kpiCards[3].querySelector('.kpi-sub').innerText = 'Disiplin Ketat SL -$6.50';
                }
            } else {
                if (btnLive) btnLive.classList.remove('active');
                if (btnArchive) btnArchive.classList.add('active');
                if (infoTag) infoTag.innerHTML = '<span>📦</span> Menampilkan <strong>88 trade arsip</strong> untuk analisis komparasi Model Lama (Legacy 55%) vs Model Baru (In-Model AI 65F).';
                
                const pSaved = document.getElementById('pill-saved') || document.querySelectorAll('.filter-pills .pill')[1];
                const pRev = document.getElementById('pill-rev') || document.querySelectorAll('.filter-pills .pill')[2];
                const pWin = document.getElementById('pill-win') || document.querySelectorAll('.filter-pills .pill')[3];
                const pLoss = document.getElementById('pill-loss') || document.querySelectorAll('.filter-pills .pill')[4];

                if (pSaved) pSaved.innerHTML = '🛡️ LOSS Terselamatkan (<span id="count-saved">17</span>)';
                if (pRev) pRev.innerHTML = '🔄 Dibalik Jadi WIN (<span id="count-rev">7</span>)';
                if (pWin) pWin.innerHTML = '🏆 WIN Model Lama (<span id="count-win">50</span>)';
                if (pLoss) pLoss.innerHTML = '❌ LOSS Model Lama (<span id="count-loss">38</span>)';

                const kpiCards = document.querySelectorAll('.kpi-card');
                if (kpiCards[1]) {
                    kpiCards[1].querySelector('.kpi-title').innerText = 'Model Baru (In-Model AI)';
                    kpiCards[1].querySelector('.kpi-value').innerText = 'WR 72.5%';
                    kpiCards[1].querySelector('.kpi-sub').innerText = 'TP $8.50 / SL $6.50 (RRR 1.31:1)';
                }
                if (kpiCards[2]) {
                    kpiCards[2].querySelector('.kpi-title').innerText = 'Penyelamatan Modal';
                    kpiCards[2].querySelector('.kpi-value').innerText = '24 LOSS';
                    kpiCards[2].querySelector('.kpi-sub').innerText = '17 Dihindari + 7 Jadi WIN Penuh!';
                }
                if (kpiCards[3]) {
                    kpiCards[3].querySelector('.kpi-title').innerText = 'Model Lama (Legacy)';
                    kpiCards[3].querySelector('.kpi-value').innerText = '56.8% WR';
                    kpiCards[3].querySelector('.kpi-sub').innerText = '50 Win / 38 Loss (TP $6.50 / SL $6.50)';
                }
            }

            loadSimulationData();
        }

        async function loadSimulationData() {
            try {
                if (currentDataset === 'LIVE') {
                    if (window.LIVE_TRADES_28_DATA && Array.isArray(window.LIVE_TRADES_28_DATA) && window.LIVE_TRADES_28_DATA.length > 0) {
                        allTrades = window.LIVE_TRADES_28_DATA;
                    } else {
                        try {
                            const res = await fetch('live_trades_28_sim_data.js');
                            if (res.ok) allTrades = window.LIVE_TRADES_28_DATA || [];
                        } catch(e){}
                    }
                } else {
                    // ARCHIVE 88 TRADES
                    if (window.EMBEDDED_SIM_DATA && Array.isArray(window.EMBEDDED_SIM_DATA) && window.EMBEDDED_SIM_DATA.length > 0) {
                        allTrades = window.EMBEDDED_SIM_DATA;
                    } else {
                        try {
                            let res = await fetch('/api/simulator/data');
                            if (res.ok) {
                                allTrades = await res.json();
                            } else {
                                res = await fetch('visual_trade_sim_data.json');
                                allTrades = await res.json();
                            }
                        } catch (e) {
                            console.warn("Fetch fallback failed:", e);
                        }
                    }
                }

                if (!allTrades || allTrades.length === 0) {
                    const c = document.getElementById('chart-container');
                    if (c) c.innerHTML = '<div style="display:flex;align-items:center;justify-content:center;height:100%;color:#fbbf24;font-weight:700;">Data simulasi trade sedang dimuat atau tidak ditemukan.</div>';
                    return;
                }

                if (currentDataset === 'LIVE') {
                    const selarasCount = allTrades.filter(t => t.is_selaras).length;
                    const lossSpikeCount = allTrades.filter(t => t.box_status === 'SELARAS_LOSS').length;
                    const winCount = allTrades.filter(t => t.outcome === 'WIN').length;
                    const lossCount = allTrades.filter(t => t.outcome === 'LOSS').length;

                    document.getElementById('kpi-total').innerText = allTrades.length;
                    document.getElementById('count-all').innerText = allTrades.length;
                    document.getElementById('count-saved').innerText = selarasCount;
                    document.getElementById('count-rev').innerText = lossSpikeCount;
                    document.getElementById('count-win').innerText = winCount;
                    document.getElementById('count-loss').innerText = lossCount;
                } else {
                    const savedCount = allTrades.filter(t => t.comparison_category === 'LOSS_PREVENTED').length;
                    const revCount = allTrades.filter(t => t.comparison_category === 'REVERSAL_WIN').length;
                    const winCount = allTrades.filter(t => t.model_lama && t.model_lama.outcome === 'WIN').length;
                    const lossCount = allTrades.filter(t => t.model_lama && t.model_lama.outcome === 'LOSS').length;

                    document.getElementById('kpi-total').innerText = allTrades.length;
                    document.getElementById('count-all').innerText = allTrades.length;
                    document.getElementById('count-saved').innerText = savedCount;
                    document.getElementById('count-rev').innerText = revCount;
                    document.getElementById('count-win').innerText = winCount;
                    document.getElementById('count-loss').innerText = lossCount;
                }

                setFilter('ALL');
            } catch (err) {
                console.error("Gagal memuat data simulasi:", err);
            }
        }

        function setFilter(filterType, evt) {
            document.querySelectorAll('.filter-pills .pill').forEach(p => p.classList.remove('active'));
            if (evt && evt.target) {
                evt.target.classList.add('active');
            } else {
                const pills = document.querySelectorAll('.filter-pills .pill');
                if (filterType === 'ALL' && pills[0]) pills[0].classList.add('active');
                else if (filterType === 'SAVED' && pills[1]) pills[1].classList.add('active');
                else if (filterType === 'REV' && pills[2]) pills[2].classList.add('active');
                else if (filterType === 'WIN' && pills[3]) pills[3].classList.add('active');
                else if (filterType === 'LOSS' && pills[4]) pills[4].classList.add('active');
            }

            if (currentDataset === 'LIVE') {
                if (filterType === 'ALL') filteredTrades = [...allTrades];
                else if (filterType === 'SAVED') filteredTrades = allTrades.filter(t => t.is_selaras);
                else if (filterType === 'REV') filteredTrades = allTrades.filter(t => t.box_status === 'SELARAS_LOSS');
                else if (filterType === 'WIN') filteredTrades = allTrades.filter(t => t.outcome === 'WIN');
                else if (filterType === 'LOSS') filteredTrades = allTrades.filter(t => t.outcome === 'LOSS');
            } else {
                if (filterType === 'ALL') filteredTrades = [...allTrades];
                else if (filterType === 'SAVED') filteredTrades = allTrades.filter(t => t.comparison_category === 'LOSS_PREVENTED');
                else if (filterType === 'REV') filteredTrades = allTrades.filter(t => t.comparison_category === 'REVERSAL_WIN');
                else if (filterType === 'WIN') filteredTrades = allTrades.filter(t => t.model_lama && t.model_lama.outcome === 'WIN');
                else if (filterType === 'LOSS') filteredTrades = allTrades.filter(t => t.model_lama && t.model_lama.outcome === 'LOSS');
            }

            const sel = document.getElementById('trade-select');
            sel.innerHTML = '';
            filteredTrades.forEach((t, idx) => {
                const opt = document.createElement('option');
                opt.value = idx;
                if (currentDataset === 'LIVE') {
                    opt.innerText = `Trade #${t.trade_id} [${t.action}] - ${t.badge}`;
                } else {
                    opt.innerText = `Trade #${t.trade_id} [Lama: ${t.model_lama ? t.model_lama.action : '-'}] - ${t.comparison_badge}`;
                }
                sel.appendChild(opt);
            });

            currentIndex = 0;
            renderTrade(currentIndex);
        }

        function onSelectTrade(idx) {
            currentIndex = parseInt(idx);
            renderTrade(currentIndex);
        }

        function navigateTrade(step) {
            const nextIdx = currentIndex + step;
            if (nextIdx >= 0 && nextIdx < filteredTrades.length) {
                currentIndex = nextIdx;
                document.getElementById('trade-select').value = currentIndex;
                renderTrade(currentIndex);
            }
        }

        function renderTrade(idx) {
            if (!filteredTrades || filteredTrades.length === 0) return;
            const trade = filteredTrades[idx];

            document.getElementById('btn-prev').disabled = (idx === 0);
            document.getElementById('btn-next').disabled = (idx === filteredTrades.length - 1);

            if (currentDataset === 'LIVE') {
                // ==========================================
                // TAMPILAN LIVE FORWARD TESTING (28 TRADES)
                // ==========================================
                document.getElementById('trade-header-title').innerText = `Trade #${trade.trade_id} [Ticket #${trade.ticket}] - Model 65F ${trade.action} @ $${trade.entry_price.toFixed(2)}`;
                document.getElementById('trade-time').innerText = `${trade.entry_time} WIB`;

                // Banner Komparasi
                document.getElementById('badge-old-decision').innerText = `LIVE BOT: ${trade.action} @ $${trade.entry_price.toFixed(2)}`;
                document.getElementById('badge-old-pnl').innerText = `${trade.outcome} (${trade.pnl_usd >= 0 ? '+' : ''}$${trade.pnl_usd.toFixed(2)})`;
                document.getElementById('badge-old-pnl').style.color = trade.outcome === 'WIN' ? '#4ade80' : '#f87171';

                document.getElementById('badge-new-decision').innerText = `75M: $${trade.close_75m.toFixed(2)}`;
                document.getElementById('badge-new-decision').className = `badge-status ${trade.is_selaras ? 'badge-buy' : 'badge-sell'}`;

                document.getElementById('badge-new-pnl').innerText = trade.validasi_75m;
                document.getElementById('badge-new-pnl').style.color = trade.box_status === 'SELARAS_LOSS' ? '#fbbf24' : (trade.is_selaras ? '#34d399' : '#f87171');

                const mainBadge = document.getElementById('comp-main-badge');
                mainBadge.innerText = trade.badge;
                mainBadge.className = 'comp-badge ' + (
                    trade.box_status === 'SELARAS_WIN' ? 'saved' :
                    trade.box_status === 'SELARAS_LOSS' ? 'rev' : 'neutral'
                );

                document.getElementById('comp-summary-text').innerText = trade.summary;

                // Execution Specs
                document.getElementById('spec-old-exec').innerText = `$${trade.entry_price.toFixed(2)} (${trade.action})`;
                document.getElementById('spec-old-target').innerText = `TP $${trade.tp_price.toFixed(2)} | SL $${trade.sl_price.toFixed(2)}`;
                document.getElementById('spec-old-outcome').innerText = `${trade.outcome} (${trade.pnl_usd >= 0 ? '+' : ''}$${trade.pnl_usd.toFixed(2)})`;
                document.getElementById('spec-old-outcome').style.color = trade.outcome === 'WIN' ? '#4ade80' : '#f87171';
                document.getElementById('spec-old-reason').innerText = trade.keterangan || 'Exit Market';

                document.getElementById('spec-new-exec').innerText = `Close 75m: $${trade.close_75m.toFixed(2)}`;
                document.getElementById('spec-new-target').innerText = `Evaluasi 5 Batang Candlestick (75m)`;
                document.getElementById('spec-new-outcome').innerText = trade.validasi_75m;
                document.getElementById('spec-new-outcome').style.color = trade.box_status === 'SELARAS_LOSS' ? '#fbbf24' : (trade.is_selaras ? '#34d399' : '#f87171');
                document.getElementById('spec-new-benefit').innerText = trade.box_status === 'SELARAS_LOSS' ? 'Arah Selaras (Kena Intrabar Spike)' : (trade.is_selaras ? 'Arah Selaras Sesuai Prediksi' : 'False Breakout / Reversal');

                // Probs
                const pNew = trade.model_baru ? trade.model_baru.ai_probs : { prob_buy: 0, prob_noise: 0, prob_sell: 0 };
                document.getElementById('pov-new-badge').innerText = trade.action;
                document.getElementById('pov-new-badge').className = `badge-status ${trade.action === 'BUY' ? 'badge-buy' : 'badge-sell'}`;
                document.getElementById('val-new-pbuy').innerText = `${pNew.prob_buy}%`;
                document.getElementById('val-new-pnoise').innerText = `${pNew.prob_noise}%`;
                document.getElementById('val-new-psell').innerText = `${pNew.prob_sell}%`;
                document.getElementById('bar-new-buy').style.width = `${pNew.prob_buy}%`;
                document.getElementById('bar-new-noise').style.width = `${pNew.prob_noise}%`;
                document.getElementById('bar-new-sell').style.width = `${pNew.prob_sell}%`;

                document.getElementById('pov-old-badge').innerText = trade.action;

                document.getElementById('narrative-new-ai').innerText = trade.model_baru ? trade.model_baru.pov_ai : '';
                document.getElementById('narrative-old-ai').innerText = `Eksekusi Posisi Live MT5 Ticket #${trade.ticket} pada ${trade.entry_time}. Target TP $8.50, SL $6.50.`;
                document.getElementById('narrative-trader').innerHTML = `<strong>Analisis Price Action:</strong> ${trade.pov_human_trader}`;

            } else {
                // ==========================================
                // TAMPILAN ARSIP KOMPARASI (88 TRADES)
                // ==========================================
                document.getElementById('trade-header-title').innerText = `Trade #${trade.trade_id} [Lama: ${trade.model_lama.action} vs Baru: ${trade.model_baru.action}]`;
                document.getElementById('trade-time').innerText = `${trade.entry_time} WIB`;

                // Banner Komparasi
                document.getElementById('badge-old-decision').innerText = `${trade.model_lama.action} @ $${trade.model_lama.entry_price.toFixed(2)}`;
                document.getElementById('badge-old-pnl').innerText = `${trade.model_lama.outcome} (${trade.model_lama.pnl_usd >= 0 ? '+' : ''}$${trade.model_lama.pnl_usd.toFixed(2)})`;
                document.getElementById('badge-old-pnl').style.color = trade.model_lama.outcome === 'WIN' ? '#4ade80' : '#f87171';

                document.getElementById('badge-new-decision').innerText = trade.model_baru.action;
                document.getElementById('badge-new-decision').className = `badge-status ${trade.model_baru.action === 'BUY' ? 'badge-buy' : (trade.model_baru.action === 'SELL' ? 'badge-sell' : 'badge-standby')}`;

                let newPnlStr = "$0.00 (Standby)";
                if (trade.model_baru.action !== 'STANDBY') {
                    newPnlStr = `${trade.model_baru.outcome} (${trade.model_baru.pnl_usd >= 0 ? '+' : ''}$${trade.model_baru.pnl_usd.toFixed(2)})`;
                }
                document.getElementById('badge-new-pnl').innerText = newPnlStr;
                document.getElementById('badge-new-pnl').style.color = (trade.model_baru.outcome === 'WIN' || trade.comparison_category === 'LOSS_PREVENTED') ? '#34d399' : '#f87171';

                const mainBadge = document.getElementById('comp-main-badge');
                mainBadge.innerText = trade.comparison_badge;
                mainBadge.className = 'comp-badge ' + (
                    trade.comparison_category === 'LOSS_PREVENTED' ? 'saved' :
                    trade.comparison_category === 'REVERSAL_WIN' ? 'rev' :
                    trade.comparison_category === 'WIN_ENHANCED' ? 'win' : 'neutral'
                );

                document.getElementById('comp-summary-text').innerText = trade.comparison_summary;

                // Execution Specs
                document.getElementById('spec-old-exec').innerText = `$${trade.model_lama.entry_price.toFixed(2)} (${trade.model_lama.action})`;
                document.getElementById('spec-old-target').innerText = `TP $${trade.model_lama.tp_price.toFixed(2)} | SL $${trade.model_lama.sl_price.toFixed(2)}`;
                document.getElementById('spec-old-outcome').innerText = `${trade.model_lama.outcome} (${trade.model_lama.pnl_usd >= 0 ? '+' : ''}$${trade.model_lama.pnl_usd.toFixed(2)})`;
                document.getElementById('spec-old-outcome').style.color = trade.model_lama.outcome === 'WIN' ? '#4ade80' : '#f87171';
                document.getElementById('spec-old-reason').innerText = trade.model_lama.exit_reason || 'Exit Normal';

                if (trade.model_baru.action === 'STANDBY') {
                    document.getElementById('spec-new-exec').innerText = "STANDBY (Tidak Masuk)";
                    document.getElementById('spec-new-target').innerText = "Tidak Ada Posisi Terbuka";
                    document.getElementById('spec-new-outcome').innerText = trade.comparison_category === 'LOSS_PREVENTED' ? "🛡️ HEMAT $6.85" : "STANDBY $0.00";
                    document.getElementById('spec-new-outcome').style.color = '#38bdf8';
                    document.getElementById('spec-new-benefit').innerText = "Modal Utuh Bebas Risiko";
                } else {
                    document.getElementById('spec-new-exec').innerText = `$${trade.model_baru.entry_price.toFixed(2)} (${trade.model_baru.action})`;
                    document.getElementById('spec-new-target').innerText = `TP $${trade.model_baru.tp_price.toFixed(2)} | SL $${trade.model_baru.sl_price.toFixed(2)}`;
                    document.getElementById('spec-new-outcome').innerText = `${trade.model_baru.outcome} (+${trade.model_baru.pnl_usd >= 0 ? '+' : ''}$${trade.model_baru.pnl_usd.toFixed(2)})`;
                    document.getElementById('spec-new-outcome').style.color = trade.model_baru.outcome === 'WIN' ? '#34d399' : '#f87171';
                    document.getElementById('spec-new-benefit').innerText = trade.model_baru.exit_reason || 'Exit Target';
                }

                // Probs
                const pNew = trade.model_baru.ai_probs;
                document.getElementById('pov-new-badge').innerText = trade.model_baru.action;
                document.getElementById('pov-new-badge').className = `badge-status ${trade.model_baru.action === 'BUY' ? 'badge-buy' : (trade.model_baru.action === 'SELL' ? 'badge-sell' : 'badge-standby')}`;
                document.getElementById('val-new-pbuy').innerText = `${pNew.prob_buy}%`;
                document.getElementById('val-new-pnoise').innerText = `${pNew.prob_noise}%`;
                document.getElementById('val-new-psell').innerText = `${pNew.prob_sell}%`;
                document.getElementById('bar-new-buy').style.width = `${pNew.prob_buy}%`;
                document.getElementById('bar-new-noise').style.width = `${pNew.prob_noise}%`;
                document.getElementById('bar-new-sell').style.width = `${pNew.prob_sell}%`;

                document.getElementById('pov-old-badge').innerText = trade.model_lama.action;

                document.getElementById('narrative-new-ai').innerText = trade.model_baru.pov_ai;
                document.getElementById('narrative-old-ai').innerText = trade.model_lama.pov_ai;
                document.getElementById('narrative-trader').innerHTML = `<strong>Analisis Price Action:</strong> ${trade.pov_human_trader}`;
            }

            // Features Matrix
            const kf = trade.key_features;
            if (kf) {
                document.getElementById('feat-rsi').innerText = kf.RSI_14;
                document.getElementById('feat-bb').innerText = kf.BB_Pos;
                document.getElementById('feat-h1').innerText = kf.Trend_H1;
                document.getElementById('feat-dxy').innerText = kf.DXY_Trend;
                document.getElementById('feat-sw').innerText = `${kf.Swing_Range_Ratio}%`;
                document.getElementById('feat-lw').innerText = `${kf.Lower_Wick_Pct}%`;
            }

            // Load Saved User Insight
            const savedInsight = (serverInsights[trade.trade_id] && serverInsights[trade.trade_id].text) || localStorage.getItem(`insight_trade_${trade.trade_id}`) || '';
            document.getElementById('trader-insight').value = savedInsight;
            document.getElementById('saved-indicator').style.display = 'none';

            // ==========================================
            // RENDER GRAFIK CANDLESTICK & PRICE LINES
            // ==========================================
            if (!chart || !candleSeries) {
                initChart();
            }
            if (chart && candleSeries && trade.candles) {
                if (entryPriceLineLama) { try { candleSeries.removePriceLine(entryPriceLineLama); } catch(e){} }
                if (tpPriceLineLama) { try { candleSeries.removePriceLine(tpPriceLineLama); } catch(e){} }
                if (slPriceLineLama) { try { candleSeries.removePriceLine(slPriceLineLama); } catch(e){} }
                if (entryPriceLineBaru) { try { candleSeries.removePriceLine(entryPriceLineBaru); } catch(e){} }
                if (tpPriceLineBaru) { try { candleSeries.removePriceLine(tpPriceLineBaru); } catch(e){} }
                if (slPriceLineBaru) { try { candleSeries.removePriceLine(slPriceLineBaru); } catch(e){} }

                const formattedCandles = trade.candles.map(c => {
                    let tVal = c.time;
                    if (typeof tVal === 'string') {
                        tVal = Math.floor(new Date(tVal).getTime() / 1000);
                    }
                    return {
                        time: tVal,
                        open: c.open,
                        high: c.high,
                        low: c.low,
                        close: c.close
                    };
                });

                formattedCandles.sort((a, b) => a.time - b.time);
                candleSeries.setData(formattedCandles);

                const entryCandle = trade.candles.find(c => c.is_entry);
                const markers = [];

                if (entryCandle) {
                    let entryTimeSec = entryCandle.time;
                    if (typeof entryTimeSec === 'string') {
                        entryTimeSec = Math.floor(new Date(entryTimeSec).getTime() / 1000);
                    }

                    if (currentDataset === 'LIVE') {
                        markers.push({
                            time: entryTimeSec,
                            position: trade.action === 'BUY' ? 'belowBar' : 'aboveBar',
                            color: trade.action === 'BUY' ? '#10b981' : '#06b6d4',
                            shape: trade.action === 'BUY' ? 'arrowUp' : 'arrowDown',
                            text: `[65F] ${trade.action} @ ${trade.entry_price}`,
                            size: 2
                        });
                    } else {
                        markers.push({
                            time: entryTimeSec,
                            position: trade.model_lama.action === 'BUY' ? 'belowBar' : 'aboveBar',
                            color: '#f59e0b',
                            shape: trade.model_lama.action === 'BUY' ? 'arrowUp' : 'arrowDown',
                            text: `[LAMA] ${trade.model_lama.action} @ ${trade.model_lama.entry_price}`,
                            size: 2
                        });

                        if (trade.model_baru.action !== 'STANDBY') {
                            markers.push({
                                time: entryTimeSec,
                                position: trade.model_baru.action === 'BUY' ? 'belowBar' : 'aboveBar',
                                color: trade.model_baru.action === 'BUY' ? '#10b981' : '#06b6d4',
                                shape: trade.model_baru.action === 'BUY' ? 'arrowUp' : 'arrowDown',
                                text: `[BARU] ${trade.model_baru.action} @ ${trade.model_baru.entry_price}`,
                                size: 2
                            });
                        }
                    }
                }
                candleSeries.setMarkers(markers);

                // Buat Garis Harga
                if (currentDataset === 'LIVE') {
                    entryPriceLineBaru = candleSeries.createPriceLine({
                        price: trade.entry_price,
                        color: '#00e5ff',
                        lineWidth: 2,
                        lineStyle: LightweightCharts.LineStyle.Solid,
                        axisLabelVisible: true,
                        title: `ENTRY ${trade.action}`,
                    });

                    tpPriceLineBaru = candleSeries.createPriceLine({
                        price: trade.tp_price,
                        color: '#10b981',
                        lineWidth: 2,
                        lineStyle: LightweightCharts.LineStyle.Solid,
                        axisLabelVisible: true,
                        title: `TP +$8.50`,
                    });

                    slPriceLineBaru = candleSeries.createPriceLine({
                        price: trade.sl_price,
                        color: '#f43f5e',
                        lineWidth: 2,
                        lineStyle: LightweightCharts.LineStyle.Solid,
                        axisLabelVisible: true,
                        title: `SL -$6.50`,
                    });

                    const legLama = document.querySelector('.chart-legend');
                    if (legLama) legLama.style.display = 'none';
                    const legBaru = document.getElementById('legend-baru-row');
                    if (legBaru) legBaru.style.display = 'flex';
                } else {
                    const legLama = document.querySelector('.chart-legend');
                    if (legLama) legLama.style.display = 'flex';

                    entryPriceLineLama = candleSeries.createPriceLine({
                        price: trade.model_lama.entry_price,
                        color: '#f59e0b',
                        lineWidth: 1,
                        lineStyle: LightweightCharts.LineStyle.Dashed,
                        axisLabelVisible: true,
                        title: `[LAMA] ENTRY ${trade.model_lama.action}`,
                    });

                    tpPriceLineLama = candleSeries.createPriceLine({
                        price: trade.model_lama.tp_price,
                        color: '#d97706',
                        lineWidth: 1,
                        lineStyle: LightweightCharts.LineStyle.Dotted,
                        axisLabelVisible: true,
                        title: `[LAMA] TP +$6.50`,
                    });

                    slPriceLineLama = candleSeries.createPriceLine({
                        price: trade.model_lama.sl_price,
                        color: '#ef4444',
                        lineWidth: 1,
                        lineStyle: LightweightCharts.LineStyle.Dotted,
                        axisLabelVisible: true,
                        title: `[LAMA] SL -$6.50`,
                    });

                    const legEntry = document.getElementById('leg-entry-baru');
                    const legTp = document.getElementById('leg-tp-baru');
                    const legSl = document.getElementById('leg-sl-baru');
                    const legStandby = document.getElementById('leg-standby-badge');

                    if (trade.model_baru.action === 'STANDBY') {
                        if (legEntry) legEntry.style.display = 'none';
                        if (legTp) legTp.style.display = 'none';
                        if (legSl) legSl.style.display = 'none';
                        if (legStandby) legStandby.style.display = 'inline-flex';
                    } else {
                        if (legEntry) legEntry.style.display = 'inline-flex';
                        if (legTp) legTp.style.display = 'inline-flex';
                        if (legSl) legSl.style.display = 'inline-flex';
                        if (legStandby) legStandby.style.display = 'none';

                        entryPriceLineBaru = candleSeries.createPriceLine({
                            price: trade.model_baru.entry_price,
                            color: '#00e5ff',
                            lineWidth: 2,
                            lineStyle: LightweightCharts.LineStyle.Solid,
                            axisLabelVisible: true,
                            title: `[BARU] ENTRY ${trade.model_baru.action}`,
                        });

                        tpPriceLineBaru = candleSeries.createPriceLine({
                            price: trade.model_baru.tp_price,
                            color: '#10b981',
                            lineWidth: 2,
                            lineStyle: LightweightCharts.LineStyle.Solid,
                            axisLabelVisible: true,
                            title: `[BARU] TP +$8.50`,
                        });

                        slPriceLineBaru = candleSeries.createPriceLine({
                            price: trade.model_baru.sl_price,
                            color: '#f43f5e',
                            lineWidth: 2,
                            lineStyle: LightweightCharts.LineStyle.Solid,
                            axisLabelVisible: true,
                            title: `[BARU] SL -$6.50`,
                        });
                    }
                }

                if (chart && chart.timeScale) {
                    try { chart.timeScale().fitContent(); } catch(e){}
                    setTimeout(() => {
                        try { chart.timeScale().fitContent(); } catch(e){}
                        requestAnimationFrame(drawPredictionBox);
                    }, 60);
                }
            }

            // Gambar kotak prediksi 75m
            setTimeout(drawPredictionBox, 100);
        }

        let serverInsights = {};
        async function loadServerInsights() {
            try {
                const res = await fetch('/api/simulator/get_insights');
                if (res.ok) {
                    serverInsights = await res.json();
                }
            } catch (e) {}
        }

        async function saveUserInsight() {
            if (!filteredTrades || filteredTrades.length === 0) return;
            const trade = filteredTrades[currentIndex];
            const text = document.getElementById('trader-insight').value;
            localStorage.setItem(`insight_trade_${trade.trade_id}`, text);

            try {
                await fetch('/api/simulator/save_insight', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ trade_id: trade.trade_id, text: text })
                });
                serverInsights[trade.trade_id] = { text: text };
            } catch (e) {
                console.warn('Saved to localStorage only:', e);
            }

            const indicator = document.getElementById('saved-indicator');
            indicator.style.display = 'inline-flex';
            setTimeout(() => { indicator.style.display = 'none'; }, 2500);
        }

        window.addEventListener('keydown', (e) => {
            if (document.activeElement.tagName === 'TEXTAREA') return;
            if (e.key === 'ArrowLeft') navigateTrade(-1);
            if (e.key === 'ArrowRight') navigateTrade(1);
        });

        window.addEventListener('DOMContentLoaded', async () => {
            initChart();
            await loadServerInsights();
            switchDataset('LIVE');
        });
    </script>
</body>
</html>
'''

full_html = clean_head + "\n" + clean_body.strip() + "\n" + clean_script

with open(HTML_PATH, 'w', encoding='utf-8') as f:
    f.write(full_html)

print(f"Rebuild completed! Total characters: {len(full_html):,}")
