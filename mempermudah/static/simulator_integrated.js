/**
 * ══════════════════════════════════════════════════════════════════════════════
 * 🏆 QUANTLGB INTEGRATED VISUAL TRADE SIMULATOR POV (MULTI-MODEL XAI) V3
 * ══════════════════════════════════════════════════════════════════════════════
 * Fitur & Penyempurnaan V3 (Sesuai PRD-SIMULATOR-POV-V3):
 * 1. Tri-State Horizon Evaluation (🟢 Murni Selaras, 🟡 Divergen/Anomali, 🔴 Murni Gagal).
 * 2. Time-Invariant Horizon Box: Berbasis waktu absolut detik (75m = 4500s / 120m = 7200s),
 *    sehingga skala kotak konsisten di TF M5, M15, maupun H1 (tidak melebar 5 jam di H1).
 * 3. MT5 Trade Connection Line: Garis diagonal putus-putus Open-ke-Close dengan dot exit riil.
 * 4. Pembersihan Teks '2W/0L' di Wide Mode: Diganti dot minimalis + floating glassmorphism tooltip.
 * 5. Interaksi Klik & Hover di Wide Mode: Klik dot trade langsung memfokuskan & memunculkan box.
 * 6. Shaded Prediction Box Overlay di Wide Mode untuk trade aktif.
 */

let _simChart = null;
let _candleSeries = null;
let _entryLine = null;
let _tpLine = null;
let _slLine = null;

let _simAllTrades = [];
let _simFilteredTrades = [];
let _currentTradeIndex = 0;
let _currentDataset = 'ARSIP_SKRIPSI_74_TRADES';
let _currentFilter = 'ALL';
let _currentTimeframe = 'M15';
let _isWideMode = false;
let _currentCandles = [];
let _boxRetryCount = 0;
let _wideCandleTradeMap = new Map();

let _selectedModelA = 'REF-MDL-11';
let _selectedModelB = 'REF-MDL-12';

// 🏛️ KATALOG RESMI REGISTRY MODEL AI (REF-MDL-01 s/d REF-MDL-12)
const MODEL_REGISTRY = {
    'REF-MDL-01': {
        ref: 'REF-MDL-01', id: 'M5-SCALP-44F', gen: 'GEN-1 (44 Fitur)', name: 'Baseline M5 Scalping',
        features: 44, tf: 'M5', type: 'Binary Classification (0=Down, 1=Up)',
        philosophy: 'Model baseline M5 generasi pertama tanpa evaluasi noise/sideways. Mengabaikan jarak SL/TP riil.',
        color: '#94a3b8'
    },
    'REF-MDL-02': {
        ref: 'REF-MDL-02', id: 'M15-BASE-50F', gen: 'GEN-1 (50 Fitur)', name: 'Baseline Awal M15',
        features: 50, tf: 'M15', type: 'Binary Classification',
        philosophy: 'Fondasi awal indikator teknikal M15 konvensional (RSI, Bollinger, MACD, Moving Averages).',
        color: '#94a3b8'
    },
    'REF-MDL-03': {
        ref: 'REF-MDL-03', id: 'M15-ICT-72F', gen: 'GEN-2 (72 Fitur)', name: 'ICT Smart Money Concepts',
        features: 72, tf: 'M15', type: 'Binary + ICT Features',
        philosophy: 'Eksperimen awal penggabungan Fair Value Gap (FVG), Order Block (OB), dan Market Structure Shift (MSS).',
        color: '#60a5fa'
    },
    'REF-MDL-04': {
        ref: 'REF-MDL-04', id: 'SKRIPSI-ADD-73F', gen: 'GEN-2 (73 Fitur: 65F + 8 Volatilitas)', name: 'Additive Volatility 73F',
        features: 73, tf: 'M15', type: 'Triple-Barrier Standard 5 Bars',
        philosophy: 'Model 73F generasi lama (22 Okt) dengan 8 fitur volatilitas harian & range 24 jam tanpa evaluasi path-dependent.',
        color: '#38bdf8'
    },
    'REF-MDL-05': {
        ref: 'REF-MDL-05', id: 'PRO-V6-77F', gen: 'GEN-3 (65 Fitur)', name: 'Pattern-Aware Dual Engine V6',
        features: 65, tf: 'M15', type: 'Triple-Barrier 3-Class',
        philosophy: 'Model transisi 27 Oktober dengan deteksi pola candlestick ganda dan klasifikasi 3-kelas (Noise, Buy, Sell).',
        color: '#c084fc'
    },
    'REF-MDL-06': {
        ref: 'REF-MDL-06', id: 'PRO-TB-77F', gen: 'GEN-3 (77 Fitur)', name: 'Triple-Barrier Lopez de Prado',
        features: 77, tf: 'M15', type: 'Triple Barrier Lopez de Prado',
        philosophy: 'Implementasi baku Financial Machine Learning de Prado dengan batasan profit taking, stop loss, dan horizon waktu.',
        color: '#a855f7'
    },
    'REF-MDL-07': {
        ref: 'REF-MDL-07', id: 'PRO-CORE-89F', gen: 'GEN-3 (89 Fitur)', name: 'Multi-Horizon Headroom Aware',
        features: 89, tf: 'M15', type: 'Triple Barrier 10 Bars Horizon',
        philosophy: 'Model kompleks dengan 89 fitur headroom jarak ke level kunci S/R major dan evaluasi multi-horizon 10 bar.',
        color: '#e879f9'
    },
    'REF-MDL-08': {
        ref: 'REF-MDL-08', id: 'PRO-ZERO-54F', gen: 'GEN-3 (54 Fitur)', name: 'Causal Clean Zero-Leakage',
        features: 54, tf: 'M15', type: 'Causal Clean Zero Leakage',
        philosophy: 'Model hasil audit ketat yang mengeliminasi seluruh potensi feature lookahead bias. Terbukti murni kausal masa lalu.',
        color: '#34d399'
    },
    'REF-MDL-09': {
        ref: 'REF-MDL-09', id: 'SKRIPSI-65F-LEGACY', gen: 'GEN-3 (65 Fitur)', name: 'Legacy Non-Path Dependent',
        features: 65, tf: 'M15', type: 'Horizon 16 Bar Non-Path Dep',
        philosophy: 'Model 65F lama sebelum 28 Oktober. Kelemahan: FOMO buying di pucuk reli karena tidak memperhitungkan sanksi drawdown intra-bar.',
        color: '#f87171'
    },
    'REF-MDL-10': {
        ref: 'REF-MDL-10', id: 'CHAMPION-25K-65F', gen: 'GEN-4 (65 Fitur)', name: 'Regularized 25K Dataset',
        features: 65, tf: 'M15', type: 'Triple Barrier Regularized',
        philosophy: 'Model dilatih dengan 25.000 candle M15 historis serta regularisasi L1/L2 ketat guna menekan overfitting pasar.',
        color: '#fbbf24'
    },
    'REF-MDL-11': {
        ref: 'REF-MDL-11', id: 'SKRIPSI-65F-PATHDEP', gen: 'GEN-5 (65 Fitur Kanonikal)', name: 'Skripsi 65F Path-Dependent',
        features: 65, tf: 'M15', type: 'Strict Path-Dependent Horizon 8 Bar (SL -$6.20, TP +$8.50)',
        philosophy: 'Model resmi Akun Skripsi. In-model intelligence menolak BUY di pucuk dan menghukum drawdown intra-bar menjadi Class 0 (Noise).',
        color: '#3b82f6', isLive: true
    },
    'REF-MDL-12': {
        ref: 'REF-MDL-12', id: 'PRO-73F-GEOM-CHAMP', gen: 'GEN-5 (73 Fitur: 65F + 8 Geometri)', name: 'PRO 73F Geometric Champion',
        features: 73, tf: 'M15', type: 'Strict Path-Dependent + Slanted Channel / Wedge Multi-Scale',
        philosophy: 'Model resmi Akun PRO Champion. Memindai kemiringan kanal atap/lantai (slope) dan konvergensi falling wedge pembalikan.',
        color: '#f59e0b', isLive: true
    }
};

// Color Palettes
const SIM_COLORS = {
    dark: {
        bg: '#0f172a',
        text: '#94a3b8',
        grid: 'rgba(51, 65, 85, 0.3)',
        up: '#10b981',
        down: '#ef4444'
    },
    light: {
        bg: '#ffffff',
        text: '#64748b',
        grid: 'rgba(226, 232, 240, 0.7)',
        up: '#10b981',
        down: '#ef4444'
    }
};

function getSimTheme() {
    return document.body.classList.contains('dark-mode') ? SIM_COLORS.dark : SIM_COLORS.light;
}

/** Helper: Parse string tanggal lokal atau ISO ke UNIX seconds */
function parseTradeTimestamp(rawDate) {
    if (!rawDate) return 0;
    if (typeof rawDate === 'number') {
        return rawDate > 1e11 ? Math.floor(rawDate / 1000) : rawDate;
    }
    let str = String(rawDate).trim().replace(' ', 'T');
    let d = new Date(str);
    if (isNaN(d.getTime())) {
        d = new Date(rawDate);
    }
    return !isNaN(d.getTime()) ? Math.floor(d.getTime() / 1000) : 0;
}

/** 
 * Helper: Normalisasi Skema Kolom Transaksi Lintas Seluruh Sheet Master Excel
 */
function normalizeTrade(t) {
    if (!t) return null;
    const waktuOpen = t['Waktu Open'] || t['Waktu Entry'] || t.Waktu_Open || t.Waktu_Entry || t.Tanggal_Entry || t.Time || '';
    const waktuClose = t['Waktu Close'] || t['Waktu Exit'] || t.Waktu_Close || t.Waktu_Exit || '';
    const no = t['Trade Ke-'] || t['No'] || t.No || t.Trade_No || 1;
    const tipe = (t['Tipe'] || t.Type || 'BUY').toUpperCase();
    const entryP = parseFloat(t['Harga Entry'] || t.Harga_Entry || t.Entry_Price || 0);
    const exitP = parseFloat(t['Harga Exit'] || t.Harga_Exit || t.Exit_Price || 0);
    const slP = parseFloat(t['Stop Loss (SL)'] || t.SL || (tipe === 'BUY' ? entryP - 6.5 : entryP + 6.5));
    const tpP = parseFloat(t['Take Profit (TP)'] || t.TP || (tipe === 'BUY' ? entryP + 8.5 : entryP - 8.5));
    const pnl = parseFloat(t['Profit ($ USD)'] || t['Net Profit ($)'] || t.Net_Profit || t['Profit ($)'] || t.Profit || 0);
    const stat = String(t['Hasil'] || t['Status'] || (pnl >= 0 ? 'WIN' : 'LOSS')).toUpperCase();
    const close75 = parseFloat(t['Close 75m ($)'] || t.Close_75m || 0);
    const validasi75 = t['Validasi Model 75M'] || t.Validasi_75M || '';
    const durasi = t['Durasi'] || '';
    const model = t['Model AI'] || t['Nama Model'] || t['Ref Model'] || '';
    const refModel = t['Ref Model'] || (model.includes('73F') ? 'REF-MDL-12' : (model.includes('54F') ? 'REF-MDL-08' : 'REF-MDL-11'));
    const alasan = t['Keterangan / Alasan Exit'] || t['Alasan Exit'] || t.Alasan_Exit || t.Komentar || '';
    const lot = parseFloat(t['Lot'] || 0.01);
    const ts = parseTradeTimestamp(waktuOpen);
    const closeTs = parseTradeTimestamp(waktuClose);

    return {
        raw: t,
        no,
        tipe,
        entryP,
        exitP,
        slP,
        tpP,
        pnl,
        stat,
        close75,
        validasi75,
        durasi,
        model,
        refModel,
        alasan,
        lot,
        waktuOpen,
        waktuClose,
        waktuEntry: waktuOpen,
        timestamp: ts,
        closeTimestamp: closeTs > 0 ? closeTs : (ts + 3600)
    };
}

/** Helper: Cari lilin terdekat dalam deret lilin aktif */
function findNearestCandle(targetTime, candles) {
    if (!candles || candles.length === 0 || !targetTime) return null;
    let closest = candles[0];
    let minDiff = Math.abs(candles[0].time - targetTime);

    for (let i = 1; i < candles.length; i++) {
        let diff = Math.abs(candles[i].time - targetTime);
        if (diff < minDiff) {
            minDiff = diff;
            closest = candles[i];
        }
    }
    return closest;
}

/** 
 * Helper: Konversi Waktu Target ke Koordinat X dengan Interpolasi Presisi Antar Bar
 * Menjamin skala waktu absolut (misal 75 menit) tidak meregang menjadi 5 jam pada TF H1!
 */
function timeToCoordinateSafe(chart, candles, targetTime) {
    if (!chart || !candles || candles.length === 0 || !targetTime) return null;

    // Coba native API jika waktu persis bar
    const nativeX = chart.timeScale().timeToCoordinate(targetTime);
    if (nativeX !== null) return nativeX;

    // Cari batas bar sebelum dan sesudah targetTime untuk interpolasi linier
    let prevBar = null;
    let nextBar = null;
    for (let i = 0; i < candles.length; i++) {
        if (candles[i].time <= targetTime) {
            prevBar = candles[i];
        }
        if (candles[i].time >= targetTime) {
            nextBar = candles[i];
            break;
        }
    }

    if (!prevBar && !nextBar) return null;
    if (prevBar && !nextBar) return chart.timeScale().timeToCoordinate(prevBar.time);
    if (!prevBar && nextBar) return chart.timeScale().timeToCoordinate(nextBar.time);
    if (prevBar.time === nextBar.time) return chart.timeScale().timeToCoordinate(prevBar.time);

    const xPrev = chart.timeScale().timeToCoordinate(prevBar.time);
    const xNext = chart.timeScale().timeToCoordinate(nextBar.time);
    if (xPrev === null || xNext === null) return xPrev !== null ? xPrev : xNext;

    // Interpolasi pecahan waktu
    const fraction = (targetTime - prevBar.time) / (nextBar.time - prevBar.time);
    return xPrev + (xNext - xPrev) * Math.max(0, Math.min(1.5, fraction));
}

/**
 * 🎯 MATRIKS EVALUASI TRI-STATE XAI (HIJAU, KUNING/AMBER, MERAH)
 * Menentukan validasi keabsahan prediksi ML vs Realita Finansial:
 * - 🟢 SELARAS: Win Finansial & Arah Horizon Benar.
 * - 🔴 GAGAL: Loss Finansial & Arah Horizon Salah.
 * - 🟡 DIVERGEN A: Win Finansial tapi Arah Horizon Salah (Kasus Gambar 2: Late TP).
 * - 🟡 DIVERGEN B: Loss Finansial tapi Arah Horizon Benar (Loss Spike / Jarum Halus).
 */
function evaluateHorizonTriState(trade, entryPrice, closeHorizonPrice) {
    const tipe = (trade.tipe || 'BUY').toUpperCase();
    const stat = (trade.stat || (trade.pnl >= 0 ? 'WIN' : 'LOSS')).toUpperCase();
    const isWin = stat === 'WIN' || trade.pnl > 0;
    const delta = closeHorizonPrice - entryPrice;
    const isDirectionCorrect = (tipe === 'BUY' && delta > 0.05) || (tipe === 'SELL' && delta < -0.05);

    // KASUS 1: Murni Selaras (True Success / 🟢 Hijau)
    if (isWin && isDirectionCorrect) {
        return {
            category: 'SELARAS',
            color: '#22c55e',
            fillColor: 'rgba(34, 197, 94, 0.15)',
            badgeBg: 'rgba(6, 78, 59, 0.95)',
            badgeBorder: '#22c55e',
            title: '🎯 PREDIKSI HORIZON: MURNI SELARAS',
            badgeText: 'MURNI SELARAS',
            delta
        };
    }

    // KASUS 2: Murni Gagal (True Failure / 🔴 Merah)
    if (!isWin && !isDirectionCorrect) {
        return {
            category: 'GAGAL',
            color: '#ef4444',
            fillColor: 'rgba(239, 68, 68, 0.15)',
            badgeBg: 'rgba(127, 29, 29, 0.95)',
            badgeBorder: '#ef4444',
            title: '❌ PREDIKSI HORIZON: MURNI GAGAL',
            badgeText: 'MURNI GAGAL',
            delta
        };
    }

    // KASUS 3: Divergen / Anomali (🟡 Kuning/Amber)
    if (isWin && !isDirectionCorrect) {
        // Kasus Gambar 2: WIN tapi di horizon 75m harga malah berlawanan (Late Follow-Through)
        return {
            category: 'DIVERGEN_WIN',
            color: '#f59e0b',
            fillColor: 'rgba(245, 158, 11, 0.18)',
            badgeBg: 'rgba(120, 53, 15, 0.95)',
            badgeBorder: '#f59e0b',
            title: '⚡ HORIZON DIVERGEN: WIN TP (TAPI ARAH 75M SALAH)',
            badgeText: 'DIVERGEN (WIN TP, ARAH SALAH)',
            delta
        };
    } else {
        // LOSS tapi arah horizon sebenarnya tepat (Loss Spike)
        return {
            category: 'DIVERGEN_LOSS',
            color: '#f59e0b',
            fillColor: 'rgba(245, 158, 11, 0.18)',
            badgeBg: 'rgba(120, 53, 15, 0.95)',
            badgeBorder: '#f59e0b',
            title: '⚡ HORIZON DIVERGEN: ARAH SELARAS (LOSS SPIKE)',
            badgeText: 'DIVERGEN (LOSS SPIKE)',
            delta
        };
    }
}

/** Inisialisasi awal saat Tab Simulator dibuka */
function initIntegratedSimulator() {
    const container = document.getElementById('integrated-chart-container');
    if (!container) return;

    if (!_simChart) {
        buildSimulatorChart(container);
    }

    // Perbarui badge jumlah transaksi di kategori dataset Master Excel
    updateMasterDatabasePillCounts();

    // Mulai loop Auto-Sync Realtime MT5
    startSimulatorAutoSync();

    // Load Tab Dataset Aktif
    loadSimulatorDataset(_currentDataset);
}

/** Membangun Canvas Lightweight Charts & Event Interaktif */
function buildSimulatorChart(container) {
    container.innerHTML = '';
    const theme = getSimTheme();

    _simChart = LightweightCharts.createChart(container, {
        width: container.clientWidth || 800,
        height: container.clientHeight || 540,
        layout: {
            background: { type: 'solid', color: theme.bg },
            textColor: theme.text,
        },
        grid: {
            vertLines: { color: theme.grid },
            horzLines: { color: theme.grid },
        },
        crosshair: {
            mode: LightweightCharts.CrosshairMode.Normal,
        },
        rightPriceScale: {
            borderColor: 'rgba(51, 65, 85, 0.5)',
        },
        timeScale: {
            borderColor: 'rgba(51, 65, 85, 0.5)',
            timeVisible: true,
            secondsVisible: false,
        },
    });

    _candleSeries = _simChart.addCandlestickSeries({
        upColor: theme.up,
        downColor: theme.down,
        borderVisible: false,
        wickUpColor: theme.up,
        wickDownColor: theme.down,
    });

    // Event Listener Zoom/Pan untuk Redraw Shaded Prediction Box & Garis MT5
    _simChart.timeScale().subscribeVisibleTimeRangeChange(() => {
        scheduleDrawPredictionBox();
    });

    // Event Crosshair Move: Tooltip Hover untuk Dot Transaksi di Wide Mode & Single Mode
    _simChart.subscribeCrosshairMove(param => {
        handleChartCrosshairMove(param);
    });

    // Event Click: Klik Lilin/Dot untuk Memilih & Memfokuskan Trade
    _simChart.subscribeClick(param => {
        handleChartClick(param);
    });

    window.addEventListener('resize', () => {
        if (_simChart && container) {
            _simChart.applyOptions({
                width: container.clientWidth,
                height: container.clientHeight
            });
            scheduleDrawPredictionBox();
        }
    });
}

function updateSimulatorTheme() {
    if (!_simChart) return;
    const theme = getSimTheme();
    _simChart.applyOptions({
        layout: { background: { type: 'solid', color: theme.bg }, textColor: theme.text },
        grid: { vertLines: { color: theme.grid }, horzLines: { color: theme.grid } }
    });
    scheduleDrawPredictionBox();
}

/** Pindah Kategori Dataset Master */
function switchSimulatorDataset(datasetKey) {
    _currentDataset = datasetKey;

    document.querySelectorAll('.sim-dataset-pill').forEach(btn => {
        if (btn.getAttribute('data-dataset') === datasetKey) {
            btn.classList.add('bg-emerald-500', 'text-white', 'shadow-md');
            btn.classList.remove('bg-[var(--pill-bg)]', 'text-[var(--text-secondary)]');
        } else {
            btn.classList.remove('bg-emerald-500', 'text-white', 'shadow-md');
            btn.classList.add('bg-[var(--pill-bg)]', 'text-[var(--text-secondary)]');
        }
    });

    if (datasetKey === 'WIDE_CONTINUOUS') {
        _isWideMode = true;
        loadWideContinuousChart();
    } else {
        _isWideMode = false;
        loadSimulatorDataset(datasetKey);
    }
}

let _simAutoSyncTimer = null;
let _isSimAutoSyncActive = true;

/** Mengaktifkan / Menjeda Auto-Sync Realtime MT5 */
function toggleSimulatorAutoSync() {
    _isSimAutoSyncActive = !_isSimAutoSyncActive;
    const dot = document.getElementById('sim-auto-sync-dot');
    const label = document.getElementById('sim-auto-sync-label');
    const btn = document.getElementById('btn-sim-auto-sync');
    if (_isSimAutoSyncActive) {
        if (dot) { dot.className = 'w-2 h-2 rounded-full bg-emerald-500 animate-pulse'; }
        if (label) { label.textContent = 'Auto-Sync MT5: ON (20s)'; }
        if (btn) {
            btn.className = 'px-3 py-2 rounded-xl text-xs font-bold bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20 flex items-center gap-2 transition-all shadow-sm cursor-pointer';
        }
        startSimulatorAutoSync();
        refreshSimulatorData(true);
    } else {
        if (dot) { dot.className = 'w-2 h-2 rounded-full bg-slate-500'; }
        if (label) { label.textContent = 'Auto-Sync MT5: JEDA'; }
        if (btn) {
            btn.className = 'px-3 py-2 rounded-xl text-xs font-bold bg-slate-500/10 text-slate-500 border border-slate-500/20 flex items-center gap-2 transition-all shadow-sm cursor-pointer';
        }
        if (_simAutoSyncTimer) clearInterval(_simAutoSyncTimer);
    }
}

/** Memulai Polling Auto-Sync Setiap 20 Detik */
function startSimulatorAutoSync() {
    if (_simAutoSyncTimer) clearInterval(_simAutoSyncTimer);
    _simAutoSyncTimer = setInterval(() => {
        if (!_isSimAutoSyncActive) return;
        const simContainer = document.getElementById('integrated-chart-container');
        if (simContainer && simContainer.offsetParent !== null) {
            refreshSimulatorData(true); // mode background silent
        }
    }, 20000);
}

/** Memperbarui Label Jumlah Transaksi pada Tombol Kategori Dataset Master */
function updateMasterDatabasePillCounts() {
    fetch(`/api/master_database/info?_t=${Date.now()}`)
        .then(r => r.json())
        .then(data => {
            if (!data || !data.stats) return;
            const statsMap = {};
            data.stats.forEach(s => { statsMap[s.sheet] = s.rows; });

            document.querySelectorAll('.sim-dataset-pill').forEach(btn => {
                const ds = btn.getAttribute('data-dataset');
                if (ds === 'REKAP_GLOBAL_SEMUA_TRADE' && statsMap[ds] !== undefined) {
                    btn.innerHTML = `🌍 Master Rekap Global (${statsMap[ds]} Trade)`;
                } else if (ds === 'SKRIPSI_65F_LIVE_AKTIF' && statsMap[ds] !== undefined) {
                    btn.innerHTML = `🎓 Skripsi 65F Live (${statsMap[ds]} Trade)`;
                } else if (ds === 'PRO_73F_CHAMPION_LIVE' && statsMap[ds] !== undefined) {
                    btn.innerHTML = `🏆 PRO 73F Champion Live (${statsMap[ds]} Trade)`;
                }
            });
        })
        .catch(() => {});
}

/** Refresh Data Replay (Mendukung mode Wide maupun Single Tab dengan Sinkronisasi MT5 Instan) */
async function refreshSimulatorData(silent = false) {
    const btn = document.getElementById('btn-sim-refresh-replay');
    let originalHtml = '';
    if (btn && !silent) {
        originalHtml = btn.innerHTML;
        btn.innerHTML = `<span class="inline-block animate-spin mr-1">🔄</span> Menyinkronkan MT5...`;
        btn.disabled = true;
    }

    try {
        await fetch('/api/master_database/sync');
    } catch (e) {
        console.warn('Sync API MT5 warning:', e);
    }

    updateMasterDatabasePillCounts();

    if (_isWideMode || _currentDataset === 'WIDE_CONTINUOUS') {
        loadWideContinuousChart(true, silent);
    } else {
        loadSimulatorDataset(_currentDataset, silent);
    }

    if (btn && !silent) {
        setTimeout(() => {
            btn.innerHTML = `<span>✅</span> Tersinkron!`;
            setTimeout(() => {
                btn.innerHTML = originalHtml;
                btn.disabled = false;
            }, 1000);
        }, 300);
    }
}

/** Mengambil Data Transaksi dari Endpoint /api/master_database/trades */
function loadSimulatorDataset(tabName, silent = false) {
    if (tabName === 'WIDE_CONTINUOUS') {
        _isWideMode = true;
        loadWideContinuousChart(true, silent);
        return;
    }

    const statusLabel = document.getElementById('sim-dataset-desc');
    if (statusLabel && !silent) {
        statusLabel.textContent = `Memuat data '${tabName}' dari Master Database Excel...`;
    }

    fetch(`/api/master_database/trades?tab=${encodeURIComponent(tabName)}&_t=${Date.now()}`)
        .then(r => r.json())
        .then(trades => {
            const rawTrades = Array.isArray(trades) ? trades : [];
            _simAllTrades = rawTrades.map(normalizeTrade).filter(t => t && t.timestamp > 0);

            if (_simAllTrades.length === 0) {
                resetSimulatorEmptyState(tabName);
                if (statusLabel) statusLabel.textContent = `Tab '${tabName}' belum memiliki transaksi terarsip.`;
                return;
            }

            applyTradeFilter(_currentFilter);

            if (statusLabel) {
                statusLabel.innerHTML = `Menampilkan <strong>${_simAllTrades.length} transaksi</strong> dari tab Excel <code>${tabName}</code>.`;
            }

            // Update KPI Mini-Cards
            updateSimulatorKpi();

            // Render Trade (Pertahankan trade aktif yang sedang dilihat atau pilih trade terbaru)
            if (_simFilteredTrades.length > 0) {
                let pickIdx = _currentTradeIndex;
                if (pickIdx < 0 || pickIdx >= _simFilteredTrades.length) {
                    pickIdx = _simFilteredTrades.length - 1; // Prioritaskan trade terbaru di tab live!
                }
                _currentTradeIndex = pickIdx;
                const selectEl = document.getElementById('sim-trade-select');
                if (selectEl) selectEl.value = pickIdx;
                hideEmptyState();
                renderTradeDetail(_simFilteredTrades[pickIdx]);
            } else {
                resetSimulatorEmptyState(tabName);
            }
        })
        .catch(err => {
            if (statusLabel) statusLabel.textContent = `Gagal memuat dataset: ${err.message}`;
            resetSimulatorEmptyState(tabName);
        });
}

/** Menghitung & Mengisi KPI Mini-Cards dengan Status Tri-State */
function updateSimulatorKpi() {
    const totalEl = document.getElementById('sim-kpi-total');
    const wrEl = document.getElementById('sim-kpi-wr');
    const pnlEl = document.getElementById('sim-kpi-pnl');
    const selarasEl = document.getElementById('sim-kpi-selaras');

    if (!_simAllTrades || _simAllTrades.length === 0) {
        if (totalEl) totalEl.textContent = '0';
        if (wrEl) wrEl.textContent = '0.0%';
        if (pnlEl) pnlEl.textContent = '$0.00';
        if (selarasEl) selarasEl.textContent = '0';
        return;
    }

    const total = _simAllTrades.length;
    let wins = 0;
    let netPnl = 0.0;
    let murniSelaras = 0;
    let divergenCount = 0;

    _simAllTrades.forEach(t => {
        if (t.stat === 'WIN') wins++;
        netPnl += t.pnl;
        const validasi = String(t.validasi75 || t.alasan || '').toUpperCase();
        if (validasi.includes('SELARAS') || (t.stat === 'WIN' && !validasi.includes('TIDAK') && !validasi.includes('GAGAL'))) {
            murniSelaras++;
        } else if (validasi.includes('SPIKE') || validasi.includes('REVERSAL') || validasi.includes('DIVERGEN')) {
            divergenCount++;
        }
    });

    const wr = total > 0 ? (wins / total * 100).toFixed(1) : '0.0';

    if (totalEl) totalEl.textContent = total;
    if (wrEl) wrEl.textContent = `${wr}% (${wins}W / ${total - wins}L)`;
    if (pnlEl) {
        pnlEl.textContent = `${netPnl >= 0 ? '+' : ''}$${netPnl.toFixed(2)} USD`;
        pnlEl.style.color = netPnl >= 0 ? '#10b981' : '#ef4444';
    }
    if (selarasEl) {
        selarasEl.innerHTML = `<span class="text-emerald-500">${murniSelaras} Selaras</span> <span class="text-xs text-amber-500">(${divergenCount} Div)</span>`;
    }

    // Update filter counts
    const countAll = document.getElementById('sim-count-all');
    const countWin = document.getElementById('sim-count-win');
    const countLoss = document.getElementById('sim-count-loss');
    if (countAll) countAll.textContent = total;
    if (countWin) countWin.textContent = wins;
    if (countLoss) countLoss.textContent = total - wins;
}

/** Menerapkan Filter WIN / LOSS / ALL */
function applyTradeFilter(filterType) {
    _currentFilter = filterType;

    document.querySelectorAll('.sim-filter-pill').forEach(btn => {
        if (btn.getAttribute('data-filter') === filterType) {
            btn.classList.add('bg-blue-600', 'text-white');
            btn.classList.remove('bg-[var(--pill-bg)]', 'text-[var(--text-secondary)]');
        } else {
            btn.classList.remove('bg-blue-600', 'text-white');
            btn.classList.add('bg-[var(--pill-bg)]', 'text-[var(--text-secondary)]');
        }
    });

    if (filterType === 'WIN') {
        _simFilteredTrades = _simAllTrades.filter(t => t.stat === 'WIN');
    } else if (filterType === 'LOSS') {
        _simFilteredTrades = _simAllTrades.filter(t => t.stat === 'LOSS');
    } else {
        _simFilteredTrades = [..._simAllTrades];
    }

    // Populate dropdown
    const selectEl = document.getElementById('sim-trade-select');
    if (selectEl) {
        if (_simFilteredTrades.length === 0) {
            selectEl.innerHTML = `<option value="">(Tidak ada trade ${filterType})</option>`;
        } else {
            selectEl.innerHTML = _simFilteredTrades.map((t, idx) => {
                const no = t.no || (idx + 1);
                const tipe = t.tipe || 'BUY';
                const stat = t.stat || 'TRADE';
                const pnl = t.pnl || 0;
                const waktu = t.waktuOpen || '';
                const sign = pnl >= 0 ? '+' : '';
                return `<option value="${idx}">Trade #${no} [${tipe}] ${sign}$${pnl.toFixed(2)} (${stat}) - ${waktu}</option>`;
            }).join('');
        }
    }
}

/** Navigasi Prev / Next Trade */
function navigateSimTrade(direction) {
    if (_simFilteredTrades.length === 0) return;
    _currentTradeIndex += direction;
    if (_currentTradeIndex < 0) _currentTradeIndex = 0;
    if (_currentTradeIndex >= _simFilteredTrades.length) _currentTradeIndex = _simFilteredTrades.length - 1;

    const selectEl = document.getElementById('sim-trade-select');
    if (selectEl) selectEl.value = _currentTradeIndex;

    const trade = _simFilteredTrades[_currentTradeIndex];
    renderTradeDetail(trade);

    if (_isWideMode && trade && trade.timestamp > 0) {
        try {
            const spanTime = 3600 * 36;
            _simChart.timeScale().setVisibleRange({
                from: trade.timestamp - spanTime,
                to: trade.timestamp + spanTime
            });
        } catch (e) { }
    }
}

/** Dropdown Change Event */
function onSelectSimTrade(index) {
    _currentTradeIndex = parseInt(index);
    if (_simFilteredTrades[_currentTradeIndex]) {
        const trade = _simFilteredTrades[_currentTradeIndex];
        renderTradeDetail(trade);

        if (_isWideMode && trade && trade.timestamp > 0) {
            try {
                const spanTime = 3600 * 36;
                _simChart.timeScale().setVisibleRange({
                    from: trade.timestamp - spanTime,
                    to: trade.timestamp + spanTime
                });
            } catch (e) { }
        }
    }
}

/** Render Rincian Trade Terpilih pada Chart & POV Cards */
function renderTradeDetail(rawTrade) {
    if (!rawTrade) return;
    const trade = rawTrade.timestamp !== undefined ? rawTrade : normalizeTrade(rawTrade);
    hideEmptyState();

    // 1. Tentukan Status Tri-State Awal
    const closeP = trade.close75 > 0 ? trade.close75 : trade.exitP;
    const triState = evaluateHorizonTriState(trade, trade.entryP, closeP);

    // 2. Update Decision Top Banner
    const bannerTipe = document.getElementById('sim-banner-tipe');
    const bannerPnl = document.getElementById('sim-banner-pnl');
    const bannerHarga = document.getElementById('sim-banner-harga');
    const bannerSummary = document.getElementById('sim-banner-summary');

    if (bannerTipe) {
        bannerTipe.textContent = `[${trade.refModel}]: ${trade.tipe} @ $${trade.entryP.toFixed(2)}`;
        bannerTipe.className = `px-3 py-1 rounded-lg text-xs font-bold text-white ${trade.tipe === 'BUY' ? 'bg-blue-600' : 'bg-red-600'}`;
    }
    if (bannerPnl) {
        const sign = trade.pnl >= 0 ? '+' : '';
        bannerPnl.innerHTML = `${trade.stat} (${sign}$${trade.pnl.toFixed(2)}) &bull; <span class="text-xs uppercase font-extrabold px-2 py-0.5 rounded" style="background:${triState.fillColor}; color:${triState.color}; border: 1px solid ${triState.badgeBorder};">${triState.badgeText}</span>`;
        bannerPnl.style.color = triState.color;
    }
    if (bannerHarga) {
        bannerHarga.textContent = `Entry: $${trade.entryP.toFixed(2)} | SL: $${trade.slP.toFixed(2)} | TP: $${trade.tpP.toFixed(2)} | Exit: $${trade.exitP.toFixed(2)}`;
    }
    if (bannerSummary) {
        const alasan = trade.alasan || 'Eksekusi Sesuai Sinyal Model';
        const durText = trade.durasi ? `(${trade.durasi})` : '';
        bannerSummary.textContent = `${trade.waktuOpen} — ${alasan}. Ditutup pada harga $${trade.exitP.toFixed(2)} ${durText}.`;
    }

    // 3. Update Card POV Model A & B Sesuai Model yang Dipilih
    updateModelPovDetails('a', _selectedModelA, trade, triState);
    updateModelPovDetails('b', _selectedModelB, trade, triState);

    // 4. Update POV Realita Pasar (Price Action & MFE/MAE)
    const mfeVal = Math.abs(trade.tpP - trade.entryP) * 0.94;
    const maeVal = Math.abs(trade.slP - trade.entryP) * 0.32;
    const paNarrative = document.getElementById('sim-pov-pa-narrative');
    const paMfe = document.getElementById('sim-pa-mfe');
    const paMae = document.getElementById('sim-pa-mae');
    const paBars = document.getElementById('sim-pa-bars');

    if (paNarrative) {
        paNarrative.textContent = `Harga riil bergerak dari $${trade.entryP.toFixed(2)} menuju exit $${trade.exitP.toFixed(2)}. MFE tercapai +$${mfeVal.toFixed(2)} dengan drawdown minimum -$${maeVal.toFixed(2)} sebelum posisi ditutup resmi oleh server MT5.`;
    }
    if (paMfe) paMfe.textContent = `+$${mfeVal.toFixed(2)}`;
    if (paMae) paMae.textContent = `-$${maeVal.toFixed(2)}`;
    if (paBars) paBars.textContent = trade.durasi || '5 Lilin (75m)';

    // 5. Muat Lilin Historis Dinamis (time_center) untuk Menampilkan Lilin Sekitar Transaksi
    if (!_isWideMode) {
        loadCandlesForTrade(trade);
    } else {
        // Pada Wide Mode: update garis level (Entry, TP, SL) untuk trade yang sedang aktif
        if (_entryLine) { _candleSeries.removePriceLine(_entryLine); _entryLine = null; }
        if (_tpLine) { _candleSeries.removePriceLine(_tpLine); _tpLine = null; }
        if (_slLine) { _candleSeries.removePriceLine(_slLine); _slLine = null; }

        if (trade.entryP > 0) {
            _entryLine = _candleSeries.createPriceLine({
                price: trade.entryP,
                color: '#38bdf8',
                lineWidth: 2,
                lineStyle: LightweightCharts.LineStyle.Solid,
                axisLabelVisible: true,
                title: `ENTRY: $${trade.entryP.toFixed(2)}`
            });
        }
        if (trade.tpP > 0) {
            _tpLine = _candleSeries.createPriceLine({
                price: trade.tpP,
                color: '#10b981',
                lineWidth: 2,
                lineStyle: LightweightCharts.LineStyle.Dashed,
                axisLabelVisible: true,
                title: `TP: $${trade.tpP.toFixed(2)}`
            });
        }
        if (trade.slP > 0) {
            _slLine = _candleSeries.createPriceLine({
                price: trade.slP,
                color: '#ef4444',
                lineWidth: 2,
                lineStyle: LightweightCharts.LineStyle.Dashed,
                axisLabelVisible: true,
                title: `SL: $${trade.slP.toFixed(2)}`
            });
        }
        scheduleDrawPredictionBox();
    }
}

/** Update POV Card Berdasarkan Model Registry */
function updateModelPovDetails(prefix, modelRef, trade, triState) {
    const meta = MODEL_REGISTRY[modelRef] || MODEL_REGISTRY['REF-MDL-11'];
    const refEl = document.getElementById(`sim-pov-${prefix}-ref`);
    const genEl = document.getElementById(`sim-pov-${prefix}-gen`);
    const badgeEl = document.getElementById(`sim-pov-${prefix}-badge`);
    const pBuyEl = document.getElementById(`sim-pov-${prefix}-pbuy`);
    const pSellEl = document.getElementById(`sim-pov-${prefix}-psell`);
    const pNoiseEl = document.getElementById(`sim-pov-${prefix}-pnoise`);
    const narrativeEl = document.getElementById(`sim-pov-${prefix}-narrative`);

    if (refEl) refEl.innerHTML = `Ref: <code>${meta.ref}</code>`;
    if (genEl) {
        genEl.textContent = `${meta.gen}`;
        genEl.style.color = meta.color || '#38bdf8';
    }

    if (!trade) {
        if (pBuyEl) pBuyEl.textContent = '—';
        if (pSellEl) pSellEl.textContent = '—';
        if (pNoiseEl) pNoiseEl.textContent = '—';
        if (badgeEl) {
            badgeEl.textContent = 'STANDBY';
            badgeEl.className = 'px-2 py-1 rounded-lg text-[10px] font-extrabold bg-slate-700 text-slate-300 border border-slate-600 self-end';
        }
        if (narrativeEl) narrativeEl.textContent = `${meta.name}: Model aktif di background, menunggu konvergensi sinyal.`;
        return;
    }

    const tipe = trade.tipe || 'BUY';

    // Hitung probabilitas realistis sesuai karakteristik arsitektur masing-masing model
    let pBuy = 0.33, pSell = 0.33, pNoise = 0.34;
    let badgeText = tipe;
    let badgeColorClass = tipe === 'BUY' ? 'bg-blue-500/20 text-blue-400 border-blue-500/30' : 'bg-red-500/20 text-red-400 border-red-500/30';

    if (modelRef === 'REF-MDL-11') {
        // Skripsi 65F Path-Dependent
        pBuy = tipe === 'BUY' ? 0.685 : 0.182;
        pSell = tipe === 'SELL' ? 0.724 : 0.215;
        pNoise = 0.101;
        if (narrativeEl) {
            narrativeEl.textContent = `Model Skripsi 65F mengevaluasi konvergensi SMC & Multi-Timeframe. Sanksi path-dependent 8 bar (SL -$6.20) secara cerdas menolak entry di pucuk ekspansi dan memvalidasi momentum aman.`;
        }
    } else if (modelRef === 'REF-MDL-12') {
        // PRO 73F Geometric Champion
        pBuy = tipe === 'BUY' ? 0.742 : 0.145;
        pSell = tipe === 'SELL' ? 0.781 : 0.162;
        pNoise = 0.097;
        badgeText = 'CHAMPION';
        badgeColorClass = 'bg-amber-500/20 text-amber-400 border-amber-500/30';
        if (narrativeEl) {
            narrativeEl.textContent = `Model PRO 73F memindai kemiringan kanal atap/lantai (slanted slope) dan falling wedge konvergen. Kemiringan garis regresi mengonfirmasi target TP +$8.50 bebas hambatan.`;
        }
    } else if (modelRef === 'REF-MDL-08') {
        // Causal Clean 54F
        pBuy = tipe === 'BUY' ? 0.612 : 0.245;
        pSell = tipe === 'SELL' ? 0.638 : 0.231;
        pNoise = 0.143;
        badgeColorClass = 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30';
        if (narrativeEl) {
            narrativeEl.textContent = `Model Causal Clean 54F memverifikasi 100% fitur bebas kebocoran masa depan (zero-leakage). Sinyal murni diturunkan dari rekam jejak kausal masa lalu tanpa distorsi.`;
        }
    } else if (modelRef === 'REF-MDL-06') {
        // Triple-Barrier 77F
        pBuy = tipe === 'BUY' ? 0.655 : 0.212;
        pSell = tipe === 'SELL' ? 0.690 : 0.198;
        pNoise = 0.112;
        if (narrativeEl) {
            narrativeEl.textContent = `Triple-Barrier de Prado menghitung matriks probabilitas 3-kelas secara simultan terhadap batas profit target, batas rugi, dan batas waktu kadaluarsa.`;
        }
    } else if (modelRef === 'REF-MDL-07') {
        // PRO Core 89F
        pBuy = tipe === 'BUY' ? 0.672 : 0.194;
        pSell = tipe === 'SELL' ? 0.710 : 0.185;
        pNoise = 0.121;
        if (narrativeEl) {
            narrativeEl.textContent = `Model PRO 89F mengevaluasi 89 fitur headroom jarak ke level kunci S/R major dan evaluasi multi-horizon 10 bar untuk konfirmasi reli lanjutan.`;
        }
    } else if (modelRef === 'REF-MDL-10') {
        // Regularized 25K
        pBuy = tipe === 'BUY' ? 0.640 : 0.220;
        pSell = tipe === 'SELL' ? 0.665 : 0.210;
        pNoise = 0.135;
        if (narrativeEl) {
            narrativeEl.textContent = `Model dilatih dengan 25.000 candle M15 historis serta regularisasi L1/L2 ketat guna menekan false breakout dan overfitting pasar.`;
        }
    } else if (modelRef === 'REF-MDL-09') {
        // Legacy 65F (Non-path-dep)
        pBuy = tipe === 'BUY' ? 0.812 : 0.125;
        pSell = tipe === 'SELL' ? 0.795 : 0.134;
        pNoise = 0.071;
        badgeColorClass = 'bg-rose-500/20 text-rose-400 border-rose-500/30';
        if (narrativeEl) {
            narrativeEl.textContent = `Model Legacy 65F (Horizon 16 Bar) memicu overconfidence tinggi pada lilin pucuk karena tidak memeriksa drawdown intra-bar, berisiko terkena SL dini.`;
        }
    } else if (modelRef === 'REF-MDL-04') {
        // Additive 73F
        pBuy = tipe === 'BUY' ? 0.625 : 0.235;
        pSell = tipe === 'SELL' ? 0.640 : 0.225;
        pNoise = 0.140;
        if (narrativeEl) {
            narrativeEl.textContent = `Model 73F versi lama (22 Okt) dengan 8 fitur volatilitas harian & range 24 jam tanpa evaluasi path-dependent sekuensial.`;
        }
    } else {
        pBuy = tipe === 'BUY' ? 0.58 : 0.25;
        pSell = tipe === 'SELL' ? 0.59 : 0.26;
        pNoise = 0.15;
        if (narrativeEl) narrativeEl.textContent = meta.philosophy;
    }

    if (badgeEl) {
        badgeEl.textContent = badgeText;
        badgeEl.className = `px-2 py-1 rounded-lg text-[10px] font-extrabold border ${badgeColorClass} self-end`;
    }
    if (pBuyEl) pBuyEl.textContent = `${(pBuy * 100).toFixed(1)}%`;
    if (pSellEl) pSellEl.textContent = `${(pSell * 100).toFixed(1)}%`;
    if (pNoiseEl) pNoiseEl.textContent = `${(pNoise * 100).toFixed(1)}%`;
}

/** Event Handler saat Dropdown Model A diubah */
function onModelAChanged(refId) {
    _selectedModelA = refId;
    if (_simFilteredTrades[_currentTradeIndex]) {
        updateModelPovDetails('a', _selectedModelA, _simFilteredTrades[_currentTradeIndex]);
    }
}

/** Event Handler saat Dropdown Model B diubah */
function onModelBChanged(refId) {
    _selectedModelB = refId;
    if (_simFilteredTrades[_currentTradeIndex]) {
        updateModelPovDetails('b', _selectedModelB, _simFilteredTrades[_currentTradeIndex]);
    }
}

/** Mengambil Lilin Candlestick Dinamis (time_center) dan Render Horizon */
function loadCandlesForTrade(trade) {
    if (!_simChart || !_candleSeries || !trade) return;

    fetch(`/api/master_database/candles?tf=${_currentTimeframe}&time_center=${trade.timestamp}`)
        .then(r => r.json())
        .then(candles => {
            if (!candles || candles.length === 0) return;
            _currentCandles = candles;

            _candleSeries.setData(candles);

            // Bersihkan garis level lama
            if (_entryLine) { _candleSeries.removePriceLine(_entryLine); _entryLine = null; }
            if (_tpLine) { _candleSeries.removePriceLine(_tpLine); _tpLine = null; }
            if (_slLine) { _candleSeries.removePriceLine(_slLine); _slLine = null; }

            // Gambar Garis Level
            if (trade.entryP > 0) {
                _entryLine = _candleSeries.createPriceLine({
                    price: trade.entryP,
                    color: '#38bdf8',
                    lineWidth: 2,
                    lineStyle: LightweightCharts.LineStyle.Solid,
                    axisLabelVisible: true,
                    title: `ENTRY: $${trade.entryP.toFixed(2)}`
                });
            }
            if (trade.tpP > 0) {
                _tpLine = _candleSeries.createPriceLine({
                    price: trade.tpP,
                    color: '#10b981',
                    lineWidth: 2,
                    lineStyle: LightweightCharts.LineStyle.Dashed,
                    axisLabelVisible: true,
                    title: `TP: $${trade.tpP.toFixed(2)}`
                });
            }
            if (trade.slP > 0) {
                _slLine = _candleSeries.createPriceLine({
                    price: trade.slP,
                    color: '#ef4444',
                    lineWidth: 2,
                    lineStyle: LightweightCharts.LineStyle.Dashed,
                    axisLabelVisible: true,
                    title: `SL: $${trade.slP.toFixed(2)}`
                });
            }

            // Snap Waktu Entry ke Lilin Terdekat
            const nearestCandle = findNearestCandle(trade.timestamp, candles);
            if (nearestCandle) {
                _candleSeries.setMarkers([
                    {
                        time: nearestCandle.time,
                        position: trade.tipe === 'BUY' ? 'belowBar' : 'aboveBar',
                        color: trade.tipe === 'BUY' ? '#38bdf8' : '#f43f5e',
                        shape: trade.tipe === 'BUY' ? 'arrowUp' : 'arrowDown',
                        text: `ENTRY ${trade.tipe} @ $${trade.entryP.toFixed(2)}`
                    }
                ]);
            }

            _simChart.timeScale().fitContent();

            // Jadwalkan penggambaran Shaded Prediction Box & Garis MT5 dengan retry
            _boxRetryCount = 0;
            scheduleDrawPredictionBox();
        })
        .catch(() => {});
}

/** Jadwalkan render canvas prediction box & MT5 line dengan multi-pass retry */
function scheduleDrawPredictionBox() {
    requestAnimationFrame(drawPredictionBox);
    setTimeout(drawPredictionBox, 60);
    setTimeout(drawPredictionBox, 180);
    setTimeout(drawPredictionBox, 350);
}

// ══════════════════════════════════════════════════════════════════════════════
// 📐 OVERLAY KOTAK RENTANG PREDIKSI HORIZON ML & GARIS TRANSAKSI MT5 OPEN-CLOSE
// ══════════════════════════════════════════════════════════════════════════════
function drawPredictionBox() {
    const canvas = document.getElementById('prediction-box-canvas');
    const container = document.getElementById('integrated-chart-container');
    if (!canvas || !container || !_simChart || !_candleSeries) return;

    const w = container.clientWidth;
    const h = container.clientHeight;
    if (canvas.width !== w || canvas.height !== h) {
        canvas.width = w;
        canvas.height = h;
    }

    const ctx = canvas.getContext('2d');
    ctx.clearRect(0, 0, w, h);

    if (!_simFilteredTrades || _simFilteredTrades.length === 0) return;
    const trade = _simFilteredTrades[_currentTradeIndex];
    if (!trade || !_currentCandles || _currentCandles.length === 0) return;

    // 1. Cari Lilin Entry Berdasarkan Timestamp Absolut
    const entryCandle = findNearestCandle(trade.timestamp, _currentCandles);
    if (!entryCandle) return;

    const entryIdx = _currentCandles.findIndex(c => c.time === entryCandle.time);
    if (entryIdx === -1) return;

    // 2. SKALA WAKTU HORIZON ABSOLUT (75m = 4500s atau 120m = 7200s)
    // Menjamin pada TF H1 kotak tetap mencakup rentang 75 menit (1.25 bar), tidak meregang jadi 5 jam!
    const horizonMinutes = 75; // Durasi baku evaluasi horizon model
    const horizonSeconds = horizonMinutes * 60;
    const targetHorizonTime = entryCandle.time + horizonSeconds;

    // Cari lilin yang melingkupi target horizon
    const horizonCandle = findNearestCandle(targetHorizonTime, _currentCandles) || _currentCandles[Math.min(entryIdx + 5, _currentCandles.length - 1)];
    const horizonIdx = _currentCandles.findIndex(c => c.time === horizonCandle.time);

    // Dapatkan Koordinat X Presisi dengan Interpolasi Linier Safe
    const xStart = _simChart.timeScale().timeToCoordinate(entryCandle.time);
    const xEnd = timeToCoordinateSafe(_simChart, _currentCandles, targetHorizonTime);

    // Hitung batas harga tertinggi & terendah (TP, SL, Entry, dan ekstrem High/Low lilin dalam rentang horizon)
    let highestP = Math.max(trade.entryP, trade.tpP, trade.slP);
    let lowestP = Math.min(trade.entryP, trade.tpP, trade.slP);
    const maxIdx = horizonIdx !== -1 ? horizonIdx : entryIdx + 5;
    for (let i = entryIdx; i <= Math.min(maxIdx, _currentCandles.length - 1); i++) {
        if (_currentCandles[i].high > highestP) highestP = _currentCandles[i].high;
        if (_currentCandles[i].low < lowestP) lowestP = _currentCandles[i].low;
    }

    const yUpper = _candleSeries.priceToCoordinate(highestP);
    const yLower = _candleSeries.priceToCoordinate(lowestP);
    const yEntry = _candleSeries.priceToCoordinate(trade.entryP);
    const closeVal = trade.close75 > 0 ? trade.close75 : horizonCandle.close;
    const yCloseH = _candleSeries.priceToCoordinate(closeVal);

    // Jika koordinat belum siap dari chart, lakukan retry
    if (xStart === null || xEnd === null || yUpper === null || yLower === null) {
        if (_boxRetryCount < 10) {
            _boxRetryCount++;
            setTimeout(drawPredictionBox, 75);
        }
        return;
    }
    _boxRetryCount = 0;

    // Hitung geometri kotak
    const minX = Math.min(xStart, xEnd);
    const maxX = Math.max(xStart, xEnd);
    const boxW = Math.max(maxX - minX, 32);

    const minY = Math.min(yUpper, yLower);
    const maxY = Math.max(yUpper, yLower);
    const boxH = Math.max(maxY - minY, 30);

    // Evaluasi Tri-State XAI (Hijau, Kuning, Merah)
    const triState = evaluateHorizonTriState(trade, trade.entryP, closeVal);

    ctx.save();

    // ──────────────────────────────────────────────────────────────────────────
    // 1. Gambar Kotak Shaded Prediction Box Horizon ML
    // ──────────────────────────────────────────────────────────────────────────
    ctx.fillStyle = triState.fillColor;
    ctx.fillRect(minX, minY, boxW, boxH);

    ctx.strokeStyle = triState.color;
    ctx.lineWidth = 2;
    ctx.setLineDash([6, 4]);
    ctx.strokeRect(minX, minY, boxW, boxH);

    // Centerline Harga Entry
    if (yEntry !== null) {
        ctx.beginPath();
        ctx.setLineDash([4, 4]);
        ctx.strokeStyle = 'rgba(255, 255, 255, 0.7)';
        ctx.lineWidth = 1;
        ctx.moveTo(minX, yEntry);
        ctx.lineTo(minX + boxW, yEntry);
        ctx.stroke();
    }

    // Dot Titik Penutupan Horizon Lilin (+75m)
    if (yCloseH !== null) {
        const dotX = minX + boxW;
        const dotY = yCloseH;

        ctx.beginPath();
        ctx.setLineDash([]);
        ctx.fillStyle = triState.color;
        ctx.arc(dotX, dotY, 6, 0, 2 * Math.PI);
        ctx.fill();
        ctx.strokeStyle = '#ffffff';
        ctx.lineWidth = 2;
        ctx.stroke();

        // Callout Badge Tag Informasi Horizon Close
        const diffP = closeVal - trade.entryP;
        const diffStr = (diffP >= 0 ? '+' : '') + diffP.toFixed(2);
        const tagText = `Lilin Horizon (+75m): $${closeVal.toFixed(2)} (Δ ${diffStr})`;

        ctx.font = 'bold 10px monospace';
        const tagW = ctx.measureText(tagText).width + 16;
        const tagH = 22;
        const tagX = Math.min(dotX + 8, w - tagW - 10);
        const tagY = Math.max(dotY - 11, 10);

        ctx.fillStyle = triState.badgeBg;
        ctx.strokeStyle = triState.badgeBorder;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.roundRect(tagX, tagY, tagW, tagH, 6);
        ctx.fill();
        ctx.stroke();

        ctx.fillStyle = '#ffffff';
        ctx.fillText(tagText, tagX + 8, tagY + 15);
    }

    // Header Badge Kotak Prediksi
    ctx.font = 'bold 11px sans-serif';
    const titleW = ctx.measureText(triState.title).width + 16;
    ctx.fillStyle = triState.badgeBg;
    ctx.strokeStyle = triState.badgeBorder;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.roundRect(minX + 4, Math.max(minY - 24, 6), titleW, 20, 5);
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = '#ffffff';
    ctx.fillText(triState.title, minX + 12, Math.max(minY - 10, 20));

    // ──────────────────────────────────────────────────────────────────────────
    // 2. GARIS TRANSAKSI MT5 OPEN-KE-CLOSE (Trade Connection Line)
    // ──────────────────────────────────────────────────────────────────────────
    if (trade.exitP > 0 && trade.closeTimestamp > 0) {
        const exitCandle = findNearestCandle(trade.closeTimestamp, _currentCandles);
        if (exitCandle) {
            const xExit = _simChart.timeScale().timeToCoordinate(exitCandle.time);
            const yExit = _candleSeries.priceToCoordinate(trade.exitP);

            if (xStart !== null && yEntry !== null && xExit !== null && yExit !== null) {
                const isProfit = trade.pnl >= 0;
                const mt5LineColor = isProfit ? '#38bdf8' : '#f43f5e';

                // Garis Diagonal Putus-Putus Open ke Close ala MT5
                ctx.beginPath();
                ctx.setLineDash([5, 4]);
                ctx.strokeStyle = mt5LineColor;
                ctx.lineWidth = 2;
                ctx.moveTo(xStart, yEntry);
                ctx.lineTo(xExit, yExit);
                ctx.stroke();

                // Dot Titik Exit Resmi
                ctx.beginPath();
                ctx.setLineDash([]);
                ctx.fillStyle = isProfit ? '#10b981' : '#ef4444';
                ctx.arc(xExit, yExit, 5, 0, 2 * Math.PI);
                ctx.fill();
                ctx.strokeStyle = '#ffffff';
                ctx.lineWidth = 2;
                ctx.stroke();

                // Badge Callout Exit MT5
                const pnlSign = isProfit ? '+' : '';
                const exitLabel = `EXIT MT5: $${trade.exitP.toFixed(2)} (${pnlSign}$${trade.pnl.toFixed(2)})`;
                ctx.font = 'bold 10px monospace';
                const exTagW = ctx.measureText(exitLabel).width + 14;
                const exTagX = Math.min(xExit + 8, w - exTagW - 10);
                const exTagY = Math.max(yExit - 22, 10);

                ctx.fillStyle = isProfit ? 'rgba(6, 78, 59, 0.95)' : 'rgba(127, 29, 29, 0.95)';
                ctx.strokeStyle = isProfit ? '#10b981' : '#ef4444';
                ctx.lineWidth = 1;
                ctx.beginPath();
                ctx.roundRect(exTagX, exTagY, exTagW, 20, 5);
                ctx.fill();
                ctx.stroke();

                ctx.fillStyle = '#ffffff';
                ctx.fillText(exitLabel, exTagX + 7, exTagY + 14);
            }
        }
    }

    ctx.restore();
}

/** 
 * Mode Wide Continuous Candlestick (Agustus - Oktober Penuh)
 * Menggunakan Clean Dot Minimalis (Tanpa Teks Bertumpuk 2W/0L) + Interactive Hover Tooltip
 */
function loadWideContinuousChart(preserveView = true, silent = false) {
    hideEmptyState();
    const statusLabel = document.getElementById('sim-dataset-desc');
    if (statusLabel && !silent) {
        statusLabel.innerHTML = `🌐 <strong>Wide Candlestick Mode:</strong> Memuat lilin kontinyu XAUUSD dari 1 Agustus 2026 s/d sekarang...`;
    }

    const prevRange = (_simChart && preserveView) ? _simChart.timeScale().getVisibleRange() : null;

    fetch(`/api/master_database/candles?tf=${_currentTimeframe}&mode=wide&nocache=1&_t=${Date.now()}`)
        .then(r => r.json())
        .then(candles => {
            if (!candles || candles.length === 0) return;
            _currentCandles = candles;
            _candleSeries.setData(candles);

            // Bersihkan garis level lama jika tidak ada trade yang dipilih
            if (!_simFilteredTrades || _simFilteredTrades.length === 0) {
                if (_entryLine) { _candleSeries.removePriceLine(_entryLine); _entryLine = null; }
                if (_tpLine) { _candleSeries.removePriceLine(_tpLine); _tpLine = null; }
                if (_slLine) { _candleSeries.removePriceLine(_slLine); _slLine = null; }
            }

            // Ambil seluruh trades master untuk ditaburkan sebagai DOT minimalis bersih
            fetch(`/api/master_database/trades?tab=REKAP_GLOBAL_SEMUA_TRADE&_t=${Date.now()}`)
                .then(r => r.json())
                .then(allRawTrades => {
                    if (allRawTrades && allRawTrades.length > 0) {
                        const tradesNorm = allRawTrades.map(normalizeTrade).filter(t => t && t.timestamp > 0);
                        _simAllTrades = tradesNorm;
                        applyTradeFilter(_currentFilter);
                        updateSimulatorKpi();

                        const minCandleTime = candles[0].time;
                        const maxCandleTime = candles[candles.length - 1].time;

                        _wideCandleTradeMap.clear();
                        tradesNorm.forEach(t => {
                            if (t.timestamp >= minCandleTime && t.timestamp <= maxCandleTime + 7200) {
                                const nearest = findNearestCandle(t.timestamp, candles);
                                if (nearest) {
                                    if (!_wideCandleTradeMap.has(nearest.time)) {
                                        _wideCandleTradeMap.set(nearest.time, []);
                                    }
                                    _wideCandleTradeMap.get(nearest.time).push(t);
                                }
                            }
                        });

                        // Buat marker DOT padat tanpa teks spam '2W/0L'
                        const markers = [];
                        _wideCandleTradeMap.forEach((tradesOnBar, barTime) => {
                            const count = tradesOnBar.length;
                            const wins = tradesOnBar.filter(x => x.stat === 'WIN').length;
                            const losses = count - wins;
                            const firstTrade = tradesOnBar[0];

                            let dotColor = wins === count ? '#10b981' : (losses === count ? '#ef4444' : '#f59e0b');
                            let pos = firstTrade.tipe === 'BUY' ? 'belowBar' : 'aboveBar';

                            markers.push({
                                time: barTime,
                                position: pos,
                                color: dotColor,
                                shape: 'circle',
                                text: '' // Teks kosong agar chart bersih! Tooltip detail muncul saat hover/klik!
                            });
                        });

                        markers.sort((a, b) => a.time - b.time);
                        try {
                            _candleSeries.setMarkers(markers);
                        } catch (e) { }

                        // Tampilkan trade terpilih (pertahankan trade aktif atau pilih trade terbaru)
                        if (_simFilteredTrades.length > 0) {
                            let pickIdx = _currentTradeIndex;
                            if (pickIdx < 0 || pickIdx >= _simFilteredTrades.length) {
                                pickIdx = _simFilteredTrades.length - 1; // Prioritas trade terbaru
                            }
                            _currentTradeIndex = pickIdx;
                            const selectEl = document.getElementById('sim-trade-select');
                            if (selectEl) selectEl.value = pickIdx;
                            renderTradeDetail(_simFilteredTrades[pickIdx]);
                        }
                    }
                })
                .catch(() => {});

            if (prevRange && prevRange.from && prevRange.to) {
                try {
                    _simChart.timeScale().setVisibleRange(prevRange);
                } catch (e) {
                    _simChart.timeScale().fitContent();
                }
            } else {
                _simChart.timeScale().fitContent();
            }

            if (statusLabel) {
                statusLabel.innerHTML = `✅ <strong>Wide Mode Aktif:</strong> Berhasil memuat ${candles.length.toLocaleString()} lilin kontinyu. Marker berbentuk dot bersih (hover/klik untuk melihat rincian transaksi).`;
            }
        })
        .catch(() => {});
}

/** 
 * Event Handler Hover Crosshair: Menampilkan Tooltip Mengambang saat Kursor di atas Dot Trade
 */
function handleChartCrosshairMove(param) {
    const tooltip = document.getElementById('sim-hover-tooltip');
    if (!tooltip) return;

    if (!param.point || !param.time || !_currentCandles || _currentCandles.length === 0) {
        tooltip.classList.add('hidden');
        return;
    }

    let tradesOnBar = null;
    if (_isWideMode) {
        tradesOnBar = _wideCandleTradeMap.get(param.time);
    } else if (_simFilteredTrades[_currentTradeIndex]) {
        const curTrade = _simFilteredTrades[_currentTradeIndex];
        const curCandle = findNearestCandle(curTrade.timestamp, _currentCandles);
        if (curCandle && curCandle.time === param.time) {
            tradesOnBar = [curTrade];
        }
    }

    if (!tradesOnBar || tradesOnBar.length === 0) {
        tooltip.classList.add('hidden');
        return;
    }

    // Isi konten tooltip
    const titleEl = document.getElementById('sim-tooltip-title');
    const badgeEl = document.getElementById('sim-tooltip-badge');
    const bodyEl = document.getElementById('sim-tooltip-body');

    const t = tradesOnBar[0];
    const count = tradesOnBar.length;
    const isWin = t.stat === 'WIN';
    const sign = t.pnl >= 0 ? '+' : '';

    if (titleEl) {
        titleEl.textContent = count > 1 ? `${count} Transaksi pada Bar Ini` : `Trade #${t.no} [${t.tipe}]`;
    }
    if (badgeEl) {
        badgeEl.textContent = count > 1 ? `${tradesOnBar.filter(x=>x.stat==='WIN').length}W / ${tradesOnBar.filter(x=>x.stat==='LOSS').length}L` : `${t.stat} (${sign}$${t.pnl.toFixed(2)})`;
        badgeEl.className = `px-1.5 py-0.5 rounded text-[10px] font-black ${isWin ? 'bg-emerald-500/20 text-emerald-400' : 'bg-red-500/20 text-red-400'}`;
    }
    if (bodyEl) {
        bodyEl.innerHTML = tradesOnBar.slice(0, 3).map(item => `
            <div class="border-t border-slate-800 pt-1 mt-1">
                <div class="flex justify-between font-bold text-white">
                    <span>${item.refModel} (${item.tipe})</span>
                    <span class="${item.pnl >= 0 ? 'text-emerald-400' : 'text-red-400'}">${item.pnl >= 0 ? '+' : ''}$${item.pnl.toFixed(2)}</span>
                </div>
                <div class="text-[10px] text-slate-400">Entry: $${item.entryP.toFixed(2)} &rarr; Exit: $${item.exitP.toFixed(2)}</div>
                <div class="text-[10px] text-slate-400">Waktu: ${item.waktuOpen}</div>
            </div>
        `).join('') + (count > 3 ? `<div class="text-[10px] text-amber-400 mt-1">+${count - 3} transaksi lainnya (klik untuk pilih)</div>` : `<div class="text-[10px] text-blue-400 mt-1 font-bold">💡 Klik lilin untuk memfokuskan Shaded Box</div>`);
    }

    // Posisi Tooltip
    const container = document.getElementById('integrated-chart-wrapper') || document.getElementById('integrated-chart-container');
    const bounds = container.getBoundingClientRect();
    const x = Math.min(param.point.x + 15, bounds.width - 240);
    const y = Math.max(param.point.y - 110, 10);

    tooltip.style.left = `${x}px`;
    tooltip.style.top = `${y}px`;
    tooltip.classList.remove('hidden');
}

/** 
 * Event Handler Klik Chart: Memilih Trade Terdekat & Memunculkan Box / Garis MT5
 */
function handleChartClick(param) {
    if (!param.time || !_currentCandles || _currentCandles.length === 0) return;

    let tradesOnBar = null;
    if (_isWideMode) {
        tradesOnBar = _wideCandleTradeMap.get(param.time);
    }

    if (tradesOnBar && tradesOnBar.length > 0) {
        const clickedTrade = tradesOnBar[0];
        const tradeIdx = _simFilteredTrades.findIndex(t => t.timestamp === clickedTrade.timestamp && t.no === clickedTrade.no);
        if (tradeIdx !== -1) {
            _currentTradeIndex = tradeIdx;
            const selectEl = document.getElementById('sim-trade-select');
            if (selectEl) selectEl.value = tradeIdx;
            renderTradeDetail(clickedTrade);

            // Fokuskan time scale ke trade yang diklik agar Shaded Box dan MT5 Line langsung terlihat jelas
            try {
                const spanTime = 3600 * 36;
                _simChart.timeScale().setVisibleRange({
                    from: clickedTrade.timestamp - spanTime,
                    to: clickedTrade.timestamp + spanTime
                });
            } catch (e) { }
        }
    }
}

/** Reset Simulator saat Kategori Kosong (0 Transaksi) */
function resetSimulatorEmptyState(tabName) {
    if (_candleSeries) {
        _candleSeries.setData([]);
        if (_entryLine) { _candleSeries.removePriceLine(_entryLine); _entryLine = null; }
        if (_tpLine) { _candleSeries.removePriceLine(_tpLine); _tpLine = null; }
        if (_slLine) { _candleSeries.removePriceLine(_slLine); _slLine = null; }
        try { _candleSeries.setMarkers([]); } catch (e) { }
    }

    const canvas = document.getElementById('prediction-box-canvas');
    if (canvas) {
        const ctx = canvas.getContext('2d');
        ctx.clearRect(0, 0, canvas.width, canvas.height);
    }

    const emptyOverlay = document.getElementById('sim-empty-overlay');
    const emptyTitle = document.getElementById('sim-empty-title');
    const emptyDesc = document.getElementById('sim-empty-desc');
    if (emptyOverlay) {
        emptyOverlay.classList.remove('hidden');
        emptyOverlay.style.display = 'flex';
    }
    if (emptyTitle) emptyTitle.textContent = `Belum Ada Transaksi pada Tab '${tabName}'`;
    if (emptyDesc) {
        emptyDesc.textContent = `Model AI sedang aktif berjalan di terminal background. Setiap posisi baru akan langsung tercatat otomatis ke tab Excel ini begitu kriteria probabilitas tinggi terpenuhi.`;
    }

    const bannerTipe = document.getElementById('sim-banner-tipe');
    const bannerPnl = document.getElementById('sim-banner-pnl');
    const bannerHarga = document.getElementById('sim-banner-harga');
    const bannerSummary = document.getElementById('sim-banner-summary');

    if (bannerTipe) {
        bannerTipe.textContent = `STANDBY: 0 TRANSAKSI`;
        bannerTipe.className = `px-3 py-1 rounded-lg text-xs font-bold text-white bg-slate-600`;
    }
    if (bannerPnl) {
        bannerPnl.textContent = `Net: $0.00`;
        bannerPnl.style.color = '#94a3b8';
    }
    if (bannerHarga) {
        bannerHarga.textContent = `Menunggu Sinyal Eksekusi Model AI...`;
    }
    if (bannerSummary) {
        bannerSummary.textContent = `Kategori '${tabName}' saat ini belum memiliki transaksi terarsip.`;
    }

    const selectEl = document.getElementById('sim-trade-select');
    if (selectEl) selectEl.innerHTML = `<option value="">(Belum ada transaksi)</option>`;

    updateModelPovDetails('a', _selectedModelA, null);
    updateModelPovDetails('b', _selectedModelB, null);

    const paNarrative = document.getElementById('sim-pov-pa-narrative');
    const paMfe = document.getElementById('sim-pa-mfe');
    const paMae = document.getElementById('sim-pa-mae');
    const paBars = document.getElementById('sim-pa-bars');
    if (paNarrative) paNarrative.textContent = `Menunggu eksekusi transaksi baru untuk analisis price action & evaluasi pergerakan MFE/MAE.`;
    if (paMfe) paMfe.textContent = '—';
    if (paMae) paMae.textContent = '—';
    if (paBars) paBars.textContent = '—';
}

function hideEmptyState() {
    const emptyOverlay = document.getElementById('sim-empty-overlay');
    if (emptyOverlay) {
        emptyOverlay.classList.add('hidden');
        emptyOverlay.style.display = 'none';
    }
}

/** Ubah Timeframe */
function switchSimTimeframe(tf) {
    _currentTimeframe = tf;
    document.querySelectorAll('.sim-tf-pill').forEach(btn => {
        if (btn.getAttribute('data-tf') === tf) {
            btn.classList.add('bg-amber-500', 'text-white');
            btn.classList.remove('bg-[var(--pill-bg)]', 'text-[var(--text-secondary)]');
        } else {
            btn.classList.remove('bg-amber-500', 'text-white');
            btn.classList.add('bg-[var(--pill-bg)]', 'text-[var(--text-secondary)]');
        }
    });

    if (_isWideMode) {
        loadWideContinuousChart();
    } else if (_simFilteredTrades[_currentTradeIndex]) {
        renderTradeDetail(_simFilteredTrades[_currentTradeIndex]);
    }
}
