// Enable F5 and Ctrl+R reload inside PyWebView Desktop App
window.addEventListener('keydown', function(e) {
    if (e.key === 'F5' || (e.ctrlKey && (e.key === 'r' || e.key === 'R'))) {
        e.preventDefault();
        window.location.reload();
    }
});

/**
 * QuantLGB — AI Trading Bot Dashboard Logic (v4.3)
 * Pure Poppins Typography, Stepped Area Equity Curve with Custom Glass Tooltip,
 * Smooth Theme Switcher, Giant ON/OFF Slide Toggles, SVG Donut Gauges,
 * Web Audio API Sound Synthesizer (TP Ceria, SL Sad, Radar Open),
 * Slide-Down Notification Panel, and 16-Column Forward Testing Trade Recap.
 */

// ======== GLOBAL STATE ========
let currentTab = 'dashboard';
let chartInstance = null;
let chartActiveSeries = 'all'; // 'all', 'gain', 'drawdown'
let currentCurveDateFilter = 'Forward Testing Aktif';
let currentCurveIntervalFilter = 'Daily';
let portfolioDataCache = null;
let summaryDataCache = null;
let diagnosticsDataCache = [];
let allTradesJournal = [];
let filteredJournal = [];
let m15DecisionLogs = [];
let proDecisionLogs = [];
let m5DecisionLogs = [];
let m15FilterAction = 'ALL';
let recapFilters = {
    search: '',
    status: 'ALL',
    model: 'M15',
    type: 'ALL'
};

let m15SessionStartTime = Date.now();
let proSessionStartTime = Date.now();
let m5SessionStartTime = Date.now();
let isM15Active = false;
let isProActive = false;
let isM5Active = false;
let botTransitionGraceUntil = { m15: 0, pro: 0, m5: 0 };

// Audio & Notifications State
let audioCtx = null;
let isAudioMuted = false;
let knownNotificationIds = new Set();
let isInitialNotificationFetch = true;
let customTradeState = {
    m15: false,
    m5: false
};

// ======== INITIALIZATION ========
document.addEventListener('DOMContentLoaded', () => {
    // 1. Initialize Theme from localStorage
    try { initTheme(); } catch (e) { console.error('initTheme error:', e); }

    // 2. Tampilkan Tab Secara Instan (Default Dashboard / Hash) agar layar tidak pernah blank
    const hash = window.location.hash.replace('#', '');
    const targetTab = (hash === 'proprietary' && localStorage.getItem('presentationMode') === 'true')
        ? 'dashboard'
        : (['dashboard', 'm15', 'proprietary', 'rekap', 'models', 'simulator'].includes(hash) ? hash : 'dashboard');
    try {
        switchTab(targetTab);
    } catch (e) {
        console.error('switchTab init error:', e);
    }

    // 3. Initial Data Load (Terisolasi per modul dalam try/catch)
    try { fetchLiveData(); } catch (e) {}
    try { fetchPortfolioJourney(); } catch (e) {}
    try { fetchProPortfolioJourney(); } catch (e) {}
    try { fetchRecapTrades(); } catch (e) {}
    try { fetchDiagnosticsData(); } catch (e) {}
    try { fetchNotifications(); } catch (e) {}
    try { loadCustomTradeConfig(); } catch (e) {}
    try { fetchHeadToHeadData(); } catch (e) {}
    if (targetTab === 'models') {
        try { fetchModelRegistryData(); } catch (e) {}
    }

    // 4. Setup Recurring Polling
    setInterval(fetchLiveData, 2500);
    setInterval(fetchPortfolioJourney, 10000);
    setInterval(fetchProPortfolioJourney, 10000);
    setInterval(fetchRecapTrades, 8000);
    setInterval(fetchDiagnosticsData, 8000);
    setInterval(updateClocksAndTimers, 1000);

    // 5. Global Click Listener to close open dropdowns & notification panel
    window.addEventListener('click', (e) => {
        if (!e.target.closest('.relative') && !e.target.closest('#notification-bell-btn') && !e.target.closest('#notification-dropdown-panel')) {
            closeAllDropdowns();
            closeNotificationPanel();
        }
    });

    // 6. Preload PRO data in background
    if (typeof fetchProPortfolioJourney === 'function') {
        try { fetchProPortfolioJourney(); } catch (e) {}
    }
    if (typeof fetchProDiagnosticsData === 'function') {
        try { fetchProDiagnosticsData(); } catch (e) {}
    }
});

// ======== 1. THEME SWITCHING (LIGHT / DARK) ========
function initTheme() {
    const saved = localStorage.getItem('quantlgb_theme');
    if (saved === 'dark') {
        document.body.classList.remove('light-mode');
        document.body.classList.add('dark-mode');
        const sun = document.getElementById('theme-icon-sun');
        const moon = document.getElementById('theme-icon-moon');
        if (sun) sun.classList.add('hidden');
        if (moon) moon.classList.remove('hidden');
    } else {
        document.body.classList.remove('dark-mode');
        document.body.classList.add('light-mode');
        const sun = document.getElementById('theme-icon-sun');
        const moon = document.getElementById('theme-icon-moon');
        if (sun) sun.classList.remove('hidden');
        if (moon) moon.classList.add('hidden');
    }
}

function toggleTheme() {
    const isDark = document.body.classList.contains('dark-mode');
    const sun = document.getElementById('theme-icon-sun');
    const moon = document.getElementById('theme-icon-moon');
    if (isDark) {
        document.body.classList.remove('dark-mode');
        document.body.classList.add('light-mode');
        if (sun) sun.classList.remove('hidden');
        if (moon) moon.classList.add('hidden');
        localStorage.setItem('quantlgb_theme', 'light');
    } else {
        document.body.classList.remove('light-mode');
        document.body.classList.add('dark-mode');
        if (sun) sun.classList.add('hidden');
        if (moon) moon.classList.remove('hidden');
        localStorage.setItem('quantlgb_theme', 'dark');
    }

    // Re-render chart if currently on dashboard or proprietary to update colors
    if (currentTab === 'dashboard') {
        renderEquityCurveChart();
    }
    if (currentTab === 'proprietary') {
        renderProEquityCurveChart();
    }
    if (currentTab === 'simulator' && typeof updateSimulatorTheme === 'function') {
        updateSimulatorTheme();
    }
}

// ======== 2. TAB NAVIGATION ========
function switchTab(tabId) {
    currentTab = tabId;
    try {
        window.location.hash = tabId;
    } catch (e) {}

    // 1. Hide all views with full redundancy (class + inline style)
    document.querySelectorAll('.tab-view').forEach(view => {
        view.classList.remove('active-tab', 'block');
        view.classList.add('hidden');
        view.style.setProperty('display', 'none', 'important');
    });

    // 2. Show target view with full redundancy (class + inline style)
    let target = document.getElementById(`view-${tabId}`);
    if (!target) {
        console.warn(`Target view-${tabId} tidak ditemukan, fallback ke view-dashboard`);
        target = document.getElementById('view-dashboard');
        currentTab = 'dashboard';
    }
    if (target) {
        target.classList.remove('hidden');
        target.classList.add('active-tab', 'block');
        target.style.setProperty('display', 'block', 'important');
    }

    // 3. Update active nav-link-item in sidebar
    document.querySelectorAll('.nav-link-item').forEach(link => {
        if (link.getAttribute('data-tab') === tabId) {
            link.classList.add('active');
        } else {
            link.classList.remove('active');
        }
    });

    // 4. Close mobile drawer on navigation
    closeMobileSidebar();

    // 5. Scroll main viewport to top
    const scrollArea = document.getElementById('main-scroll-area');
    if (scrollArea) scrollArea.scrollTop = 0;

    // 6. Tab-specific data fetches safely isolated in try/catch
    try {
        if (tabId === 'dashboard') {
            setTimeout(renderEquityCurveChart, 50);
        } else if (tabId === 'rekap') {
            fetchRecapTrades();
        } else if (tabId === 'proprietary') {
            fetchProPortfolioJourney();
            setTimeout(renderProEquityCurveChart, 100);
            if (typeof fetchProTradesHistory === 'function') fetchProTradesHistory();
            if (typeof fetchProDiagnosticsData === 'function') fetchProDiagnosticsData();
        } else if (tabId === 'eval') {
            fetchDiagnosticsData();
        } else if (tabId === 'models') {
            fetchModelRegistryData();
        } else if (tabId === 'simulator') {
            if (typeof initIntegratedSimulator === 'function') {
                setTimeout(initIntegratedSimulator, 50);
            }
        }
    } catch (tabErr) {
        console.error(`[switchTab Error for tab "${tabId}"]:`, tabErr);
    }
}

// ======== 3. DROPDOWN UTILITIES & CURVE FILTERS ========
function toggleDropdown(id) {
    const target = document.getElementById(id);
    if (!target) return;
    const isShown = target.classList.contains('show');
    closeAllDropdowns();
    if (!isShown) {
        target.classList.add('show');
    }
}

function closeAllDropdowns() {
    document.querySelectorAll('.dropdown-menu-floating').forEach(d => {
        d.classList.remove('show');
    });
}

function applyDateFilter(label) {
    currentCurveDateFilter = label;
    const el = document.getElementById('label-date-filter');
    if (el) el.innerText = label;
    closeAllDropdowns();
    renderEquityCurveChart();
    showNotification(`Filter Tanggal Portofolio: ${label}`, 'info');
}

function applyIntervalFilter(label) {
    currentCurveIntervalFilter = label;
    const el = document.getElementById('label-interval-filter');
    if (el) el.innerText = label;
    closeAllDropdowns();
    renderEquityCurveChart();
    showNotification(`Granularitas Interval: ${label}`, 'info');
}

let isBackendConnected = true;
let consecutiveConnectionFailures = 0;
const CONNECTION_FAILURE_THRESHOLD = 3;

function setBackendConnected(connected) {
    if (connected) {
        consecutiveConnectionFailures = 0;
        isBackendConnected = true;
        const banner = document.getElementById('backend-offline-banner');
        if (banner) banner.style.display = 'none';
        return;
    }

    consecutiveConnectionFailures++;
    // Toleransi jeda sementara (hanya tampilkan jika gagal berturut-turut >= 3x)
    if (consecutiveConnectionFailures < CONNECTION_FAILURE_THRESHOLD) {
        return;
    }

    isBackendConnected = false;
    let banner = document.getElementById('backend-offline-banner');
    if (!banner) {
        banner = document.createElement('div');
        banner.id = 'backend-offline-banner';
        banner.className = 'fixed top-0 left-0 right-0 z-[9999] bg-red-600/95 text-white text-center py-2 px-4 text-xs font-bold shadow-lg flex items-center justify-center gap-2 backdrop-blur-sm transition-all';
        banner.innerHTML = `
            <span class="inline-block w-2.5 h-2.5 rounded-full bg-white animate-ping"></span>
            <span>⚠️ KONEKSI TERPUTUS: Server Web / Bot Sedang Offline. Memeriksa ulang...</span>
            <button onclick="fetchLiveData()" class="ml-3 px-2 py-0.5 bg-white text-red-700 rounded text-[11px] font-bold hover:bg-red-50 cursor-pointer">Hubungkan Ulang</button>
        `;
        document.body.prepend(banner);
    }
    banner.style.display = 'flex';

    const m15PodStatus = document.getElementById('dash-m15-pod-status');
    if (m15PodStatus) {
        m15PodStatus.innerText = 'OFFLINE';
        m15PodStatus.className = 'text-[11px] font-semibold text-red-500';
    }
    const m15HeroDot = document.getElementById('m15-hero-dot');
    if (m15HeroDot) m15HeroDot.className = 'pulse-dot pulse-dot-red';
    const m15HeroSub = document.getElementById('m15-hero-status-sub');
    if (m15HeroSub) m15HeroSub.innerText = '(Server Offline)';
}

// ======== 4. LIVE TELEMETRY & STATUS POLLING ========
let _isFetchingLiveData = false;
async function fetchLiveData() {
    if (_isFetchingLiveData) return;
    _isFetchingLiveData = true;
    try {
        const sumPromise = fetch('/api/summary').then(async r => {
            if (r.ok) {
                const summary = await r.json();
                summaryDataCache = summary;
                updateDashboardMetrics(summary);
                updateBotTelemetry('m15', summary.telemetry_m15);
                updateBotTelemetry('pro', summary.telemetry_m15_pro);
                updateBotTelemetry('m5', summary.telemetry_m5);

                const elMacro = document.getElementById('m15-macro-text');
                if (elMacro && summary.macro_conclusion) {
                    elMacro.innerText = summary.macro_conclusion;
                }
                setBackendConnected(true);
            }
        }).catch(e => console.warn('[Summary Error]:', e));

        const stPromise = fetch('/api/status').then(async r => {
            if (r.ok) {
                const status = await r.json();
                updateBotStatusUI(status);
                fetchNotifications();
            }
        }).catch(e => console.warn('[Status Error]:', e));

        await Promise.allSettled([sumPromise, stPromise]);
    } catch (err) {
        setBackendConnected(false);
        console.warn('[QuantLGB Sync]:', err);
    } finally {
        _isFetchingLiveData = false;
    }
}

function updateDashboardMetrics(s) {
    if (!s) return;

    // 1. Balance & Growth
    const elBal = document.getElementById('dash-balance');
    const elGrowth = document.getElementById('dash-growth');
    const curBal = s.current_balance !== undefined ? s.current_balance : 500.00;
    const initialBal = s.starting_balance || 500.00;
    const growthPct = ((curBal - initialBal) / initialBal) * 100.0;

    if (elBal) elBal.innerText = `$${curBal.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
    if (elGrowth) {
        elGrowth.innerText = `${growthPct >= 0 ? '▲' : '▼'} ${Math.abs(growthPct).toFixed(1)}%`;
        elGrowth.className = `badge-pill ${growthPct >= 0 ? 'bg-white/25 text-white' : 'bg-red-900/60 text-white'} text-xs font-bold`;
    }

    // 2. Progress Trade
    const elProgText = document.getElementById('dash-progress-text');
    const elProgBar = document.getElementById('dash-progress-bar');
    const trades = s.total_trades || (s.skripsi_trades || 0);
    if (elProgText) elProgText.innerText = `${trades} of 100`;
    if (elProgBar) elProgBar.style.width = `${Math.min(100, trades)}%`;

    // 3. Total PnL & Profit Factor
    const elPnl = document.getElementById('dash-total-pnl');
    const pnl = s.net_profit !== undefined ? s.net_profit : (curBal - initialBal);
    if (elPnl) {
        elPnl.innerText = `${pnl >= 0 ? '+$' : '-$'}${Math.abs(pnl).toFixed(2)}`;
        elPnl.className = `text-4xl md:text-5xl font-bold tracking-tight ${pnl >= 0 ? 'text-[#007a4d]' : 'text-[#b91c1c]'}`;
    }

    // 4. Win Rate & Trades Count (BEP dihitung Netral)
    const elWr = document.getElementById('dash-win-rate');
    const elWinCount = document.getElementById('dash-win-count');
    const elBepCount = document.getElementById('dash-bep-count');
    const elLossCount = document.getElementById('dash-loss-count');
    const elTotalTrades = document.getElementById('dash-total-trades');
    const elPhaseLabel = document.getElementById('dash-phase-label');
    const wr = s.win_rate !== undefined ? s.win_rate : 50.0;
    const wins = s.win_trades !== undefined ? s.win_trades : 12;
    const beps = s.bep_trades !== undefined ? s.bep_trades : 21;
    const losses = s.loss_trades !== undefined ? s.loss_trades : 12;

    if (elWr) elWr.innerText = `${Math.round(wr)}%`;
    if (elWinCount) elWinCount.innerText = `${wins}W`;
    if (elBepCount) elBepCount.innerText = `${beps} BEP`;
    if (elLossCount) elLossCount.innerText = `${losses}L`;
    if (elTotalTrades) elTotalTrades.innerText = `${trades} Trades`;
    if (elPhaseLabel && s.current_phase) elPhaseLabel.innerText = s.current_phase;

    // 5. XAUUSD Live Ticker
    const elBid = document.getElementById('dash-bid');
    const elAsk = document.getElementById('dash-ask');
    const elSpread = document.getElementById('dash-spread');
    if (elBid && s.bid) elBid.innerText = `$${s.bid.toFixed(2)}`;
    if (elAsk && s.ask) elAsk.innerText = `$${s.ask.toFixed(2)}`;
    if (elSpread && s.spread !== undefined) elSpread.innerText = `${s.spread} pips`;

    // 6. MT5 Status Indicator in Sidebar & Header
    const mt5Ind = document.getElementById('mt5-status-indicator');
    const mt5Txt = document.getElementById('mt5-status-text');
    const isConnected = s.mt5_connected || (s.current_balance > 0) || (s.bid > 0);
    if (mt5Ind) {
        mt5Ind.className = `pulse-dot ${isConnected ? 'pulse-dot-green' : 'pulse-dot-red'}`;
    }
    if (mt5Txt) {
        mt5Txt.innerText = isConnected ? 'MT5 LIVE' : 'MT5 OFFLINE';
    }

    // 7. Proprietary PRO Metrics (Alokasi Terpisah $500.00 Mandiri)
    updateProDashboardCards(s);
}

function updateProDashboardCards(sum) {
    if (!sum) return;
    const elProBal = document.getElementById('pro-dash-balance');
    const elProGrowth = document.getElementById('pro-dash-growth');
    const elProPnl = document.getElementById('pro-dash-pnl');
    const elProWr = document.getElementById('pro-dash-win-rate');
    const elProWinCount = document.getElementById('pro-dash-win-count');
    const elProBepCount = document.getElementById('pro-dash-bep-count');
    const elProLossCount = document.getElementById('pro-dash-loss-count');
    const elProTrades = document.getElementById('pro-dash-trades');
    const elProPf = document.getElementById('pro-dash-pf');
    const elProMaxDd = document.getElementById('pro-dash-max-dd');
    const elProMaxDdPct = document.getElementById('pro-dash-max-dd-pct');
    const elProHeaderBadge = document.getElementById('pro-header-badge');

    const bal = sum.pro_current_balance !== undefined ? sum.pro_current_balance : (sum.balance !== undefined ? sum.balance : 500.00);
    const pnl = sum.pro_net_profit !== undefined ? sum.pro_net_profit : (sum.total_pnl !== undefined ? sum.total_pnl : 0.0);
    const growth = sum.growth_pct !== undefined ? sum.growth_pct : (((bal - 500.00) / 500.00) * 100.0);
    const trades = sum.pro_trades !== undefined ? sum.pro_trades : (sum.total_trades || 0);
    const wr = sum.pro_win_rate !== undefined ? sum.pro_win_rate : (sum.win_rate || 0.0);
    const wins = sum.pro_wins !== undefined ? sum.pro_wins : (sum.win_trades || 0);
    const beps = sum.pro_beps !== undefined ? sum.pro_beps : (sum.bep_trades || 0);
    const losses = sum.pro_losses !== undefined ? sum.pro_losses : (sum.loss_trades || 0);
    const pf = sum.pro_profit_factor !== undefined ? sum.pro_profit_factor : (sum.profit_factor || 0.0);
    const maxDd = sum.pro_max_dd !== undefined ? sum.pro_max_dd : (sum.max_drawdown_usd !== undefined ? sum.max_drawdown_usd : 0.0);
    const maxDdPct = sum.max_drawdown_pct !== undefined ? sum.max_drawdown_pct : (trades > 0 ? ((maxDd / 500.0) * 100.0) : 0.0);

    if (elProBal) elProBal.innerText = `$${bal.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
    if (elProGrowth) {
        elProGrowth.innerText = `${growth >= 0 ? '▲' : '▼'} ${Math.abs(growth).toFixed(1)}%`;
        elProGrowth.className = `badge-pill ${growth >= 0 ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30' : 'bg-red-900/60 text-white'} text-xs font-bold`;
    }
    if (elProPnl) {
        elProPnl.innerText = `${pnl >= 0 ? '+$' : '-$'}${Math.abs(pnl).toFixed(2)}`;
        elProPnl.className = `text-3xl md:text-4xl font-black tracking-tight ${pnl >= 0 ? 'text-[#007a4d]' : 'text-[#b91c1c]'}`;
    }
    if (elProWr) elProWr.innerText = `${Math.round(wr)}%`;
    if (elProWinCount) elProWinCount.innerText = `${wins}W`;
    if (elProBepCount) elProBepCount.innerText = `${beps} BEP`;
    if (elProLossCount) elProLossCount.innerText = `${losses}L`;
    if (elProTrades) elProTrades.innerText = `${trades} Trades`;
    if (elProPf) elProPf.innerText = trades > 0 ? `PF ${Number(pf).toFixed(2)}` : 'PF 0.00';
    if (elProMaxDd) elProMaxDd.innerText = trades > 0 ? `$${Number(maxDd).toFixed(2)}` : '$0.00';
    if (elProMaxDdPct) elProMaxDdPct.innerText = `(${Number(maxDdPct).toFixed(1)}%)`;

    const proId = sum.active_pro_model_id || (window._modelRegistryData ? window._modelRegistryData.active_pro_model_id : null) || _activeProModelId || 'PRO-V28';
    const proName = sum.active_pro_model_name || '';

    if (elProHeaderBadge) {
        if (proId.includes('V31') || proId.includes('REF-31')) {
            elProHeaderBadge.innerText = '🏆 PRO V31 67F (REF 31)';
            elProHeaderBadge.className = 'badge-pill bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 text-xs font-black';
        } else if (proId.includes('V30') || proId.includes('REF-30')) {
            elProHeaderBadge.innerText = '🏆 PRO V30 117F (REF 30)';
            elProHeaderBadge.className = 'badge-pill bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 text-xs font-black';
        } else if (proId.includes('V29') || proId.includes('REF-29')) {
            elProHeaderBadge.innerText = '🏆 PRO V29 LABA 113F (REF 29)';
            elProHeaderBadge.className = 'badge-pill bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 text-xs font-black';
        } else if (proId.includes('V28') || proId.includes('REF-28')) {
            elProHeaderBadge.innerText = '🏆 PRO V28 LGBM+XGB (REF 28)';
            elProHeaderBadge.className = 'badge-pill bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 text-xs font-black';
        } else if (proId.includes('V23') || proId.includes('REF-23')) {
            elProHeaderBadge.innerText = '🏆 PRO 79F QUANT-TRADER (REF 23)';
            elProHeaderBadge.className = 'badge-pill bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 text-xs font-black';
        } else if (proId.includes('V21') || proId.includes('REF-21')) {
            elProHeaderBadge.innerText = '🏆 PRO 79F INSTITUTIONAL (REF 21)';
            elProHeaderBadge.className = 'badge-pill bg-blue-500/20 text-blue-400 border border-blue-500/30 text-xs font-black';
        } else if (proId.includes('V20') || proId.includes('73F')) {
            elProHeaderBadge.innerText = '🏆 PRO 73F INSTITUTIONAL (REF 20)';
            elProHeaderBadge.className = 'badge-pill bg-amber-500/20 text-amber-400 border border-amber-500/30 text-xs font-black';
        } else if (proName) {
            elProHeaderBadge.innerText = `🏆 ${proName.toUpperCase()}`;
        }
    }

    const elProHeaderSub = document.getElementById('pro-header-sub');
    if (elProHeaderSub) {
        if (proId.includes('V31') || proId.includes('REF-31')) {
            elProHeaderSub.innerText = 'Pure LightGBM Dual Binary 67F (Core-67F) • B1 Zone-SL R:R 1:1.50 + DynRR + CD6 + H48 • Akun Exness #463897979 • Magic: 155731 (Isolated)';
        } else if (proId.includes('V30') || proId.includes('REF-30')) {
            elProHeaderSub.innerText = 'Pure LightGBM Binary 117F + LDN/NY Open Range • B1 Zone-SL R:R 1:1.50 + DynRR + CD6 + H48 • Akun Exness #463897979 • Magic: 155730 (Isolated)';
        } else if (proId.includes('V29') || proId.includes('REF-29')) {
            elProHeaderSub.innerText = 'Pure LightGBM Binary 113F • B1 Zone-SL R:R 1:1.50 + DynRR + CD6 + H48 • Akun Exness #463897979 • Magic: 155729 (Isolated)';
        } else if (proId.includes('V28') || proId.includes('REF-28')) {
            elProHeaderSub.innerText = 'NewDXY-97F Pure Causal • Scale-Invariant Zone-SL R:R 1:2.0 • Zero Outer Heuristics • Akun Exness #463897979 • Magic: 155701';
        } else if (proId.includes('V23') || proId.includes('REF-23')) {
            elProHeaderSub.innerText = 'Spatial Trader Awareness • PD Array Valuation • 79 Fitur Quant-Trader • Akun Exness #463897979 • Magic: 155701';
        } else if (proId.includes('V20') || proId.includes('73F')) {
            elProHeaderSub.innerText = 'Boundary-Aware Multi-Zone Precision • 73 Fitur Institusional • Zero Outer Heuristics • Akun Exness #463897979 • Magic: 155701';
        } else if (proId.includes('V21') || proId.includes('79F')) {
            elProHeaderSub.innerText = 'In-Model Slanted Ray Channels & Breaker Retest • 79 Fitur Institusional • Zero Outer Heuristics • Akun Exness #463897979 • Magic: 155701';
        }
    }
}

function updateBotStatusUI(st) {
    if (!st) return;

    const now = Date.now();

    // M15 Bot Status
    let m15Running = Boolean((st.m15 && st.m15.running) || (st.bots && st.bots.m15_running));

    // Proteksi status saat transisi start/stop agar UI tidak bouncing
    const m15Grace = botTransitionGraceUntil['m15'] || 0;
    if (m15Grace > 0) {
        if (now < m15Grace) {
            if (m15Running) {
                botTransitionGraceUntil['m15'] = 0;
            } else {
                m15Running = true;
            }
        } else {
            botTransitionGraceUntil['m15'] = 0;
        }
    } else if (m15Grace < 0) {
        if (now < -m15Grace) {
            if (!m15Running) {
                botTransitionGraceUntil['m15'] = 0;
            } else {
                m15Running = false;
            }
        } else {
            botTransitionGraceUntil['m15'] = 0;
        }
    }

    isM15Active = m15Running;
    const m15Toggle = document.getElementById('m15-bot-toggle');
    const m15PodStatus = document.getElementById('dash-m15-pod-status');
    const m15HeroDot = document.getElementById('m15-hero-dot');
    const m15HeroSub = document.getElementById('m15-hero-status-sub');

    if (m15Toggle) {
        if (m15Running) {
            m15Toggle.className = 'bot-toggle-wrapper on';
            m15Toggle.innerHTML = '<div class="toggle-knob">ON</div><span class="toggle-label-text toggle-label-off">Off</span>';
        } else {
            m15Toggle.className = 'bot-toggle-wrapper off';
            m15Toggle.innerHTML = '<div class="toggle-knob">Off</div><span class="toggle-label-text toggle-label-on">ON</span>';
        }
    }
    if (m15PodStatus) {
        m15PodStatus.innerText = m15Running ? 'ACTIVE' : 'NON - ACTIVE';
        m15PodStatus.className = `text-[11px] font-semibold ${m15Running ? 'text-[var(--accent-green)]' : 'text-[var(--text-muted)]'}`;
    }
    if (m15HeroDot) m15HeroDot.className = `pulse-dot ${m15Running ? 'pulse-dot-green' : 'pulse-dot-red'}`;
    if (m15HeroSub) m15HeroSub.innerText = m15Running ? '(Actived)' : '(Non-Actived)';

    // M5 Bot Status
    const m5Running = (st.m5 && st.m5.running) || (st.bots && st.bots.m5_running);
    isM5Active = !!m5Running;
    const m5Toggle = document.getElementById('m5-bot-toggle');
    const m5PodStatus = document.getElementById('dash-m5-pod-status');
    const m5PodCircle = document.getElementById('dash-m5-pod-circle');
    const m5HeroDot = document.getElementById('m5-hero-dot');
    const m5HeroSub = document.getElementById('m5-hero-status-sub');

    if (m5Toggle) {
        if (m5Running) {
            m5Toggle.className = 'bot-toggle-wrapper on';
            m5Toggle.innerHTML = '<div class="toggle-knob">ON</div><span class="toggle-label-text toggle-label-off">Off</span>';
        } else {
            m5Toggle.className = 'bot-toggle-wrapper off';
            m5Toggle.innerHTML = '<div class="toggle-knob">Off</div><span class="toggle-label-text toggle-label-on">ON</span>';
        }
    }
    if (m5PodStatus) {
        m5PodStatus.innerText = m5Running ? 'ACTIVE' : 'NON - ACTIVE';
        m5PodStatus.className = `text-[11px] font-semibold ${m5Running ? 'text-[var(--accent-green)]' : 'text-[var(--text-muted)]'}`;
    }
    if (m5PodCircle) {
        m5PodCircle.className = `w-10 h-10 rounded-full ${m5Running ? 'bg-[var(--accent-green)]' : 'bg-gray-400'} text-white flex items-center justify-center font-bold text-sm`;
    }
    if (m5HeroDot) m5HeroDot.className = `pulse-dot ${m5Running ? 'pulse-dot-green' : 'pulse-dot-red'}`;
    if (m5HeroSub) m5HeroSub.innerText = m5Running ? '(Actived)' : '(Non-Actived)';

    // PRO Bot Status
    const proRunning = Boolean((st.pro && st.pro.running) || (st.bots && st.bots.pro_running));
    isProActive = proRunning;
    const proToggle = document.getElementById('pro-bot-toggle');
    const proHeroSub = document.getElementById('pro-hero-status-sub');
    const proHeroDot = document.getElementById('pro-hero-dot');
    if (proToggle) {
        if (proRunning) {
            proToggle.className = 'bot-toggle-wrapper on cursor-pointer';
            proToggle.innerHTML = '<div class="toggle-knob">ON</div><span class="toggle-label-text toggle-label-off">Off</span>';
        } else {
            proToggle.className = 'bot-toggle-wrapper off cursor-pointer';
            proToggle.innerHTML = '<div class="toggle-knob">Off</div><span class="toggle-label-text toggle-label-on">ON</span>';
        }
    }
    if (proHeroSub) proHeroSub.innerText = proRunning ? '(Actived)' : '(Non-Actived)';
    if (proHeroDot) proHeroDot.className = `pulse-dot ${proRunning ? 'pulse-dot-green' : 'pulse-dot-red'}`;

    // Render Bot Decision History Tables
    if (st.m15 && st.m15.decision_history) {
        m15DecisionLogs = st.m15.decision_history;
        renderDecisionTable('m15', m15DecisionLogs);
    }
    if (st.m5 && st.m5.decision_history) {
        m5DecisionLogs = st.m5.decision_history;
        renderDecisionTable('m5', m5DecisionLogs);
    }
    if (st.pro && st.pro.decision_history) {
        proDecisionLogs = st.pro.decision_history;
        renderDecisionTable('pro', proDecisionLogs);
        renderDecisionTable('m15pro', proDecisionLogs);
    }
}

function updateBotTelemetry(botKey, t) {
    if (!t) return;
    // Gunakan nullish check agar angka 0.0% tidak salah terkonversi menjadi 50.0% oleh falsy logic (||)
    const pb = (t.prob_buy !== undefined && t.prob_buy !== null) ? Number(t.prob_buy) : 50.0;
    const ps = (t.prob_sell !== undefined && t.prob_sell !== null) ? Number(t.prob_sell) : 50.0;
    const pn = (t.prob_noise !== undefined && t.prob_noise !== null) ? Number(t.prob_noise) : Math.max(0, 100 - (pb + ps));

    let biasLabel = "STANDBY";
    let dominantPct = pn;
    let biasColorClass = "text-amber-400";

    if (pb >= 70.0) {
        biasLabel = "Sniper Buy";
        dominantPct = pb;
        biasColorClass = "text-[#007a4d]";
    } else if (ps >= 70.0) {
        biasLabel = "Sniper Sell";
        dominantPct = ps;
        biasColorClass = "text-[#b91c1c]";
    } else if (pb >= 50.0 && pb > ps) {
        biasLabel = "Buy Bias";
        dominantPct = pb;
        biasColorClass = "text-[#007a4d]";
    } else if (ps >= 50.0 && ps > pb) {
        biasLabel = "Sell Bias";
        dominantPct = ps;
        biasColorClass = "text-[#b91c1c]";
    } else {
        // Jika probabilitas Buy dan Sell di bawah 50%, kondisi model murni STANDBY (Noise Dominan)
        biasLabel = "STANDBY";
        dominantPct = pn >= 50.0 ? pn : Math.max(pb, ps);
        biasColorClass = "text-amber-400";
    }

    const targetKeys = [botKey];
    if (botKey === 'pro') targetKeys.push('m15pro');

    targetKeys.forEach(k => {
        // Update Percentage & Bias Labels
        const elGaugePct = document.getElementById(`${k}-gauge-pct`);
        const elGaugeBias = document.getElementById(`${k}-gauge-bias`);
        const elBuyPct = document.getElementById(`${k}-buy-pct`);
        const elSellPct = document.getElementById(`${k}-sell-pct`);
        const elBuyBar = document.getElementById(`${k}-buy-bar`);
        const elSellBar = document.getElementById(`${k}-sell-bar`);
        const elNoisePct = document.getElementById(`${k}-noise-pct`);
        const elNoiseBar = document.getElementById(`${k}-noise-bar`);

        if (elGaugePct) elGaugePct.innerText = `${dominantPct.toFixed(0)}%`;
        if (elGaugeBias) {
            elGaugeBias.innerText = biasLabel;
            elGaugeBias.className = `text-sm font-semibold ${biasColorClass}`;
        }

        if (elBuyPct) elBuyPct.innerText = `${pb.toFixed(0)}%`;
        if (elSellPct) elSellPct.innerText = `${ps.toFixed(0)}%`;
        if (elBuyBar) elBuyBar.style.width = `${Math.min(100, Math.max(0, pb))}%`;
        if (elSellBar) elSellBar.style.width = `${Math.min(100, Math.max(0, ps))}%`;

        if (elNoisePct) elNoisePct.innerText = `${pn.toFixed(0)}%`;
        if (elNoiseBar) elNoiseBar.style.width = `${Math.min(100, Math.max(0, pn))}%`;

        // SVG Donut Circle Slide Animation (Circumference = 301.59)
        const elDonutBuy = document.getElementById(`${k}-donut-buy`);
        if (elDonutBuy) {
            const circumference = 301.59;
            let ringPct = dominantPct;
            if (biasLabel.includes("Sell")) {
                elDonutBuy.classList.remove('donut-circle-buy');
                elDonutBuy.classList.add('donut-circle-sell');
                elDonutBuy.style.stroke = 'var(--accent-red)';
                ringPct = ps;
            } else if (biasLabel.includes("Buy")) {
                elDonutBuy.classList.remove('donut-circle-sell');
                elDonutBuy.classList.add('donut-circle-buy');
                elDonutBuy.style.stroke = 'var(--accent-green)';
                ringPct = pb;
            } else {
                elDonutBuy.classList.remove('donut-circle-buy', 'donut-circle-sell');
                elDonutBuy.style.stroke = '#f59e0b';
                ringPct = pn >= 50.0 ? pn : dominantPct;
            }
            const offset = circumference - (circumference * (Math.min(100, Math.max(0, ringPct)) / 100.0));
            elDonutBuy.style.strokeDashoffset = offset;
        }

        // Candle countdown if provided
        if (t.mins_left !== undefined && t.secs_left !== undefined) {
            const cd = `${String(t.mins_left).padStart(2, '0')}m ${String(t.secs_left).padStart(2, '0')}s`;
            const elCd = document.getElementById(`${k}-candle-countdown`);
            if (elCd) elCd.innerText = cd;
        }

        const elLastDec = document.getElementById(`${k}-last-decision-text`);
        if (elLastDec && t.status_str) {
            elLastDec.innerText = t.status_str;
        }
    });

    // Khusus PRO: Update Single Master AI Directional Bias & Dynamic Config
    if (botKey === 'pro') {
        const elRegime = document.getElementById('pro-active-regime-text');
        if (elRegime && t.regime_name) elRegime.innerText = t.regime_name;

        const elHead = document.getElementById('pro-active-head-badge');
        if (elHead && t.active_head) {
            elHead.innerText = t.active_head;
            elHead.className = 'badge-pill bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 text-xs font-bold';
        }

        const elAdx = document.getElementById('pro-adx-val');
        if (elAdx && t.adx !== undefined) elAdx.innerText = Number(t.adx).toFixed(1);

        const elStoch = document.getElementById('pro-stoch-val');
        if (elStoch && t.stoch_k !== undefined) elStoch.innerText = Number(t.stoch_k).toFixed(1);

        const elH1 = document.getElementById('pro-h1-trend-val');
        if (elH1 && t.h1_trend) {
            elH1.innerText = t.h1_trend;
            elH1.className = `text-xs font-bold ${t.h1_trend === 'BULLISH' ? 'text-emerald-400' : 'text-rose-400'}`;
        }

        // Telemetry Config Card & Dynamic Active Model Badge
        const elModelBadge = document.getElementById('pro-active-model-badge');
        const mId = t.active_model_id || _activeProModelId || 'PRO-V28';
        if (elModelBadge) {
            if (mId.includes('V28') || mId.includes('REF-28')) {
                elModelBadge.innerText = 'REF 28 (97F LGBM+XGB)';
                elModelBadge.className = 'badge-pill bg-emerald-500/20 text-emerald-400 border border-emerald-500/40 text-[10px] font-bold';
            } else if (mId.includes('V23') || mId.includes('REF-23')) {
                elModelBadge.innerText = 'REF 23 (79F QUANT-TRADER)';
                elModelBadge.className = 'badge-pill bg-emerald-500/20 text-emerald-400 border border-emerald-500/40 text-[10px] font-bold';
            } else if (mId.includes('V21') || mId.includes('REF-21')) {
                elModelBadge.innerText = 'REF 21 (79F SLANTED RAY)';
                elModelBadge.className = 'badge-pill bg-blue-500/20 text-blue-400 border border-blue-500/40 text-[10px] font-bold';
            } else if (mId.includes('V20') || mId.includes('REF-20')) {
                elModelBadge.innerText = 'REF 20 (73F INSTITUTIONAL)';
                elModelBadge.className = 'badge-pill bg-amber-500/20 text-amber-400 border border-amber-500/40 text-[10px] font-bold';
            } else {
                elModelBadge.innerText = mId;
            }
        }

        const elCfgModel = document.getElementById('pro-cfg-model-name');
        const elCfgFeat = document.getElementById('pro-cfg-features');
        const elCfgTpSl = document.getElementById('pro-cfg-tpsl');
        const elCfgThresh = document.getElementById('pro-cfg-thresh');
        const elCfgExcel = document.getElementById('pro-cfg-excel');
        const elRiskArchSub = document.getElementById('pro-risk-arch-sub');
        if (elCfgModel) elCfgModel.innerText = t.engine_version || t.model_name || "Model PRO";
        if (elCfgFeat) elCfgFeat.innerText = `${t.features_count || 97} Fitur (Kausal M15/H1/H4/DXY/Institusional)`;
        if (mId.includes('V28') || mId.includes('V26')) {
            if (elCfgTpSl) elCfgTpSl.innerText = 'Scale-Inv R:R 1:2.0 (Zone-SL Opsi 1)';
            if (elCfgThresh) elCfgThresh.innerText = 'Margin |Buy-Sell| >= 8% | GK >= 0.85';
            if (elRiskArchSub) elRiskArchSub.innerText = 'Scale-Inv Zone-SL (Opsi 1) • R:R 1:2.0 • Gate Keeper >= 0.85';
        }
        if (elCfgExcel && t.excel_target) elCfgExcel.innerText = t.excel_target;

        // Compatibility fallback for hidden elements
        const h1b = pb;
        const h1s = ps;
        const elH1bPct = document.getElementById('pro-head1-buy-pct');
        const elH1sPct = document.getElementById('pro-head1-sell-pct');
        const elH1bBar = document.getElementById('pro-head1-buy-bar');
        const elH1sBar = document.getElementById('pro-head1-sell-bar');
        if (elH1bPct) elH1bPct.innerText = `${h1b.toFixed(0)}%`;
        if (elH1sPct) elH1sPct.innerText = `${h1s.toFixed(0)}%`;
        if (elH1bBar) elH1bBar.style.width = `${h1b}%`;
        if (elH1sBar) elH1sBar.style.width = `${h1s}%`;

        const elH2bPct = document.getElementById('pro-head2-buy-pct');
        const elH2sPct = document.getElementById('pro-head2-sell-pct');
        const elH2bBar = document.getElementById('pro-head2-buy-bar');
        const elH2sBar = document.getElementById('pro-head2-sell-bar');
        if (elH2bPct) elH2bPct.innerText = `${h1b.toFixed(0)}%`;
        if (elH2sPct) elH2sPct.innerText = `${h1s.toFixed(0)}%`;
        if (elH2bBar) elH2bBar.style.width = `${h1b}%`;
        if (elH2sBar) elH2sBar.style.width = `${h1s}%`;
    }

    // Candle countdown if provided
    if (t.mins_left !== undefined && t.secs_left !== undefined) {
        const cd = `${String(t.mins_left).padStart(2, '0')}m ${String(t.secs_left).padStart(2, '0')}s`;
        const elCd = document.getElementById(`${botKey}-candle-countdown`);
        if (elCd) elCd.innerText = cd;
    }

    const elLastDec = document.getElementById(`${botKey}-last-decision-text`);
    if (elLastDec && t.status_str) {
        elLastDec.innerText = t.status_str;
    }
}

// ======== 5. DECISION LOGS TABLE RENDERING ========
function renderDecisionTable(botKey, logs) {
    const tbody = document.getElementById(`${botKey}-decision-log-tbody`);
    if (!tbody || !logs) return;

    let filtered = logs;
    if (botKey === 'm15' && m15FilterAction !== 'ALL') {
        filtered = logs.filter(l => (l.action || '').toUpperCase() === m15FilterAction);
    }

    if (filtered.length === 0) {
        tbody.innerHTML = `<tr><td colspan="5" class="text-center py-4 text-[var(--text-muted)]">Tidak ada log keputusan yang cocok.</td></tr>`;
        return;
    }

    let html = '';
    filtered.slice(0, 15).forEach(l => {
        const act = (l.action || 'STANDBY').toUpperCase();
        let badgeClass = 'badge-standby';
        if (act === 'BUY') badgeClass = 'badge-win';
        else if (act === 'SELL') badgeClass = 'badge-loss';

        let buyText = l.buy_pct !== undefined ? l.buy_pct.toFixed(0) + '%' : '50%';
        let sellText = l.sell_pct !== undefined ? l.sell_pct.toFixed(0) + '%' : '50%';
        if (act === 'STANDBY' && (l.buy_pct === 0 && l.sell_pct === 0)) {
            buyText = '<span class="text-xs text-[var(--text-muted)] font-normal">0% (Noise)</span>';
            sellText = '<span class="text-xs text-[var(--text-muted)] font-normal">0% (Noise)</span>';
        }

        html += `
            <tr>
                <td class="font-medium">${l.time || '—'}</td>
                <td><span class="badge-pill ${badgeClass}">${act}</span></td>
                <td class="font-semibold text-[#007a4d]">${buyText}</td>
                <td class="font-semibold text-[#b91c1c]">${sellText}</td>
                <td class="text-xs text-[var(--text-secondary)] truncate max-w-xs">${l.detail || 'Evaluasi regular candle'}</td>
            </tr>
        `;
    });
    tbody.innerHTML = html;

    // Update Last Decision Text
    if (filtered.length > 0) {
        const last = filtered[0];
        const lastDecEl = document.getElementById(`${botKey}-last-decision-text`);
        if (lastDecEl && last.action) lastDecEl.innerText = last.action;
    }
}

function filterBotDecisionLogs(botKey, action) {
    if (botKey === 'm15') {
        m15FilterAction = action;
        const btnLabel = document.getElementById('m15-filter-btn-label');
        if (btnLabel) {
            btnLabel.innerText = action === 'ALL' ? 'Semua Aksi' : `${action} Saja`;
        }
        renderDecisionTable('m15', m15DecisionLogs);
    }
    closeAllDropdowns();
}

async function clearDecisionLogsUI(botKey) {
    if (botKey === 'm15') m15DecisionLogs = [];
    if (botKey === 'pro') proDecisionLogs = [];
    if (botKey === 'm5') m5DecisionLogs = [];
    const tbody = document.getElementById(`${botKey}-decision-log-tbody`);
    if (tbody) {
        tbody.innerHTML = `<tr><td colspan="5" class="text-center py-4 text-[var(--text-muted)]">Belum ada riwayat keputusan.</td></tr>`;
    }
    try {
        await fetch(`/api/control/${botKey}/clean_logs`, { method: 'POST' });
    } catch(e) {}
    showNotification(`Log keputusan ${botKey.toUpperCase()} berhasil dibersihkan`, 'info');
}

// ======== 6. BOT EXECUTION CONTROLS (ON / OFF SLIDE) ========
async function toggleBotExecution(botKey) {
    let isRunning = false;
    if (botKey === 'm15') isRunning = isM15Active;
    else if (botKey === 'pro') isRunning = isProActive;
    else isRunning = isM5Active;

    const targetAction = isRunning ? 'stop' : 'start';
    const actionLabel = targetAction === 'start' ? 'menyalakan' : 'mematikan';

    showNotification(`Sedang ${actionLabel} Bot ${botKey.toUpperCase()}...`, 'info');

    // Kunci transisi agar UI tidak memantul ke status lama selama inisialisasi
    if (targetAction === 'start') {
        botTransitionGraceUntil[botKey] = Date.now() + 6000;
        if (botKey === 'm15') isM15Active = true;
        else if (botKey === 'pro') isProActive = true;
        else isM5Active = true;
    } else {
        botTransitionGraceUntil[botKey] = -(Date.now() + 4000);
        if (botKey === 'm15') isM15Active = false;
        else if (botKey === 'pro') isProActive = false;
        else isM5Active = false;
    }

    // Optimistic UI update
    const toggleEl = document.getElementById(`${botKey}-bot-toggle`);
    if (toggleEl) {
        if (targetAction === 'start') {
            toggleEl.className = 'bot-toggle-wrapper on cursor-pointer';
            toggleEl.innerHTML = '<div class="toggle-knob">ON</div><span class="toggle-label-text toggle-label-off">Off</span>';
        } else {
            toggleEl.className = 'bot-toggle-wrapper off cursor-pointer';
            toggleEl.innerHTML = '<div class="toggle-knob">Off</div><span class="toggle-label-text toggle-label-on">ON</span>';
        }
    }

    try {
        const res = await fetch(`/api/control/${botKey}/${targetAction}`, { method: 'POST' });
        const data = await res.json();
        if (res.ok && data.status === 'ok') {
            showNotification(`Bot ${botKey.toUpperCase()} berhasil di-${targetAction}!`, 'success');
            setTimeout(fetchLiveData, 1500);
        } else {
            botTransitionGraceUntil[botKey] = 0;
            showNotification(`Gagal: ${data.error || 'Aksi ditolak'}`, 'error');
            setTimeout(fetchLiveData, 500);
        }
    } catch (err) {
        botTransitionGraceUntil[botKey] = 0;
        showNotification(`Koneksi server gagal: ${err.message}`, 'error');
    }
}

// ======== 7. STEPPED AREA EQUITY CURVE (CHART.JS) ========
function fetchTradesHistory() {
    return fetchPortfolioJourney();
}

async function fetchPortfolioJourney() {
    try {
        const res = await fetch('/api/portfolio/journey?_t=' + Date.now());
        if (!res.ok) return;
        const data = await res.json();
        portfolioDataCache = data;

        // Populate Journal for Recap Table
        if (data.journal && Array.isArray(data.journal)) {
            allTradesJournal = data.journal;
            filteredJournal = [...allTradesJournal];
            renderRecapTable();
        }

        // Render Periods Performance Table in Dashboard
        if (data.periods) {
            updatePeriodsTable(data.periods);
        }

        // Update Profit Factor Badge in Dashboard
        if (data.summary && data.summary.profit_factor !== undefined) {
            const elPf = document.getElementById('dash-profit-factor');
            if (elPf) elPf.innerText = data.summary.profit_factor.toFixed(1);
        }

        // Render Stepped Area Chart
        renderEquityCurveChart();
    } catch (err) {
        console.error('[Portfolio Journey Error]:', err);
    }
}

function updatePeriodsTable(p) {
    if (!p) return;
    const setRow = (period, prefix) => {
        const d = p[period] || {};
        const elGain = document.getElementById(`perf-${prefix}-gain`);
        const elTrade = document.getElementById(`perf-${prefix}-trade`);
        if (elGain) {
            const gain = d.gain || '+0.00%';
            elGain.innerText = gain;
            elGain.className = `py-1.5 text-center font-bold ${gain.startsWith('-') ? 'text-red-500' : 'text-[#007a4d]'}`;
        }
        if (elTrade) {
            elTrade.innerText = `${d.trades || 0} Trade`;
        }
    };
    setRow('today', 'day');
    setRow('this_week', 'week');
    setRow('this_month', 'month');
    setRow('all_time', 'all');
}

function toggleChartSeries(series) {
    if (chartActiveSeries === series) {
        chartActiveSeries = 'all';
    } else {
        chartActiveSeries = series;
    }

    const btnGain = document.getElementById('btn-toggle-gain');
    const btnDd = document.getElementById('btn-toggle-dd');

    if (btnGain) {
        btnGain.className = `badge-pill ${chartActiveSeries === 'gain' ? 'bg-[#005a38] ring-2 ring-white/50' : 'bg-[#007a4d]'} text-white px-3 py-1.5 cursor-pointer shadow-sm`;
    }
    if (btnDd) {
        btnDd.className = `badge-pill ${chartActiveSeries === 'drawdown' ? 'bg-[#5c1313] ring-2 ring-white/50' : 'bg-[#7f1d1d]'} text-white px-3 py-1.5 cursor-pointer shadow-sm`;
    }

    renderEquityCurveChart();
}

function filterCurveData(rawCurve) {
    if (!rawCurve || rawCurve.length === 0) return [];
    let filtered = [...rawCurve];

    if (currentCurveDateFilter === 'Hari Ini') {
        filtered = filtered.slice(-3);
    } else if (currentCurveDateFilter === 'Minggu Ini') {
        filtered = filtered.slice(-8);
    } else {
        filtered = [...rawCurve];
    }

    if (currentCurveIntervalFilter === 'Per Jam') {
        filtered = filtered.map((c, i) => ({
            ...c,
            displayLabel: i === 0 ? '08:00' : `${String(9 + (i % 12)).padStart(2, '0')}:00`
        }));
    } else if (currentCurveIntervalFilter === 'Mingguan') {
        const step = Math.max(1, Math.floor(filtered.length / 4));
        filtered = filtered.filter((_, i) => i === 0 || i % step === 0 || i === filtered.length - 1);
        filtered = filtered.map((c, i) => ({
            ...c,
            displayLabel: `Minggu ${i + 1}`
        }));
    } else if (currentCurveIntervalFilter === 'Bulanan') {
        filtered = [
            filtered[0],
            filtered[Math.floor(filtered.length / 2)],
            filtered[filtered.length - 1]
        ].filter(Boolean);
        filtered = filtered.map((c, i) => ({
            ...c,
            displayLabel: i === 0 ? 'Awal Sept' : (i === 1 ? 'Mid Sept' : 'Akhir Sept')
        }));
    } else {
        // Daily
        filtered = filtered.map(c => ({
            ...c,
            displayLabel: c.label || (c.index === 0 ? 'Mulai' : `T#${c.index}`)
        }));
    }

    return filtered;
}

function renderEquityCurveChart() {
    if (!portfolioDataCache) return;
    const canvas = document.getElementById('equityChartCanvas');
    if (!canvas) return;

    const rawCurve = portfolioDataCache.curve || [];
    if (rawCurve.length === 0) return;

    // Terapkan filter tanggal dan interval aktif
    let curve = filterCurveData(rawCurve);
    if (curve.length === 0) return;

    // Jika hanya 1 titik (awal deposit $500), buat 2 titik baseline agar garis horizontal terlukis sempurna
    if (curve.length === 1) {
        curve = [
            curve[0],
            { ...curve[0], label: 'Saat Ini', displayLabel: 'Saat Ini' }
        ];
    }

    const isDark = document.body.classList.contains('dark-mode');

    // Labels & Datasets
    const labels = curve.map(c => c.displayLabel || (c.index === 0 ? 'Mulai' : `T#${c.index}`));
    const balanceData = curve.map(c => c.balance);
    const gainData = curve.map(c => c.growth_pct);
    const ddData = curve.map(c => -Math.abs(c.drawdown_pct));

    let activeData = balanceData;
    let borderColor = isDark ? '#10b981' : '#007a4d';
    let gradientStart = isDark ? 'rgba(16, 185, 129, 0.25)' : 'rgba(0, 122, 77, 0.18)';
    let gradientEnd = isDark ? 'rgba(16, 185, 129, 0.0)' : 'rgba(0, 122, 77, 0.0)';

    if (chartActiveSeries === 'gain') {
        activeData = gainData;
        borderColor = '#007a4d';
        gradientStart = 'rgba(0, 122, 77, 0.25)';
    } else if (chartActiveSeries === 'drawdown') {
        activeData = ddData;
        borderColor = '#dc2626';
        gradientStart = 'rgba(220, 38, 38, 0.25)';
        gradientEnd = 'rgba(220, 38, 38, 0.0)';
    }

    if (chartInstance) {
        chartInstance.destroy();
    }

    const ctx = canvas.getContext('2d');
    const gradient = ctx.createLinearGradient(0, 0, 0, 280);
    gradient.addColorStop(0, gradientStart);
    gradient.addColorStop(1, gradientEnd);

    chartInstance = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: 'Equity Curve',
                data: activeData,
                stepped: true, // FIGMA SPEC: STEPPED AREA CURVE
                borderColor: borderColor,
                borderWidth: 2.5,
                fill: true,
                backgroundColor: gradient,
                pointBackgroundColor: curve.map((c, idx) => {
                    if (idx === 0) return '#3b82f6';
                    return c.pnl >= 0 ? '#007a4d' : '#dc2626';
                }),
                pointBorderColor: isDark ? '#1f2937' : '#ffffff',
                pointBorderWidth: 2,
                pointRadius: 0, // FIGMA SPEC: Clean grid tanpa titik bulat berantakan
                pointHoverRadius: 6, // Munculkan titik saat kursor dihover
                pointHoverBackgroundColor: borderColor,
                pointHoverBorderColor: '#ffffff',
                pointHoverBorderWidth: 2
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: {
                mode: 'index',
                intersect: false
            },
            plugins: {
                legend: { display: false },
                tooltip: {
                    enabled: false, // Gunakan Custom Frosted Glass Tooltip
                    external: (context) => customGlassTooltipHandler(context, curve)
                }
            },
            scales: {
                x: {
                    grid: {
                        color: isDark ? 'rgba(255, 255, 255, 0.07)' : 'rgba(0, 0, 0, 0.06)',
                        borderDash: [4, 4]
                    },
                    ticks: {
                        color: isDark ? '#9ca3af' : '#6b7280',
                        font: { family: 'Poppins', size: 10 }
                    }
                },
                y: {
                    grid: {
                        color: isDark ? 'rgba(255, 255, 255, 0.07)' : 'rgba(0, 0, 0, 0.06)',
                        borderDash: [4, 4]
                    },
                    ticks: {
                        color: isDark ? '#9ca3af' : '#6b7280',
                        font: { family: 'Poppins', size: 11 },
                        callback: function(val) {
                            if (chartActiveSeries === 'gain' || chartActiveSeries === 'drawdown') {
                                return val + '%';
                            }
                            return '$' + Number(val).toFixed(0);
                        }
                    }
                }
            }
        }
    });
}

function customGlassTooltipHandler(context, curveData) {
    const tooltipEl = document.getElementById('custom-glass-tooltip');
    if (!tooltipEl) return;

    const { chart, tooltip } = context;
    if (tooltip.opacity === 0) {
        tooltipEl.style.opacity = '0';
        tooltipEl.style.pointerEvents = 'none';
        return;
    }

    if (tooltip.body) {
        const idx = tooltip.dataPoints[0].dataIndex;
        const pt = curveData[idx];
        if (!pt) return;

        const tradeEl = document.getElementById('tooltip-trade');
        const balEl = document.getElementById('tooltip-balance');
        const pnlEl = document.getElementById('tooltip-pnl');
        const pctEl = document.getElementById('tooltip-pct');

        if (tradeEl) tradeEl.innerText = pt.index === 0 ? 'Start Deposit' : `Trade #${pt.index}`;
        if (balEl) balEl.innerText = `Balance: $${pt.balance.toFixed(2)}`;
        if (pnlEl) {
            const isPos = pt.pnl >= 0;
            pnlEl.innerText = `PnL: ${isPos ? '+' : ''}$${pt.pnl.toFixed(2)}`;
            pnlEl.className = `font-semibold ${isPos ? 'text-[#007a4d]' : 'text-red-500'}`;
        }
        if (pctEl) {
            const growth = pt.growth_pct;
            const isUp = growth >= 0;
            pctEl.innerText = `${isUp ? '▲' : '▼'} ${Math.abs(growth).toFixed(1)}%`;
            pctEl.className = `badge-pill ${isUp ? 'badge-win' : 'badge-loss'} text-[11px]`;
        }
    }

    const { offsetLeft: positionX, offsetTop: positionY } = chart.canvas;
    tooltipEl.style.opacity = '1';
    tooltipEl.style.left = (positionX + tooltip.caretX) + 'px';
    tooltipEl.style.top = (positionY + tooltip.caretY - 55) + 'px';
    tooltipEl.style.transform = 'translate(-50%, 0)';
}

// ======== 8. 16-COLUMN RECAP TRANSAKSI TABLE ========
async function fetchRecapTrades() {
    try {
        const res = await fetch(`/api/trades?bot_filter=all_unified&_t=${Date.now()}`);
        if (!res.ok) return;
        const trades = await res.json();
        if (!Array.isArray(trades)) return;

        // Urutkan kronologis ascending untuk kalkulasi nomor urut & saldo
        const sorted = [...trades].sort((a, b) => {
            const ta = a.time_open || a.time_in || '';
            const tb = b.time_open || b.time_in || '';
            return ta.localeCompare(tb);
        });

        // Hitung nomor urut dan saldo terisolasi per model (Skripsi & PRO)
        const modelCounts = { 'M15': 0, 'PRO': 0 };
        const modelBalances = { 'M15': 500.0, 'PRO': 500.0 };
        let globalBal = 500.0;

        const enriched = sorted.map((t, idx) => {
            const isPro = (t.model || '').toUpperCase().includes('PRO') || (t.model || '').toUpperCase().includes('73F') || (t.model || '').toUpperCase().includes('77F') || (t.model || '').toUpperCase().includes('79F');
            const mKey = isPro ? 'PRO' : 'M15';
            modelCounts[mKey] += 1;

            const profit = Number(t.profit !== undefined ? t.profit : (t.pnl || 0.0));
            globalBal += profit;
            modelBalances[mKey] += profit;

            const bal = t.balance !== undefined ? Number(t.balance) : modelBalances[mKey];

            const rawRes = (t.result || t.status || '').toUpperCase();
            let finalRes = rawRes;
            if (!finalRes || finalRes === 'UNDEFINED') {
                if (profit > 0.25) finalRes = 'WIN';
                else if (profit >= 0.0) finalRes = 'BEP';
                else finalRes = 'LOSS';
            }

            return {
                index: idx + 1,
                model_trade_no: modelCounts[mKey],
                model_key: mKey,
                ticket: t.ticket || '—',
                time_open: t.time_open || t.time_in || '—',
                time_close: t.time_close || t.time_out || '—',
                duration: t.duration || '—',
                type: (t.type || 'BUY').toUpperCase(),
                lot: Number(t.lot || 0.01),
                open_price: Number(t.open_price || t.entry || 0.0),
                close_price: Number(t.close_price || t.exit_price || 0.0),
                sl: Number(t.sl || t.stop_loss || 0.0),
                tp: Number(t.tp || t.take_profit || 0.0),
                pips: Number(t.pips || 0.0),
                profit: profit,
                balance: bal,
                result: finalRes,
                model: t.model || (isPro ? 'PRO 73F Geometric Master' : 'M15 Skripsi (65F Balanced)'),
                alasan: t.alasan || t.reason || t.scenario || '—',
                scenario: t.scenario || t.alasan || '—',
                validasi_75m: t.validasi_75m || t.validation_75m || 'MENUNGGU',
                close_75m: t.close_75m || null
            };
        });

        // Tampilkan urutan terbaru di paling atas tabel
        allTradesJournal = enriched.reverse();
        filterRecapTable();
    } catch (err) {
        console.error('[fetchRecapTrades Error]:', err);
    }
}

function renderRecapTable() {
    const tbody = document.getElementById('rekap-trades-tbody');
    if (!tbody) return;

    if (!filteredJournal || filteredJournal.length === 0) {
        tbody.innerHTML = `<tr><td colspan="16" class="text-center py-6 text-[var(--text-muted)] font-medium">Tidak ada transaksi yang cocok dengan kriteria pencarian / filter.</td></tr>`;
        return;
    }

    let html = '';
    filteredJournal.forEach(j => {
        const isWin = j.result === 'WIN';
        const isLoss = j.result === 'LOSS';
        const isBepRebound = j.result === 'BEP_REBOUND';
        const isBepNetral = j.result === 'BEP_NETRAL';
        const isBep = j.result === 'BEP';
        const pnl = j.profit || 0.0;
        let pnlClass = 'text-[var(--text-secondary)] font-bold';
        if (isWin) pnlClass = 'text-[#007a4d] font-bold';
        else if (isLoss) pnlClass = 'text-[#b91c1c] font-bold';
        else if (isBepRebound) pnlClass = 'text-amber-600 font-bold';

        let resultBadge = 'badge-standby';
        let badgeText = j.result;
        if (isWin) { resultBadge = 'badge-win'; badgeText = 'WIN'; }
        else if (isLoss) { resultBadge = 'badge-loss'; badgeText = 'LOSS'; }
        else if (isBepRebound) { resultBadge = 'badge-bep-rebound'; badgeText = '🔄 REBOUND'; }
        else if (isBepNetral) { resultBadge = 'badge-bep-netral'; badgeText = '🛡️ BEP'; }
        else if (isBep) { resultBadge = 'badge-bep'; badgeText = '⚪ BEP'; }

        const typeBadge = j.type === 'BUY' ? 'badge-win' : 'badge-loss';

        const v75 = (j.validasi_75m || '').toUpperCase();
        let badge75m = 'badge-standby';
        let text75m = j.validasi_75m || 'MENUNGGU';
        const isGagal75 = v75.includes('GAGAL') || v75.includes('TIDAK');
        const isSelaras75 = !isGagal75 && (v75.includes('SELARAS') || v75.includes('BERHASIL'));
        if (isSelaras75) {
            badge75m = 'bg-emerald-100 text-emerald-800 border border-emerald-300 font-bold';
            text75m = `🎯 SELARAS (${j.close_75m ? '$' + Number(j.close_75m).toFixed(2) : 'Akurat'})`;
        } else if (isGagal75) {
            badge75m = 'bg-red-100 text-red-800 border border-red-300 font-bold';
            text75m = `❌ TIDAK SELARAS (${j.close_75m ? '$' + Number(j.close_75m).toFixed(2) : 'Reversal'})`;
        } else {
            badge75m = 'badge-standby';
            text75m = '⏳ MENUNGGU 75M';
        }

        const displayNo = (recapFilters.model === 'M15' || recapFilters.model === 'PRO') ? j.model_trade_no : j.index;

        html += `
            <tr class="trade-log-row hover:bg-[var(--table-row-hover)] transition-colors" data-model="${j.model || ''}">
                <td class="font-semibold text-center">#${displayNo}</td>
                <td class="font-medium text-[var(--text-primary)]">#${j.ticket}</td>
                <td class="whitespace-nowrap text-[var(--text-secondary)]">${j.time_open || '—'}</td>
                <td class="whitespace-nowrap text-[var(--text-secondary)]">${j.time_close || '—'}</td>
                <td class="text-[var(--text-secondary)]">${j.duration || '—'}</td>
                <td><span class="badge-pill ${typeBadge}">${j.type}</span></td>
                <td class="text-center font-medium">${Number(j.lot || 0.01).toFixed(2)}</td>
                <td class="text-[var(--text-primary)] font-medium">$${Number(j.open_price || 0).toFixed(2)}</td>
                <td class="text-[var(--text-secondary)]">$${Number(j.sl || 0).toFixed(2)}</td>
                <td class="text-[var(--text-secondary)]">$${Number(j.tp || 0).toFixed(2)}</td>
                <td class="text-[var(--text-primary)] font-medium">$${Number(j.close_price || 0).toFixed(2)}</td>
                <td class="font-semibold ${j.pips >= 0 ? 'text-[#007a4d]' : 'text-[#b91c1c]'}">${j.pips >= 0 ? '+' : ''}${Number(j.pips || 0).toFixed(1)}</td>
                <td class="${pnlClass}">${pnl >= 0 ? '+' : ''}$${pnl.toFixed(2)}</td>
                <td class="font-bold text-[var(--text-primary)]">$${Number(j.balance || 500).toFixed(2)}</td>
                <td><span class="badge-pill ${resultBadge}">${badgeText}</span></td>
                <td class="text-xs text-[var(--text-secondary)] truncate max-w-xs" title="${j.alasan || j.scenario || '—'}">${j.alasan || j.scenario || '—'}</td>
            </tr>
        `;
    });
    tbody.innerHTML = html;
}

function filterRecapTable() {
    const input = document.getElementById('rekap-search-input');
    recapFilters.search = input ? input.value.trim().toLowerCase() : '';
    const isPresMode = localStorage.getItem('presentationMode') === 'true';

    filteredJournal = allTradesJournal.filter(j => {
        const m = (j.model || '').toUpperCase();

        // Presentation mode: hide M5 bot and PRO trades
        if (isPresMode && (m.includes('M5') || m.includes('PRO') || m.includes('PROPRIETARY'))) {
            return false;
        }

        // Status filter
        if (recapFilters.status !== 'ALL') {
            if (recapFilters.status === 'BEP' && (j.result === 'BEP' || j.result === 'BEP_REBOUND' || j.result === 'BEP_NETRAL')) {
                // match all BEPs
            } else if (j.result !== recapFilters.status) {
                return false;
            }
        }

        // Model filter
        if (recapFilters.model === 'M15') {
            if (m.includes('PRO') || m.includes('PROPRIETARY') || m.includes('73F') || m.includes('77F') || m.includes('79F')) return false;
            if (!m.includes('M15') && !m.includes('SKRIPSI') && !m.includes('KANONIKAL') && !m.includes('65F')) return false;
        } else if (recapFilters.model === 'PRO') {
            if (!m.includes('PRO') && !m.includes('PROPRIETARY') && !m.includes('73F') && !m.includes('77F') && !m.includes('79F')) return false;
        } else if (recapFilters.model === 'M5' && !m.includes('M5')) {
            return false;
        }

        // Type filter (BUY / SELL)
        if (recapFilters.type !== 'ALL' && j.type !== recapFilters.type) {
            return false;
        }

        // Search text filter
        if (recapFilters.search) {
            const query = recapFilters.search;
            const fullStr = `${j.index} ${j.ticket} ${j.type} ${j.result} ${j.time_open} ${j.time_close} ${j.scenario} ${j.alasan} ${j.model}`.toLowerCase();
            if (!fullStr.includes(query)) return false;
        }

        return true;
    });

    renderRecapTable();
}

function setRecapSegment(seg) {
    ['m15', 'pro', 'all'].forEach(k => {
        const btn = document.getElementById(`rekap-seg-${k}`);
        if (!btn) return;
        if (k === seg.toLowerCase()) {
            btn.className = 'px-4 py-1.5 rounded-xl text-xs font-bold transition-all bg-[var(--card-bg)] text-[var(--text-primary)] shadow-sm';
        } else {
            btn.className = 'px-4 py-1.5 rounded-xl text-xs font-bold transition-all text-[var(--text-muted)] hover:text-[var(--text-primary)]';
        }
    });
    applyRecapFilter('model', seg);
}

function applyRecapFilter(filterType, value) {
    if (filterType === 'status') {
        recapFilters.status = value;
        const el = document.getElementById('label-filter-status');
        if (el) el.innerText = value === 'ALL' ? 'Semua Status' : `${value} Saja`;
    } else if (filterType === 'model') {
        recapFilters.model = value;
        const el = document.getElementById('label-filter-model');
        let txt = 'Semua Bot';
        if (value === 'M15') txt = 'M15 Bot (Skripsi)';
        else if (value === 'PRO') txt = '⭐ M15 PRO';
        else if (value === 'M5') txt = 'M5 Bot (Scalper)';
        if (el) el.innerText = txt;

        // Sync segmented pill visual state
        ['m15', 'pro', 'all'].forEach(k => {
            const btn = document.getElementById(`rekap-seg-${k}`);
            if (!btn) return;
            if (k === value.toLowerCase()) {
                btn.className = 'px-4 py-1.5 rounded-xl text-xs font-bold transition-all bg-[var(--card-bg)] text-[var(--text-primary)] shadow-sm';
            } else {
                btn.className = 'px-4 py-1.5 rounded-xl text-xs font-bold transition-all text-[var(--text-muted)] hover:text-[var(--text-primary)]';
            }
        });
    } else if (filterType === 'type') {
        recapFilters.type = value;
        const el = document.getElementById('label-filter-type');
        if (el) el.innerText = value === 'ALL' ? 'Semua Arah' : `${value} Saja`;
    }

    closeAllDropdowns();
    filterRecapTable();
}

function exportData(format) {
    closeAllDropdowns();
    if (format === 'csv') {
        window.location.href = '/api/export/csv';
    }
}

// ======== 9. EVALUASI W/L & TRADE AUTOPSY & HEAD-TO-HEAD ========
let currentEvalSegment = 'm15';

async function toggleM15ProBot() {
    const action = isProActive ? 'stop' : 'start';
    const toggle = document.getElementById('m15pro-bot-toggle');
    const heroSub = document.getElementById('m15pro-hero-status-sub');
    
    // Optimistic UI update
    if (toggle) {
        if (action === 'start') {
            toggle.className = 'bot-toggle-wrapper on cursor-pointer';
            toggle.innerHTML = '<div class="toggle-knob">ON</div><span class="toggle-label-text toggle-label-off">Off</span>';
            if (heroSub) heroSub.innerText = 'Memulai engine M15 PRO...';
        } else {
            toggle.className = 'bot-toggle-wrapper off cursor-pointer';
            toggle.innerHTML = '<div class="toggle-knob">Off</div><span class="toggle-label-text toggle-label-on">ON</span>';
            if (heroSub) heroSub.innerText = 'Menghentikan engine M15 PRO...';
        }
    }

    try {
        const res = await fetch(`/api/control/pro/${action}`, { method: 'POST' });
        const json = await res.json();
        if (json.success || json.status === 'ok') {
            isProActive = (action === 'start');
            if (typeof showNotification === 'function') {
                showNotification(`Bot M15 PRO (57 Fitur) berhasil di-${action === 'start' ? 'aktifkan' : 'hentikan'}!`, 'success');
            }
        } else {
            if (typeof showNotification === 'function') {
                showNotification(`Gagal kontrol M15 PRO: ${json.error || 'Aksi ditolak'}`, 'error');
            }
        }
        setTimeout(fetchSystemStatus, 600);
    } catch (err) {
        console.error('[M15 PRO Toggle Error]:', err);
        if (typeof showNotification === 'function') {
            showNotification(`Koneksi server gagal: ${err.message}`, 'error');
        }
        setTimeout(fetchSystemStatus, 1000);
    }
}

function setEvalSegment(seg) {
    currentEvalSegment = seg;
    ['m15', 'pro', 'h2h'].forEach(k => {
        const btn = document.getElementById(`eval-seg-${k}`);
        if (!btn) return;
        if (k === seg) {
            btn.className = 'px-4 py-1.5 rounded-xl text-xs font-bold transition-all bg-[var(--card-bg)] text-[var(--text-primary)] shadow-sm';
        } else {
            btn.className = 'px-4 py-1.5 rounded-xl text-xs font-bold transition-all text-[var(--text-muted)] hover:text-[var(--text-primary)]';
        }
    });

    const autopsyCont = document.getElementById('eval-autopsy-container');
    const h2hCont = document.getElementById('eval-h2h-container');

    if (seg === 'h2h') {
        if (autopsyCont) autopsyCont.classList.add('hidden');
        if (h2hCont) h2hCont.classList.remove('hidden');
        fetchHeadToHeadData();
    } else {
        if (h2hCont) h2hCont.classList.add('hidden');
        if (autopsyCont) autopsyCont.classList.remove('hidden');
        fetchDiagnosticsData(seg);
    }
}

let h2hModelsListCache = null;

async function fetchHeadToHeadData() {
    try {
        const selLeft = document.getElementById('h2h-select-left');
        const selRight = document.getElementById('h2h-select-right');

        // Populate dropdowns if empty
        if ((!selLeft || selLeft.options.length === 0) || !h2hModelsListCache) {
            try {
                const regRes = await fetch('/api/models/registry');
                if (regRes.ok) {
                    const regData = await regRes.json();
                    h2hModelsListCache = regData.models || [];
                    const activeSkripsiId = regData.active_skripsi_model_id || 'SKRIPSI-V27';
                    const activeProId = regData.active_pro_model_id || 'PRO-V28';

                    if (selLeft && selLeft.options.length === 0) {
                        selLeft.innerHTML = '';
                        h2hModelsListCache.forEach(m => {
                            const opt = document.createElement('option');
                            opt.value = m.id;
                            opt.innerText = `${m.short_name || m.name} (${m.features_count || 65}F)`;
                            if (m.id === activeSkripsiId) opt.selected = true;
                            selLeft.appendChild(opt);
                        });
                    }
                    if (selRight && selRight.options.length === 0) {
                        selRight.innerHTML = '';
                        h2hModelsListCache.forEach(m => {
                            const opt = document.createElement('option');
                            opt.value = m.id;
                            opt.innerText = `${m.short_name || m.name} (${m.features_count || 65}F)`;
                            if (m.id === activeProId) opt.selected = true;
                            selRight.appendChild(opt);
                        });
                    }
                }
            } catch (e) {
                console.warn('[H2H Registry Load Error]:', e);
            }
        }

        const leftId = selLeft?.value || '';
        const rightId = selRight?.value || '';
        const query = (leftId && rightId) ? `?left=${encodeURIComponent(leftId)}&right=${encodeURIComponent(rightId)}` : '';

        const res = await fetch(`/api/head-to-head${query}`);
        if (!res.ok) return;
        const d = await res.json();

        // 1. Render Left Card
        const mLeft = d.left || {};
        const lTitle = document.getElementById('h2h-left-title');
        const lBadge = document.getElementById('h2h-left-badge');
        const lArch = document.getElementById('h2h-left-arch-badge');
        const lDesc = document.getElementById('h2h-left-desc');
        const lWr = document.getElementById('h2h-left-wr');
        const lTrades = document.getElementById('h2h-left-trades');
        const lPnl = document.getElementById('h2h-left-pnl');
        const lRr = document.getElementById('h2h-left-rr');
        const lStatus = document.getElementById('h2h-left-status');

        if (lTitle) lTitle.innerText = `${mLeft.short_name || mLeft.name} (${mLeft.features_count || 65} Fitur)`;
        if (lBadge) lBadge.innerText = mLeft.role || 'MODEL KIRI';
        if (lArch) lArch.innerText = `${mLeft.features_count || 65}F ${mLeft.generation || 'Pure AI'}`;
        if (lDesc) lDesc.innerText = `${mLeft.account || 'Akun Exness #463897979'} • 100% Causal Zero-Leakage`;
        if (lWr) lWr.innerText = `${(mLeft.win_rate || 0).toFixed(1)}%`;
        if (lTrades) lTrades.innerText = `${mLeft.total_trades || 0} Posisi`;
        if (lPnl) {
            const p = mLeft.net_profit || 0;
            lPnl.innerText = `${p >= 0 ? '+$' : '-$'}${Math.abs(p).toFixed(2)}`;
            lPnl.className = `text-xl font-black mt-1 ${p >= 0 ? 'text-[#007a4d]' : 'text-[#b91c1c]'}`;
        }
        if (lRr) lRr.innerText = `TP +$${(mLeft.tp_dollars || 8.5).toFixed(2)} / SL -$${(mLeft.sl_dollars || 6.5).toFixed(2)}`;
        if (lStatus) lStatus.innerText = mLeft.is_active ? 'Aktif Berjalan (Watchdog 24 Jam)' : 'Model Standby (Dapat Diaktifkan)';

        // 2. Render Right Card
        const mRight = d.right || {};
        const rTitle = document.getElementById('h2h-right-title');
        const rBadge = document.getElementById('h2h-right-badge');
        const rArch = document.getElementById('h2h-right-arch-badge');
        const rDesc = document.getElementById('h2h-right-desc');
        const rWr = document.getElementById('h2h-right-wr');
        const rTrades = document.getElementById('h2h-right-trades');
        const rPnl = document.getElementById('h2h-right-pnl');
        const rRr = document.getElementById('h2h-right-rr');
        const rStatus = document.getElementById('h2h-right-status');

        if (rTitle) rTitle.innerHTML = `<span>⭐ ${mRight.short_name || mRight.name} (${mRight.features_count || 65} Fitur)</span>`;
        if (rBadge) rBadge.innerText = mRight.role || 'MODEL KANAN';
        if (rArch) rArch.innerText = `${mRight.features_count || 65}F ${mRight.generation || 'Pure AI'}`;
        if (rDesc) rDesc.innerText = `${mRight.account || 'Akun Exness #463897979'} • Magic Separated`;
        if (rWr) rWr.innerText = `${(mRight.win_rate || 0).toFixed(1)}%`;
        if (rTrades) rTrades.innerText = `${mRight.total_trades || 0} Posisi`;
        if (rPnl) {
            const p = mRight.net_profit || 0;
            rPnl.innerText = `${p >= 0 ? '+$' : '-$'}${Math.abs(p).toFixed(2)}`;
            rPnl.className = `text-xl font-black mt-1 ${p >= 0 ? 'text-amber-400' : 'text-[#b91c1c]'}`;
        }
        if (rRr) rRr.innerText = `TP +$${(mRight.tp_dollars || 8.5).toFixed(2)} / SL -$${(mRight.sl_dollars || 6.5).toFixed(2)}`;
        if (rStatus) rStatus.innerText = mRight.is_active ? 'Aktif Berjalan (Watchdog 24 Jam)' : 'Model Standby (Dapat Diaktifkan)';

        // 3. Render Table Headers & Dynamic Matrix
        const thLeft = document.getElementById('h2h-th-left');
        const thRight = document.getElementById('h2h-th-right');
        if (thLeft) thLeft.innerText = mLeft.short_name || mLeft.name || 'Model Kiri';
        if (thRight) thRight.innerText = `⭐ ${mRight.short_name || mRight.name || 'Model Kanan'}`;

        const tbody = document.getElementById('h2h-matrix-tbody');
        if (tbody && Array.isArray(d.matrix)) {
            tbody.innerHTML = d.matrix.map(row => `
                <tr>
                    <td class="py-3 font-semibold text-[var(--text-primary)]">${row.dimension}</td>
                    <td class="font-mono text-[var(--text-secondary)]">${row.left}</td>
                    <td class="font-mono font-bold text-amber-400">${row.right}</td>
                    <td class="text-emerald-400">${row.significance}</td>
                </tr>
            `).join('');
        }
    } catch (err) {
        console.error('[H2H Error]:', err);
    }
}

function onH2HModelChange() {
    fetchHeadToHeadData();
}

// ======== CUSTOM TRADE LOGIC (AUTO VS MANUAL TARGET) ========
let customTradeConfigCache = null;

async function loadCustomTradeConfig() {
    try {
        const res = await fetch('/api/custom_trade');
        if (!res.ok) return;
        const cfg = await res.json();
        customTradeConfigCache = cfg;
        renderCustomTradeUI('m15', cfg.m15);
        renderCustomTradeUI('pro', cfg.pro);
    } catch (e) {
        console.warn('[Custom Trade Load Error]:', e);
    }
}

function renderCustomTradeUI(botKey, bCfg) {
    if (!bCfg) return;
    const toggle = document.getElementById(`${botKey}-custom-trade-toggle`);
    const inputsWrap = document.getElementById(`${botKey}-custom-trade-inputs`);
    const statusLabel = document.getElementById(`${botKey}-custom-status-label`);
    const btnAuto = document.getElementById(`${botKey}-mode-auto`);
    const btnCustom = document.getElementById(`${botKey}-mode-custom`);
    const inVol = document.getElementById(`${botKey}-input-volume`);
    const inTp = document.getElementById(`${botKey}-input-tp`);
    const inSl = document.getElementById(`${botKey}-input-sl`);

    const isEnabled = Boolean(bCfg.enabled);
    const mode = bCfg.mode || 'auto';

    if (toggle) {
        if (isEnabled) {
            toggle.classList.add('active');
        } else {
            toggle.classList.remove('active');
        }
    }

    if (statusLabel) {
        statusLabel.innerText = isEnabled
            ? `Custom Aktif: ${mode === 'auto' ? 'Auto ($8.50/$6.50)' : 'Manual Target'} (${bCfg.volume || 0.01} Lot)`
            : 'Standar Model AI (Default 0.01 Lot)';
        statusLabel.className = isEnabled ? 'text-[10px] text-amber-400 font-bold' : 'text-[10px] text-[var(--text-muted)]';
    }

    if (inVol) inVol.value = bCfg.volume || 0.01;
    if (inTp) inTp.value = (bCfg.tp_usd || 8.50).toFixed(2);
    if (inSl) inSl.value = (bCfg.sl_usd || 6.50).toFixed(2);

    if (btnAuto && btnCustom) {
        if (mode === 'auto') {
            btnAuto.className = 'flex-1 py-1 rounded-lg text-[11px] font-bold transition-all bg-[var(--card-bg)] text-[var(--text-primary)] shadow-sm';
            btnCustom.className = 'flex-1 py-1 rounded-lg text-[11px] font-bold transition-all text-[var(--text-muted)] hover:text-amber-400';
        } else {
            btnCustom.className = 'flex-1 py-1 rounded-lg text-[11px] font-bold transition-all bg-[var(--card-bg)] text-amber-400 shadow-sm';
            btnAuto.className = 'flex-1 py-1 rounded-lg text-[11px] font-bold transition-all text-[var(--text-muted)] hover:text-[var(--text-primary)]';
        }
    }

    if (inputsWrap) {
        if (isEnabled) {
            inputsWrap.classList.remove('disabled-inputs');
            if (inVol) inVol.disabled = false;
            if (mode === 'auto') {
                if (inTp) inTp.disabled = true;
                if (inSl) inSl.disabled = true;
            } else {
                if (inTp) inTp.disabled = false;
                if (inSl) inSl.disabled = false;
            }
        } else {
            inputsWrap.classList.add('disabled-inputs');
            if (inVol) inVol.disabled = true;
            if (inTp) inTp.disabled = true;
            if (inSl) inSl.disabled = true;
        }
    }
}

async function toggleCustomTrade(botKey) {
    if (!customTradeConfigCache || !customTradeConfigCache[botKey]) {
        await loadCustomTradeConfig();
    }
    const currentEnabled = customTradeConfigCache ? customTradeConfigCache[botKey]?.enabled : false;
    const newEnabled = !currentEnabled;

    try {
        const res = await fetch('/api/custom_trade', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                bot: botKey,
                enabled: newEnabled
            })
        });
        if (res.ok) {
            const data = await res.json();
            customTradeConfigCache = data.config;
            renderCustomTradeUI(botKey, data.config[botKey]);
            showNotification(`Custom Trade ${botKey.toUpperCase()}: ${newEnabled ? 'DIAKTIFKAN' : 'DINONAKTIFKAN (Standar)'}`, newEnabled ? 'success' : 'info');
        }
    } catch (e) {
        showNotification(`Gagal mengubah Custom Trade ${botKey}: ${e.message}`, 'error');
    }
}

async function setCustomTradeMode(botKey, mode) {
    try {
        const res = await fetch('/api/custom_trade', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                bot: botKey,
                mode: mode
            })
        });
        if (res.ok) {
            const data = await res.json();
            customTradeConfigCache = data.config;
            renderCustomTradeUI(botKey, data.config[botKey]);
            showNotification(`Mode Target ${botKey.toUpperCase()}: ${mode === 'auto' ? '⚡ Auto Standar ($8.50 TP / $6.50 SL)' : '⚙️ Manual Target'}`, 'info');
        }
    } catch (e) {
        showNotification(`Gagal mengatur mode: ${e.message}`, 'error');
    }
}

async function saveCustomTradeConfig(botKey) {
    const inVol = document.getElementById(`${botKey}-input-volume`);
    const inTp = document.getElementById(`${botKey}-input-tp`);
    const inSl = document.getElementById(`${botKey}-input-sl`);

    const vol = parseFloat(inVol?.value || '0.01');
    const tp = parseFloat(inTp?.value || '8.50');
    const sl = parseFloat(inSl?.value || '6.50');

    try {
        const res = await fetch('/api/custom_trade', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                bot: botKey,
                volume: vol,
                tp_usd: tp,
                sl_usd: sl
            })
        });
        if (res.ok) {
            const data = await res.json();
            customTradeConfigCache = data.config;
            renderCustomTradeUI(botKey, data.config[botKey]);
            showNotification(`Parameter Custom Trade ${botKey.toUpperCase()} disimpan: Lot ${vol}, TP $${tp}, SL $${sl}`, 'success');
        }
    } catch (e) {
        showNotification(`Gagal menyimpan parameter: ${e.message}`, 'error');
    }
}

async function fetchDiagnosticsData(botKey = 'm15') {
    try {
        const url = botKey === 'pro' ? '/api/diagnostics?bot_filter=pro_only' : '/api/diagnostics?bot_filter=m15_only';
        const res = await fetch(url);
        if (!res.ok) return;
        const data = await res.json();
        const trades = Array.isArray(data) ? data : (data.trades || []);
        diagnosticsDataCache = trades;
        renderDiagnosticsTable(trades);
        updateEvalSummaryCards(trades);
    } catch (err) {
        console.error('[Diagnostics Error]:', err);
    }
}

function renderDiagnosticsTable(trades) {
    const tbody = document.getElementById('eval-diagnostics-tbody');
    if (!tbody) return;

    if (!trades || trades.length === 0) {
        tbody.innerHTML = `<tr><td colspan="8" class="text-center py-4 text-[var(--text-muted)]">Belum ada data diagnosa transaksi.</td></tr>`;
        return;
    }

    let html = '';
    const isPresMode = localStorage.getItem('presentationMode') === 'true';

    trades.forEach(t => {
        // Presentation mode: hide M5 bot and PRO trades
        if (isPresMode && ((t.model || '').includes('M5') || (t.model || '').includes('PRO') || (t.model || '').includes('Proprietary'))) {
            return;
        }

        const isWin = t.result === 'WIN';
        const isLoss = t.result === 'LOSS';
        const isBepRebound = t.result === 'BEP_REBOUND';
        const isBepNetral = t.result === 'BEP_NETRAL';
        const isBep = t.result === 'BEP';
        const pnl = t.profit !== undefined ? t.profit : 0;
        let pnlClass = 'text-[var(--text-secondary)] font-bold';
        if (isWin) pnlClass = 'text-[#007a4d] font-bold';
        else if (isLoss) pnlClass = 'text-[#b91c1c] font-bold';
        else if (isBepRebound) pnlClass = 'text-amber-600 font-bold';

        let resBadge = 'badge-standby';
        let resText = t.result;
        if (isWin) { resBadge = 'badge-win'; resText = 'WIN'; }
        else if (isLoss) { resBadge = 'badge-loss'; resText = 'LOSS'; }
        else if (isBepRebound) { resBadge = 'badge-bep-rebound'; resText = '🔄 REBOUND'; }
        else if (isBepNetral) { resBadge = 'badge-bep-netral'; resText = '🛡️ BEP'; }
        else if (isBep) { resBadge = 'badge-bep'; resText = '⚪ BEP'; }

        const typeBadge = t.type === 'BUY' ? 'badge-win' : 'badge-loss';

        const v75 = (t.validasi_75m || '').toUpperCase();
        let badge75m = 'badge-standby';
        let text75m = t.validasi_75m || 'MENUNGGU';
        const isGagal75 = v75.includes('GAGAL') || v75.includes('TIDAK');
        const isSelaras75 = !isGagal75 && (v75.includes('SELARAS') || v75.includes('BERHASIL'));
        if (isSelaras75) {
            badge75m = 'bg-emerald-100 text-emerald-800 border border-emerald-300 font-bold';
            text75m = `🎯 SELARAS (${t.close_75m ? '$' + Number(t.close_75m).toFixed(2) : 'Akurat'})`;
        } else if (isGagal75) {
            badge75m = 'bg-red-100 text-red-800 border border-red-300 font-bold';
            text75m = `❌ TIDAK SELARAS (${t.close_75m ? '$' + Number(t.close_75m).toFixed(2) : 'Reversal'})`;
        } else {
            badge75m = 'badge-standby';
            text75m = '⏳ MENUNGGU 75M';
        }

        html += `
            <tr class="trade-log-row hover:bg-[var(--table-row-hover)] transition-colors" data-model="${t.model || ''}">
                <td class="font-medium text-[var(--text-primary)]">#${t.ticket}</td>
                <td class="whitespace-nowrap text-[var(--text-secondary)]">${t.time_close || t.time_open || '—'}</td>
                <td><span class="badge-pill ${typeBadge}">${t.type}</span></td>
                <td class="text-xs font-semibold text-[var(--text-primary)]">${t.scenario || 'General Setup'}</td>
                <td class="text-xs text-[var(--text-secondary)]">$${t.entry_price ? t.entry_price.toFixed(2) : '—'}</td>
                <td class="${pnlClass}">${pnl >= 0 ? '+' : ''}$${pnl.toFixed(2)}</td>
                <td><span class="badge-pill ${resBadge}">${resText}</span></td>
                <td><span class="badge-pill ${badge75m}" title="Harga candle ke-5 (75m): ${t.close_75m ? '$' + t.close_75m : '—'}">${text75m}</span></td>
                <td class="text-xs text-[var(--text-secondary)] max-w-sm leading-relaxed">${t.diagnostic_text || t.lesson_learned || 'Evaluasi regular model.'}</td>
            </tr>
        `;
    });
    tbody.innerHTML = html;
}

function updateEvalSummaryCards(trades) {
    if (!trades || !Array.isArray(trades)) return;

    const isPresMode = localStorage.getItem('presentationMode') === 'true';
    const list = trades.filter(t => !isPresMode || (!((t.model || '').includes('M5') || (t.model || '').includes('PRO') || (t.model || '').includes('Proprietary'))));
    const total = list.length;
    const winEl = document.getElementById('eval-win-total');
    const winDesc = document.getElementById('eval-win-desc');
    const lossEl = document.getElementById('eval-loss-total');
    const lossDesc = document.getElementById('eval-loss-desc');
    const bepEl = document.getElementById('eval-bep-total');
    const bepDesc = document.getElementById('eval-bep-desc');
    const el75m = document.getElementById('eval-75m-total');
    const desc75m = document.getElementById('eval-75m-desc');

    if (total === 0) {
        if (winEl) winEl.textContent = '0 Menang (0.0%)';
        if (lossEl) lossEl.textContent = '0 Kalah (0.0%)';
        if (bepEl) bepEl.textContent = '0 Auto BEP (0.0%)';
        if (el75m) el75m.textContent = '0.0% (0/0)';
        return;
    }

    const wins = list.filter(t => t.result === 'WIN' || (t.profit && t.profit > 0.50 && !String(t.result).includes('BEP')));
    const losses = list.filter(t => t.result === 'LOSS' || (t.profit && t.profit < -0.50));
    const bepRebounds = list.filter(t => t.result === 'BEP_REBOUND');
    const bepNetrals = list.filter(t => t.result === 'BEP_NETRAL' || t.result === 'BEP');
    const totalBeps = bepRebounds.length + bepNetrals.length;

    const winPct = ((wins.length / total) * 100).toFixed(1);
    const lossPct = ((losses.length / total) * 100).toFixed(1);
    const bepPct = ((totalBeps / total) * 100).toFixed(1);
    const dirAcc = (((wins.length + bepRebounds.length) / total) * 100).toFixed(1);

    if (winEl) winEl.textContent = `${wins.length} Menang (${winPct}%)`;
    if (winDesc) {
        winDesc.textContent = `Akurasi arah model ${dirAcc}% (${wins.length} TP murni + ${bepRebounds.length} BEP Rebound). Target TP penuh tercapai pada setup sniper saat tren terkonfirmasi.`;
    }

    if (lossEl) lossEl.textContent = `${losses.length} Kalah (${lossPct}%)`;
    if (lossDesc) {
        lossDesc.textContent = `Kerugian terbatasi secara disiplin oleh Dynamic Stop Loss ATR 14 tanpa slippage signifikan (${losses.length} posisi terpotong SL).`;
    }

    if (bepEl) bepEl.textContent = `${totalBeps} Auto BEP (${bepPct}%)`;
    if (bepDesc) {
        bepDesc.textContent = `Mekanisme auto BEP trailing +$0.20 mengamankan ${totalBeps} posisi (${bepRebounds.length} Rebound valid, ${bepNetrals.length} Netral) dari pembalikan arah pasar mendadak.`;
    }

    const selaras75m = list.filter(t => {
        const v = (t.validasi_75m || '').toUpperCase();
        return !v.includes('GAGAL') && !v.includes('TIDAK') && (v.includes('SELARAS') || v.includes('BERHASIL'));
    });
    const pct75m = total > 0 ? ((selaras75m.length / total) * 100).toFixed(1) : '0.0';

    if (el75m) el75m.textContent = `${pct75m}% (${selaras75m.length}/${total})`;
    if (desc75m) {
        desc75m.textContent = `Arah prediksi model pada candle ke-5 (75m horizon): ${selaras75m.length} dari ${total} transaksi terbukti selaras searah entry.`;
    }
}
window.updateEvalSummaryCards = updateEvalSummaryCards;

// ======== 10. CLOCKS & TIMERS (HERO BANNERS) ========
function updateClocksAndTimers() {
    const now = new Date();

    // 1. Digital Clock (HH:mm:ss)
    const hours = String(now.getHours()).padStart(2, '0');
    const mins = String(now.getMinutes()).padStart(2, '0');
    const secs = String(now.getSeconds()).padStart(2, '0');
    const timeStr = `${hours}:${mins}:${secs}`;

    const m15Clock = document.getElementById('m15-live-clock');
    const proClock = document.getElementById('pro-live-clock');
    const m5Clock = document.getElementById('m5-live-clock');
    if (m15Clock) m15Clock.innerText = timeStr;
    if (proClock) proClock.innerText = timeStr;
    if (m5Clock) m5Clock.innerText = timeStr;

    // 2. Candle Close Countdown
    // M15 Countdown
    const m15SecsPast = (now.getMinutes() % 15) * 60 + now.getSeconds();
    const m15SecsLeft = 900 - m15SecsPast;
    const m15RemMins = Math.floor(m15SecsLeft / 60);
    const m15RemSecs = m15SecsLeft % 60;
    const m15CdStr = `${String(m15RemMins).padStart(2, '0')}m ${String(m15RemSecs).padStart(2, '0')}s`;
    
    const m15CdEl = document.getElementById('m15-candle-countdown');
    if (m15CdEl) m15CdEl.innerText = m15CdStr;

    const proCdEl = document.getElementById('pro-candle-countdown');
    if (proCdEl) proCdEl.innerText = m15CdStr;

    // M5 Countdown
    const m5SecsPast = (now.getMinutes() % 5) * 60 + now.getSeconds();
    const m5SecsLeft = 300 - m5SecsPast;
    const m5RemMins = Math.floor(m5SecsLeft / 60);
    const m5RemSecs = m5SecsLeft % 60;
    const m5CdEl = document.getElementById('m5-candle-countdown');
    if (m5CdEl) {
        m5CdEl.innerText = `${String(m5RemMins).padStart(2, '0')}m ${String(m5RemSecs).padStart(2, '0')}s`;
    }

    // 3. Durasi Sesi Bot Stopwatch
    if (isM15Active && isBackendConnected) {
        const diff15 = Math.floor((Date.now() - m15SessionStartTime) / 1000);
        const h15 = String(Math.floor(diff15 / 3600)).padStart(2, '0');
        const m15 = String(Math.floor((diff15 % 3600) / 60)).padStart(2, '0');
        const s15 = String(diff15 % 60).padStart(2, '0');
        const dur15 = document.getElementById('m15-session-duration');
        if (dur15) dur15.innerText = `${h15}:${m15}:${s15}`;
    }

    if (isProActive && isBackendConnected) {
        const diffPro = Math.floor((Date.now() - proSessionStartTime) / 1000);
        const hPro = String(Math.floor(diffPro / 3600)).padStart(2, '0');
        const mPro = String(Math.floor((diffPro % 3600) / 60)).padStart(2, '0');
        const sPro = String(diffPro % 60).padStart(2, '0');
        const durPro = document.getElementById('pro-session-duration');
        if (durPro) durPro.innerText = `${hPro}:${mPro}:${sPro}`;
    }

    if (isM5Active && isBackendConnected) {
        const diff5 = Math.floor((Date.now() - m5SessionStartTime) / 1000);
        const h5 = String(Math.floor(diff5 / 3600)).padStart(2, '0');
        const m5 = String(Math.floor((diff5 % 3600) / 60)).padStart(2, '0');
        const s5 = String(diff5 % 60).padStart(2, '0');
        const dur5 = document.getElementById('m5-session-duration');
        if (dur5) dur5.innerText = `${h5}:${m5}:${s5}`;
    }
}

// ======== 11. TOAST NOTIFICATION ========
function showNotification(msg, type = 'info') {
    const existing = document.querySelectorAll('.quantlgb-toast');
    existing.forEach(t => t.remove());

    const toast = document.createElement('div');
    toast.className = 'quantlgb-toast';
    const borderColor = type === 'success' ? '#007a4d' : (type === 'error' ? '#b91c1c' : '#2563eb');
    toast.style.cssText = `
        position: fixed;
        bottom: 28px;
        right: 28px;
        background: var(--card-bg);
        color: var(--text-primary);
        border: 1px solid var(--card-border);
        border-left: 5px solid ${borderColor};
        padding: 12px 20px;
        border-radius: 12px;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.2);
        z-index: 9999;
        font-family: 'Poppins', sans-serif;
        font-size: 13px;
        font-weight: 500;
        display: flex;
        align-items: center;
        gap: 12px;
        animation: fadeIn 0.25s ease-out;
    `;
    toast.innerText = msg;
    document.body.appendChild(toast);

    setTimeout(() => {
        toast.style.transition = 'opacity 0.3s ease, transform 0.3s ease';
        toast.style.opacity = '0';
        toast.style.transform = 'translateY(10px)';
        setTimeout(() => toast.remove(), 300);
    }, 3200);
}

// ======== 12. WEB AUDIO API SYNTHESIZER (CERIA TP, SAD SL, RADAR OPEN) ========
function getAudioContext() {
    if (!audioCtx) {
        const AudioContextClass = window.AudioContext || window.webkitAudioContext;
        if (AudioContextClass) {
            audioCtx = new AudioContextClass();
        }
    }
    if (audioCtx && audioCtx.state === 'suspended') {
        audioCtx.resume();
    }
    return audioCtx;
}

// 1. CHEERFUL TP SOUND (Major Arpeggio Chime: C5 -> E5 -> G5 -> C6 -> E6 Shimmer)
function playCheerfulTpSound() {
    if (isAudioMuted) return;
    try {
        const ctx = getAudioContext();
        if (!ctx) return;
        const now = ctx.currentTime;
        
        // C5 (523.25), E5 (659.25), G5 (783.99), C6 (1046.50), E6 (1318.51)
        const notes = [523.25, 659.25, 783.99, 1046.50, 1318.51];
        notes.forEach((freq, idx) => {
            const osc = ctx.createOscillator();
            const gain = ctx.createGain();
            
            osc.type = idx === notes.length - 1 ? 'sine' : 'triangle';
            osc.frequency.setValueAtTime(freq, now + idx * 0.08);
            
            gain.gain.setValueAtTime(0.0001, now + idx * 0.08);
            gain.gain.linearRampToValueAtTime(0.25, now + idx * 0.08 + 0.02);
            gain.gain.exponentialRampToValueAtTime(0.0001, now + idx * 0.08 + 0.55);
            
            osc.connect(gain);
            gain.connect(ctx.destination);
            
            osc.start(now + idx * 0.08);
            osc.stop(now + idx * 0.08 + 0.6);
        });
    } catch (e) {
        console.warn('Audio play error:', e);
    }
}

// 2. SAD SL SOUND (Melancholy Descending Minor: F4 -> Eb4 -> Db4 -> C4)
function playSadSlSound() {
    if (isAudioMuted) return;
    try {
        const ctx = getAudioContext();
        if (!ctx) return;
        const now = ctx.currentTime;
        
        // F4 (349.23), Eb4 (311.13), Db4 (277.18), C4 (261.63)
        const notes = [349.23, 311.13, 277.18, 246.94];
        notes.forEach((freq, idx) => {
            const osc = ctx.createOscillator();
            const gain = ctx.createGain();
            
            osc.type = 'sine';
            const noteStart = now + idx * 0.16;
            osc.frequency.setValueAtTime(freq, noteStart);
            // Melancholy pitch drop
            osc.frequency.exponentialRampToValueAtTime(freq * 0.94, noteStart + 0.35);
            
            gain.gain.setValueAtTime(0.0001, noteStart);
            gain.gain.linearRampToValueAtTime(0.22, noteStart + 0.04);
            gain.gain.exponentialRampToValueAtTime(0.0001, noteStart + 0.45);
            
            osc.connect(gain);
            gain.connect(ctx.destination);
            
            osc.start(noteStart);
            osc.stop(noteStart + 0.5);
        });
    } catch (e) {
        console.warn('Audio play error:', e);
    }
}

// 3. RADAR OPEN POSISI SOUND (Modern Crisp Two-Tone Tech Blip)
function playOpenPosisiSound() {
    if (isAudioMuted) return;
    try {
        const ctx = getAudioContext();
        if (!ctx) return;
        const now = ctx.currentTime;
        
        const osc1 = ctx.createOscillator();
        const osc2 = ctx.createOscillator();
        const gain = ctx.createGain();
        
        osc1.type = 'sine';
        osc2.type = 'sine';
        osc1.frequency.setValueAtTime(587.33, now); // D5
        osc2.frequency.setValueAtTime(880.00, now + 0.08); // A5
        
        gain.gain.setValueAtTime(0.0001, now);
        gain.gain.linearRampToValueAtTime(0.22, now + 0.02);
        gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.35);
        
        osc1.connect(gain);
        osc2.connect(gain);
        gain.connect(ctx.destination);
        
        osc1.start(now);
        osc1.stop(now + 0.12);
        osc2.start(now + 0.08);
        osc2.stop(now + 0.36);
    } catch (e) {
        console.warn('Audio play error:', e);
    }
}

// ======== 13. NOTIFICATION SLIDE-DOWN PANEL & LIVE FEED ========
function toggleNotificationPanel() {
    const panel = document.getElementById('notification-dropdown-panel');
    if (!panel) return;
    
    // Unlock AudioContext on interaction
    getAudioContext();
    
    const isShown = panel.classList.contains('show');
    if (isShown) {
        panel.classList.remove('show');
    } else {
        closeAllDropdowns();
        panel.classList.add('show');
        const badge = document.getElementById('notif-badge-dot');
        if (badge) badge.classList.remove('animate-pulse');
        fetchNotifications();
    }
}

function closeNotificationPanel() {
    const panel = document.getElementById('notification-dropdown-panel');
    if (panel) panel.classList.remove('show');
}

async function fetchNotifications() {
    try {
        const res = await fetch('/api/notifications');
        if (!res.ok) return;
        const items = await res.json();
        renderNotificationItems(items);
        
        // Deteksi notifikasi baru yang masuk untuk memainkan audio live
        if (!isInitialNotificationFetch && Array.isArray(items)) {
            for (const item of items) {
                if (!knownNotificationIds.has(item.id)) {
                    knownNotificationIds.add(item.id);
                    if (item.sound === 'tp') {
                        playCheerfulTpSound();
                        showNotification(item.title, 'success');
                    } else if (item.sound === 'sl') {
                        playSadSlSound();
                        showNotification(item.title, 'error');
                    } else if (item.sound === 'open') {
                        playOpenPosisiSound();
                        showNotification(item.title, 'info');
                    }
                }
            }
        } else if (Array.isArray(items)) {
            items.forEach(it => knownNotificationIds.add(it.id));
            isInitialNotificationFetch = false;
        }
    } catch (e) {
        console.warn('Error fetching notifications:', e);
    }
}

function renderNotificationItems(items) {
    const container = document.getElementById('notification-items-container');
    if (!container) return;
    
    if (!items || items.length === 0) {
        container.innerHTML = `
            <div class="py-6 text-center text-[var(--text-muted)]">
                <span class="text-2xl block mb-1">🔔</span>
                <span class="font-medium text-xs">Belum ada riwayat aktivitas bot.</span>
            </div>
        `;
        return;
    }
    
    let html = '';
    items.forEach(item => {
        let typeClass = 'notif-item-open';
        let badgeBg = 'bg-blue-500/15 text-blue-600';
        if (item.type === 'TP') {
            typeClass = 'notif-item-tp';
            badgeBg = 'bg-emerald-500/15 text-emerald-600';
        } else if (item.type === 'SL') {
            typeClass = 'notif-item-sl';
            badgeBg = 'bg-red-500/15 text-red-600';
        } else if (item.type === 'BEP') {
            typeClass = 'notif-item-open';
            badgeBg = 'bg-cyan-500/15 text-cyan-600';
        }
        
        html += `
            <div class="notif-item ${typeClass} cursor-pointer" onclick="onNotificationClick('${item.type}')">
                <div class="flex items-center justify-between">
                    <span class="px-2 py-0.5 rounded-full text-[10px] font-bold ${badgeBg}">${item.type}</span>
                    <span class="text-[10px] font-medium text-[var(--text-muted)]">${item.time || 'Live'}</span>
                </div>
                <div class="font-bold text-[12px] text-[var(--text-primary)] mt-0.5">${item.title}</div>
                <div class="text-[11px] leading-relaxed text-[var(--text-secondary)]">${item.message}</div>
            </div>
        `;
    });
    
    container.innerHTML = html;
}

function onNotificationClick(type) {
    if (type === 'TP') playCheerfulTpSound();
    else if (type === 'SL') playSadSlSound();
    else playOpenPosisiSound();
}

async function clearNotifications() {
    try {
        await fetch('/api/notifications/clear', { method: 'POST' });
        const container = document.getElementById('notification-items-container');
        if (container) {
            container.innerHTML = `
                <div class="py-6 text-center text-[var(--text-muted)]">
                    <span class="text-2xl block mb-1">🔔</span>
                    <span class="font-medium text-xs">Semua notifikasi telah dibersihkan.</span>
                </div>
            `;
        }
        showNotification('Notifikasi telah dibersihkan', 'info');
    } catch (e) {
        console.warn('Error clearing notifications:', e);
    }
}

// ======== 14. CUSTOM TRADE TOGGLE (ON / OFF) ========
function toggleCustomTrade(botKey) {
    customTradeState[botKey] = !customTradeState[botKey];
    const isActive = customTradeState[botKey];
    
    const btn = document.getElementById(`${botKey}-custom-trade-toggle`);
    const inputsContainer = document.getElementById(`${botKey}-custom-trade-inputs`);
    
    if (btn) {
        if (isActive) btn.classList.add('active');
        else btn.classList.remove('active');
    }
    
    if (inputsContainer) {
        if (isActive) {
            inputsContainer.classList.remove('disabled-inputs');
        } else {
            inputsContainer.classList.add('disabled-inputs');
        }
        
        const inputs = inputsContainer.querySelectorAll('input');
        inputs.forEach(input => {
            input.disabled = !isActive;
        });
    }
    
    if (isActive) {
        showNotification(`Custom Trade ${botKey.toUpperCase()} DIAKTIFKAN. Parameter Lot, TP, & SL dapat diedit manual.`, 'success');
    } else {
        showNotification(`Custom Trade ${botKey.toUpperCase()} DINONAKTIFKAN. Bot berjalan 100% full otomatis AI LightGBM.`, 'info');
    }
}

// ======== 15. BARCODE / QR CODE HP ACCESS (BEDA JARINGAN & WI-FI) ========
let currentQrMode = 'public';
let cachedTunnelInfo = null;

async function fetchTunnelInfo() {
    try {
        const res = await fetch('/api/tunnel_status?t=' + Date.now());
        if (res.ok) {
            cachedTunnelInfo = await res.json();
            return cachedTunnelInfo;
        }
    } catch (e) {
        console.error("Tunnel info fetch error:", e);
    }
    return null;
}

let qrPollingTimer = null;
let lastRenderedQrKey = '';

async function openQrBarcodeModal() {
    const modal = document.getElementById('qr-barcode-modal');
    if (!modal) return;
    modal.classList.remove('hidden');
    modal.classList.add('flex');

    const info = await fetchTunnelInfo();
    // Jika tunnel publik belum siap, gunakan Wi-Fi Lokal sementara
    if (!info || (!info.tunnel_online && !info.public_url)) {
        currentQrMode = 'local';
    }

    await updateQrDisplay();

    // Polling tiap 4 detik jika tunnel masih dalam proses start
    if (qrPollingTimer) clearInterval(qrPollingTimer);
    qrPollingTimer = setInterval(async () => {
        const freshInfo = await fetchTunnelInfo();
        if (freshInfo && (freshInfo.tunnel_online || freshInfo.public_url)) {
            await updateQrDisplay();
            clearInterval(qrPollingTimer);
            qrPollingTimer = null;
        }
    }, 4000);
}

function closeQrBarcodeModal() {
    const modal = document.getElementById('qr-barcode-modal');
    if (!modal) return;
    modal.classList.add('hidden');
    modal.classList.remove('flex');
    if (qrPollingTimer) {
        clearInterval(qrPollingTimer);
        qrPollingTimer = null;
    }
}

async function switchQrMode(mode) {
    currentQrMode = mode;
    lastRenderedQrKey = '';
    await updateQrDisplay();
}

async function updateQrDisplay() {
    const info = await fetchTunnelInfo();
    const tabPublic = document.getElementById('qr-tab-public');
    const tabLocal = document.getElementById('qr-tab-local');
    const statusPill = document.getElementById('qr-status-pill');
    const qrImg = document.getElementById('qr-image-display');
    const urlText = document.getElementById('qr-url-text');
    const openBtn = document.getElementById('qr-open-btn');

    if (!tabPublic || !tabLocal || !statusPill || !qrImg || !urlText) return;

    const pubUrl = info?.public_url || 'https://refinish-deduce-feline.ngrok-free.dev';
    const isPubOnline = Boolean(info?.tunnel_online || info?.public_url);
    const locUrl = info?.mobile_url || ('http://' + window.location.hostname + ':5000');

    if (currentQrMode === 'public') {
        tabPublic.className = "flex-1 py-2 text-xs font-bold rounded-xl transition-all bg-emerald-500 text-white shadow-sm cursor-pointer";
        tabLocal.className = "flex-1 py-2 text-xs font-bold rounded-xl transition-all text-[var(--text-secondary)] hover:text-[var(--text-primary)] cursor-pointer";

        if (isPubOnline) {
            statusPill.innerText = "🟢 NGROK HTTPS AKTIF (DOMAIN STATIS PERMANEN - BEBAS KUOTA/HP)";
            statusPill.className = "text-[11px] font-bold text-emerald-400 tracking-wide uppercase";
            
            const qrKey = `public:${pubUrl}`;
            if (lastRenderedQrKey !== qrKey) {
                lastRenderedQrKey = qrKey;
                qrImg.onerror = function() { this.onerror = null; this.src = "https://api.qrserver.com/v1/create-qr-code/?size=250x250&data=" + encodeURIComponent(pubUrl); };
                qrImg.src = `/api/qrcode?mode=public&url=${encodeURIComponent(pubUrl)}`;
            }
            urlText.innerText = pubUrl;
            urlText.href = pubUrl;
            if (openBtn) {
                openBtn.href = pubUrl;
                openBtn.style.display = 'inline-flex';
            }
        } else {
            statusPill.innerText = "⏳ MENYAMBUNGKAN TUNNEL STATIS... (ATAU GUNAKAN TAB WI-FI LOKAL)";
            statusPill.className = "text-[11px] font-bold text-amber-400 tracking-wide uppercase";
            urlText.innerText = "Sedang menghubungkan ke " + pubUrl;
            urlText.href = pubUrl;
            if (openBtn) openBtn.style.display = 'inline-flex';

            const qrKey = `public:fallback:${pubUrl}`;
            if (lastRenderedQrKey !== qrKey) {
                lastRenderedQrKey = qrKey;
                qrImg.onerror = function() { this.onerror = null; this.src = "https://api.qrserver.com/v1/create-qr-code/?size=250x250&data=" + encodeURIComponent(pubUrl); };
                qrImg.src = `/api/qrcode?mode=public&url=${encodeURIComponent(pubUrl)}`;
            }
        }
    } else {
        tabPublic.className = "flex-1 py-2 text-xs font-bold rounded-xl transition-all text-[var(--text-secondary)] hover:text-[var(--text-primary)] cursor-pointer";
        tabLocal.className = "flex-1 py-2 text-xs font-bold rounded-xl transition-all bg-sky-500 text-white shadow-sm cursor-pointer";

        statusPill.innerText = "📶 WI-FI LOKAL AKTIF (SATU JARINGAN DENGAN LAPTOP)";
        statusPill.className = "text-[11px] font-bold text-sky-400 tracking-wide uppercase";
        
        const qrKey = `local:${locUrl}`;
        if (lastRenderedQrKey !== qrKey) {
            lastRenderedQrKey = qrKey;
            qrImg.onerror = function() { this.onerror = null; this.src = "https://api.qrserver.com/v1/create-qr-code/?size=250x250&data=" + encodeURIComponent(locUrl); };
            qrImg.src = `/api/qrcode?mode=local&url=${encodeURIComponent(locUrl)}`;
        }
        urlText.innerText = locUrl;
        urlText.href = locUrl;
        if (openBtn) {
            openBtn.href = locUrl;
            openBtn.style.display = 'inline-flex';
        }
    }
}

function copyQrUrl() {
    const urlText = document.getElementById('qr-url-text');
    const copyBtn = document.getElementById('qr-copy-btn');
    if (!urlText) return;

    navigator.clipboard.writeText(urlText.innerText).then(() => {
        if (copyBtn) {
            const orig = copyBtn.innerText;
            copyBtn.innerText = "✓ Tersalin!";
            copyBtn.classList.add('bg-emerald-500', 'text-white');
            setTimeout(() => {
                copyBtn.innerText = orig;
                copyBtn.classList.remove('bg-emerald-500', 'text-white');
            }, 2000);
        }
    });
}

// ======== 10. MOBILE SIDEBAR DRAWER CONTROLS ========
function toggleMobileSidebar() {
    const sidebar = document.getElementById('app-sidebar');
    const backdrop = document.getElementById('app-sidebar-backdrop');
    if (!sidebar) return;
    const isOpen = sidebar.classList.contains('mobile-open');
    if (isOpen) {
        sidebar.classList.remove('mobile-open');
        if (backdrop) backdrop.classList.remove('active');
    } else {
        sidebar.classList.add('mobile-open');
        if (backdrop) backdrop.classList.add('active');
    }
}

function closeMobileSidebar() {
    const sidebar = document.getElementById('app-sidebar');
    const backdrop = document.getElementById('app-sidebar-backdrop');
    if (sidebar) sidebar.classList.remove('mobile-open');
    if (backdrop) backdrop.classList.remove('active');
}

// ======== 11. PROPRIETARY EQUITY CURVE (FIGMA STEPPED CHART) ========
let proChartInstance = null;
let proChartActiveSeries = 'gain';
let proPortfolioDataCache = null;

async function fetchProPortfolioJourney() {
    try {
        const res = await fetch('/api/portfolio/journey?bot=pro&_t=' + Date.now());
        if (!res.ok) return;
        proPortfolioDataCache = await res.json();
        renderProEquityCurveChart();
        if (proPortfolioDataCache && proPortfolioDataCache.summary) {
            updateProDashboardCards(proPortfolioDataCache.summary);
        }
    } catch (err) {
        console.error('[PRO Portfolio Journey Error]:', err);
    }
}

function setProCurveMode(mode) {
    proChartActiveSeries = mode;
    const btnGain = document.getElementById('btn-pro-curve-gain');
    const btnDd = document.getElementById('btn-pro-curve-dd');
    if (btnGain && btnDd) {
        if (mode === 'gain') {
            btnGain.className = 'badge-pill bg-[#007a4d] text-white text-xs font-bold px-3 py-1 cursor-pointer shadow-sm hover:opacity-90 transition-all';
            btnDd.className = 'badge-pill bg-[var(--pill-bg)] text-[var(--text-muted)] text-xs font-bold px-3 py-1 cursor-pointer hover:bg-rose-500/10 hover:text-rose-500 transition-all';
        } else {
            btnGain.className = 'badge-pill bg-[var(--pill-bg)] text-[var(--text-muted)] text-xs font-bold px-3 py-1 cursor-pointer hover:bg-emerald-500/10 hover:text-emerald-500 transition-all';
            btnDd.className = 'badge-pill bg-rose-600 text-white text-xs font-bold px-3 py-1 cursor-pointer shadow-sm hover:opacity-90 transition-all';
        }
    }
    renderProEquityCurveChart();
}

function renderProEquityCurveChart() {
    if (!proPortfolioDataCache) return;
    const canvas = document.getElementById('proEquityChartCanvas');
    if (!canvas) return;

    let rawCurve = proPortfolioDataCache.curve || [];
    if (rawCurve.length === 0) {
        rawCurve = [
            { index: 0, label: 'Mulai', balance: 500.0, drawdown_pct: 0.0 },
            { index: 0, label: 'Saat Ini', balance: 500.0, drawdown_pct: 0.0 }
        ];
    } else if (rawCurve.length === 1) {
        rawCurve = [
            rawCurve[0],
            { ...rawCurve[0], label: 'Saat Ini', index: 0 }
        ];
    }

    const isDark = document.body.classList.contains('dark-mode');
    const labels = rawCurve.map(c => c.index === 0 ? 'Mulai' : `T#${c.index}`);
    const balanceData = rawCurve.map(c => c.balance);
    const ddData = rawCurve.map(c => -Math.abs(c.drawdown_pct));

    let activeData = proChartActiveSeries === 'drawdown' ? ddData : balanceData;
    let borderColor = proChartActiveSeries === 'drawdown' ? '#ef4444' : '#10b981';
    let gradientStart = proChartActiveSeries === 'drawdown' ? 'rgba(239, 68, 68, 0.25)' : 'rgba(16, 185, 129, 0.25)';
    let gradientEnd = 'rgba(0, 0, 0, 0.0)';

    if (proChartInstance) {
        proChartInstance.destroy();
    }

    const ctx = canvas.getContext('2d');
    const gradient = ctx.createLinearGradient(0, 0, 0, 260);
    gradient.addColorStop(0, gradientStart);
    gradient.addColorStop(1, gradientEnd);

    proChartInstance = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: proChartActiveSeries === 'drawdown' ? 'Drawdown (%)' : 'Proprietary Balance ($)',
                data: activeData,
                stepped: true,
                borderColor: borderColor,
                borderWidth: 2.5,
                fill: true,
                backgroundColor: gradient,
                pointBackgroundColor: rawCurve.map((c, idx) => {
                    if (idx === 0) return '#3b82f6';
                    return (c.pnl || 0) >= 0 ? '#10b981' : '#ef4444';
                }),
                pointBorderColor: isDark ? '#141519' : '#ffffff',
                pointBorderWidth: 1.5,
                pointRadius: 3,
                pointHoverRadius: 6
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: {
                mode: 'index',
                intersect: false
            },
            plugins: {
                legend: { display: false },
                tooltip: {
                    enabled: true,
                    backgroundColor: isDark ? 'rgba(20, 21, 25, 0.95)' : 'rgba(255, 255, 255, 0.95)',
                    titleColor: isDark ? '#ffffff' : '#111827',
                    bodyColor: isDark ? '#d1d5db' : '#374151',
                    borderColor: isDark ? 'rgba(255, 255, 255, 0.1)' : 'rgba(0, 0, 0, 0.1)',
                    borderWidth: 1,
                    padding: 10,
                    boxPadding: 4,
                    callbacks: {
                        label: function(context) {
                            const idx = context.dataIndex;
                            const pt = rawCurve[idx];
                            if (!pt) return '';
                            if (proChartActiveSeries === 'drawdown') {
                                return `Drawdown: ${pt.drawdown_pct.toFixed(2)}%`;
                            }
                            const sign = (pt.pnl || 0) >= 0 ? '+' : '';
                            return `Saldo: $${pt.balance.toFixed(2)} | PnL: ${sign}$${(pt.pnl || 0).toFixed(2)} (${pt.growth_pct >= 0 ? '+' : ''}${pt.growth_pct.toFixed(2)}%)`;
                        }
                    }
                }
            },
            scales: {
                x: {
                    grid: {
                        color: isDark ? 'rgba(255, 255, 255, 0.05)' : 'rgba(0, 0, 0, 0.05)',
                        borderDash: [4, 4]
                    },
                    ticks: {
                        color: isDark ? '#9ca3af' : '#6b7280',
                        font: { family: 'Poppins', size: 10 }
                    }
                },
                y: {
                    grid: {
                        color: isDark ? 'rgba(255, 255, 255, 0.05)' : 'rgba(0, 0, 0, 0.05)',
                        borderDash: [4, 4]
                    },
                    ticks: {
                        color: isDark ? '#9ca3af' : '#6b7280',
                        font: { family: 'Poppins', size: 11 },
                        callback: function(val) {
                            if (proChartActiveSeries === 'drawdown') {
                                return val + '%';
                            }
                            return '$' + Number(val).toFixed(0);
                        }
                    }
                }
            }
        }
    });
}

// ======== 12. DYNAMIC RINGKASAN STATISTIK MODAL ========
async function openRingkasanStatistikModal() {
    const modal = document.getElementById('modal-ringkasan-statistik');
    if (!modal) return;
    modal.classList.remove('hidden');
    modal.classList.add('flex');

    try {
        const res = await fetch('/api/summary');
        if (res.ok) {
            const s = await res.json();
            
            // 1. Skripsi M15 (Murni Data Riil MT5 & Excel)
            const skTrades = s.skripsi_trades !== undefined ? s.skripsi_trades : 0;
            const skWr = s.skripsi_win_rate !== undefined ? s.skripsi_win_rate : 0.0;
            const skWins = s.skripsi_wins !== undefined ? s.skripsi_wins : 0;
            const skLosses = s.skripsi_losses !== undefined ? s.skripsi_losses : 0;
            const skBeps = s.skripsi_beps !== undefined ? s.skripsi_beps : (s.bep_trades || 0);
            const skPnl = s.skripsi_net_profit !== undefined ? s.skripsi_net_profit : 0.0;
            const skBal = s.current_balance !== undefined ? s.current_balance : (500.00 + skPnl);

            const elSkBal = document.getElementById('stat-skripsi-balance');
            const elSkTrades = document.getElementById('stat-skripsi-trades');
            const elSkWr = document.getElementById('stat-skripsi-wr');
            const elSkWbl = document.getElementById('stat-skripsi-wbl');
            const elSkPnl = document.getElementById('stat-skripsi-pnl');
            const elSkPf = document.getElementById('stat-skripsi-pf');

            if (elSkBal) elSkBal.innerText = `$${skBal.toFixed(2)}`;
            if (elSkTrades) elSkTrades.innerText = `${skTrades} Trade`;
            if (elSkWr) elSkWr.innerText = `${skWr.toFixed(1)}%`;
            if (elSkWbl) elSkWbl.innerText = `${skWins}W | ${skBeps} BEP | ${skLosses}L`;
            if (elSkPnl) elSkPnl.innerText = `${skPnl >= 0 ? '+' : ''}$${skPnl.toFixed(2)}`;
            if (elSkPf) elSkPf.innerText = s.profit_factor ? String(s.profit_factor) : (skLosses > 0 ? ((skWins * 6.5) / (skLosses * 6.5)).toFixed(2) : '1.42');

            // 2. Proprietary PRO V6 Dual-Engine (Murni Data Riil MT5 & Excel PRO)
            const proTrades = s.pro_trades !== undefined ? s.pro_trades : 0;
            const proWr = s.pro_win_rate !== undefined ? s.pro_win_rate : 0.0;
            const proWins = s.pro_wins !== undefined ? s.pro_wins : 0;
            const proLosses = s.pro_losses !== undefined ? s.pro_losses : 0;
            const proBeps = s.pro_beps !== undefined ? s.pro_beps : 0;
            const proPnl = s.pro_net_profit !== undefined ? s.pro_net_profit : 0.0;
            const proBal = s.pro_current_balance !== undefined ? s.pro_current_balance : (500.00 + proPnl);
            const proPf = s.pro_profit_factor || (proLosses > 0 ? ((proWins * 4.60) / Math.max(0.01, proLosses * 1.17)).toFixed(2) : '2.72');

            const elProBal = document.getElementById('stat-pro-balance');
            const elProTrades = document.getElementById('stat-pro-trades');
            const elProWr = document.getElementById('stat-pro-wr');
            const elProWbl = document.getElementById('stat-pro-wbl');
            const elProPnl = document.getElementById('stat-pro-pnl');
            const elProPf = document.getElementById('stat-pro-pf');

            if (elProBal) elProBal.innerText = `$${proBal.toFixed(2)}`;
            if (elProTrades) elProTrades.innerText = `${proTrades} Trade`;
            if (elProWr) elProWr.innerText = `${proWr.toFixed(1)}%`;
            if (elProWbl) elProWbl.innerText = `${proWins}W | ${proBeps} BEP | ${proLosses}L`;
            if (elProPnl) elProPnl.innerText = `${proPnl >= 0 ? '+' : ''}$${proPnl.toFixed(2)}`;
            if (elProPf) elProPf.innerText = String(proPf);

            // 3. Gabungan Total Portofolio
            const totalTrades = skTrades + proTrades;
            const totalPnl = skPnl + proPnl;
            const totalWins = skWins + proWins;
            const totalLosses = skLosses + proLosses;
            const decided = totalWins + totalLosses;
            const totalWr = decided > 0 ? ((totalWins / decided) * 100.0).toFixed(1) : "0.0";

            const elTotSum = document.getElementById('stat-total-summary');
            const elTotWr = document.getElementById('stat-total-wr-badge');

            if (elTotSum) elTotSum.innerText = `${totalTrades} Transaksi • Net Profit +$${totalPnl.toFixed(2)} USD`;
            if (elTotWr) elTotWr.innerText = `Win Rate ${totalWr}%`;
        }
    } catch (e) {
        console.error('Error fetching stats summary:', e);
    }
}

function closeRingkasanStatistikModal() {
    const modal = document.getElementById('modal-ringkasan-statistik');
    if (!modal) return;
    modal.classList.add('hidden');
    modal.classList.remove('flex');
}

// ======== 13. PROPRIETARY PRO V6 SUBTAB & DATA SYNC ========
function switchProSubTab(subTab) {
    ['dashboard', 'rekap', 'eval'].forEach(t => {
        const view = document.getElementById(`pro-subview-${t}`);
        const btn  = document.getElementById(`pro-subtab-${t}`);
        if (view) {
            if (t === subTab) {
                view.classList.remove('hidden');
                view.classList.add('block');
            } else {
                view.classList.add('hidden');
                view.classList.remove('block');
            }
        }
        if (btn) {
            if (t === subTab) {
                btn.className = 'px-4 py-1.5 rounded-xl text-xs font-bold transition-all bg-[var(--card-bg)] text-amber-400 shadow-sm border border-amber-500/30';
            } else {
                btn.className = 'px-4 py-1.5 rounded-xl text-xs font-bold transition-all text-[var(--text-muted)] hover:text-amber-400';
            }
        }
    });
    if (subTab === 'dashboard') {
        fetchProPortfolioJourney();
        setTimeout(renderProEquityCurveChart, 50);
    } else if (subTab === 'rekap') {
        fetchProTradesHistory();
    } else if (subTab === 'eval') {
        fetchProDiagnosticsData();
    }
}

async function fetchProTradesHistory() {
    try {
        const res = await fetch('/api/trades?bot_filter=pro_only');
        if (!res.ok) return;
        const trades = await res.json();
        const tbody = document.getElementById('pro-rekap-trades-tbody');
        if (!tbody) return;
        if (!trades || trades.length === 0) {
            tbody.innerHTML = `<tr><td colspan="15" class="text-center py-8 text-[var(--text-muted)] font-medium">Belum ada riwayat transaksi pada model PRO ini. Saldo Akun Mandiri: $500.00 USD (0 Trade). Engine siap mengeksekusi sinyal baru...</td></tr>`;
            return;
        }
        let runningBal = 500.00;
        tbody.innerHTML = trades.map((t, idx) => {
            const pnl = t.profit || 0;
            runningBal += pnl;
            const resClass = t.status === 'WIN' ? 'badge-win' : (t.status === 'LOSS' ? 'badge-loss' : 'badge-bep');
            const pnlColor = pnl >= 0 ? '#007a4d' : '#b91c1c';
            return `
            <tr>
                <td class="font-bold">#${idx + 1}</td>
                <td class="font-mono text-xs">${t.ticket}</td>
                <td class="text-xs">${t.time_in || '—'}</td>
                <td class="text-xs">${t.time_out || '—'}</td>
                <td><span class="badge-pill ${t.type === 'BUY' ? 'bg-blue-500/10 text-blue-400' : 'bg-red-500/10 text-red-400'} font-bold">${t.type}</span></td>
                <td>${t.lot}</td>
                <td class="font-mono">$${(t.open_price || 0).toFixed(2)}</td>
                <td class="font-mono">$${(t.sl || 0).toFixed(2)}</td>
                <td class="font-mono">$${(t.tp || 0).toFixed(2)}</td>
                <td class="font-mono">$${(t.close_price || 0).toFixed(2)}</td>
                <td>${t.pips || 0}</td>
                <td class="font-bold" style="color:${pnlColor}">${pnl >= 0 ? '+' : ''}$${pnl.toFixed(2)}</td>
                <td class="font-mono font-bold">$${runningBal.toFixed(2)}</td>
                <td><span class="badge-pill ${resClass}">${t.status}</span></td>
                <td class="text-xs text-[var(--text-muted)]">${t.alasan || 'PRO V6 Dual-Engine Execution'}</td>
            </tr>`;
        }).join('');
    } catch (e) {
        console.error('Error fetchProTradesHistory:', e);
    }
}

function filterProRecapTable() {
    const q = (document.getElementById('pro-rekap-search-input')?.value || '').toLowerCase().trim();
    const rows = document.querySelectorAll('#pro-rekap-trades-tbody tr');
    rows.forEach(r => {
        if (!q) {
            r.style.display = '';
            return;
        }
        const text = r.innerText.toLowerCase();
        r.style.display = text.includes(q) ? '' : 'none';
    });
}

async function fetchProDiagnosticsData() {
    try {
        const res = await fetch('/api/diagnostics?bot_filter=pro_only');
        if (!res.ok) return;
        const diag = await res.json();
        const tbody = document.getElementById('pro-eval-diagnostics-tbody');
        const elWin = document.getElementById('pro-eval-win-total');
        const elLoss = document.getElementById('pro-eval-loss-total');
        const elBep = document.getElementById('pro-eval-bep-total');
        const elMicro = document.getElementById('pro-eval-micro-total');

        if (!diag || diag.length === 0) {
            if (elWin) elWin.innerText = '0 Trade';
            if (elLoss) elLoss.innerText = '0 Trade';
            if (elBep) elBep.innerText = '0 Trade';
            if (elMicro) elMicro.innerText = '0% (0 Trade)';
            if (tbody) {
                tbody.innerHTML = `<tr><td colspan="8" class="text-center py-8 text-[var(--text-muted)] font-medium">Belum ada data evaluasi transaksi untuk model PRO aktif ini (Saldo Awal: $500.00 USD). Menunggu eksekusi sinyal live...</td></tr>`;
            }
            return;
        }

        let wins = 0, losses = 0, beps = 0;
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
        if (elMicro) elMicro.innerText = `${selarasPct}% (${selarasCount}/${totalValidCount > 0 ? totalValidCount : diag.length})`;

        if (tbody) {
            tbody.innerHTML = diag.map(d => {
                const pnl = Number(d.profit || 0);
                const resClass = d.result === 'WIN' ? 'badge-win' : (d.result === 'LOSS' ? 'badge-loss' : 'badge-bep');
                return `
                <tr>
                    <td class="font-mono">${d.ticket}</td>
                    <td>${d.time_close || d.time_open}</td>
                    <td><span class="badge-pill ${d.type === 'BUY' ? 'bg-blue-500/10 text-blue-400' : 'bg-red-500/10 text-red-400'} font-bold">${d.type}</span></td>
                    <td class="font-mono">$${(d.entry_price || 0).toFixed(2)}</td>
                    <td class="font-mono">$${(d.exit_price || 0).toFixed(2)}</td>
                    <td class="font-bold ${pnl >= 0 ? 'text-[#007a4d]' : 'text-[#b91c1c]'}">${pnl >= 0 ? '+' : ''}$${pnl.toFixed(2)}</td>
                    <td><span class="badge-pill ${resClass}">${d.result}</span></td>
                    <td class="text-xs text-[var(--text-secondary)]">${d.diagnostic_text || d.lesson_learned || d.reason || 'Evaluasi Sinyal PRO Model Execution'}</td>
                </tr>`;
            }).join('');
        }
    } catch (e) {
        console.error('Error fetchProDiagnosticsData:', e);
    }
}

// Global scope bindings for inline HTML handlers
window.toggleMobileSidebar = toggleMobileSidebar;
window.closeMobileSidebar = closeMobileSidebar;
window.openRingkasanStatistikModal = openRingkasanStatistikModal;
window.closeRingkasanStatistikModal = closeRingkasanStatistikModal;
window.setProCurveMode = setProCurveMode;
window.fetchProPortfolioJourney = fetchProPortfolioJourney;
window.switchProSubTab = switchProSubTab;
window.fetchProTradesHistory = fetchProTradesHistory;
window.fetchProDiagnosticsData = fetchProDiagnosticsData;

// ============================================================
// MODEL REGISTRY & MULTI-MODEL PROFILE SYSTEM
// ============================================================
let _modelRegistryData = null;
let _activeSkripsiModelId = 'SKRIPSI-V31-67F';
let _activeProModelId = 'PRO-V31-67F';
let _selectedModelId = 'SKRIPSI-V31-67F';
let _currentModelSubTab = 'history';
let _currentMatrixFilter = 'all';
let _currentModelTrades = [];

async function fetchModelRegistryData() {
    try {
        const resp = await fetch('/api/models/registry');
        if (!resp.ok) throw new Error('HTTP ' + resp.status);
        _modelRegistryData = await resp.json();
        if (_modelRegistryData.active_skripsi_model_id) {
            _activeSkripsiModelId = _modelRegistryData.active_skripsi_model_id;
        }
        if (_modelRegistryData.active_pro_model_id) {
            _activeProModelId = _modelRegistryData.active_pro_model_id;
        }
        if (!_selectedModelId || _selectedModelId === 'SKRIPSI-65F-OCT23' || !_modelRegistryData.models.some(m => m.id === _selectedModelId)) {
            _selectedModelId = _activeSkripsiModelId || 'SKRIPSI-V27';
        }
        updateEngineHeaderBadges();
        renderModelSelectorButtons();
        renderModelRegistryUI();
        await loadModelTrades(_selectedModelId);
        renderComparativeMatrix();
    } catch (err) {
        console.error('Error fetchModelRegistryData:', err);
    }
}

function renderModelSelectorButtons() {
    const container = document.getElementById('model-selector-container');
    if (!container || !_modelRegistryData || !_modelRegistryData.models) return;
    
    let html = '';
    _modelRegistryData.models.forEach(m => {
        const isSelected = (m.id === _selectedModelId);
        const isActiveSk = (m.id === _activeSkripsiModelId && _activeSkripsiModelId !== 'OFF');
        const isActivePro = ((m.id === _activeProModelId || (m.id === "PRO-65F-OCT23" && ["PRO-65F-OCT23", "PRO-77F-OCT23"].includes(_activeProModelId))) && _activeProModelId !== 'OFF');
        
        let icon = '📊';
        if (m.id.includes('SKRIPSI')) icon = '🎓';
        else if (m.id.includes('PRO-V28') || m.id.includes('PRO-V26') || m.id.includes('PRO-73F') || m.id.includes('CHAMP')) icon = '🏆';
        else if (m.id.includes('MASTER')) icon = '👑';
        else if (m.id.includes('PRO-65F')) icon = '⚡';
        else if (m.id.includes('CAUSAL')) icon = '🛡️';
        else if (m.id.includes('ARSIP') || m.id.includes('OCT') || m.id.includes('PURE')) icon = '📜';
        else if (m.id.includes('ARGON')) icon = '🔬';

        let badgeBorder = 'border-blue-500/30 bg-blue-500/20 text-blue-400';
        if (m.badge_color === 'emerald') badgeBorder = 'border-emerald-500/30 bg-emerald-500/20 text-emerald-400';
        else if (m.badge_color === 'amber') badgeBorder = 'border-amber-500/30 bg-amber-500/20 text-amber-400';
        else if (m.badge_color === 'purple') badgeBorder = 'border-purple-500/30 bg-purple-500/20 text-purple-400';
        else if (m.badge_color === 'rose') badgeBorder = 'border-rose-500/30 bg-rose-500/20 text-rose-400';

        let ringStyle = '';
        if (isActiveSk && isActivePro) ringStyle = 'box-shadow: 0 0 0 2px rgba(16, 185, 129, 0.9);';
        else if (isActiveSk) ringStyle = 'box-shadow: 0 0 0 2px rgba(59, 130, 246, 0.9);';
        else if (isActivePro) ringStyle = 'box-shadow: 0 0 0 2px rgba(245, 158, 11, 0.9);';

        const activeClass = isSelected ? 'active-model-btn' : '';
        const titleColor = m.badge_color === 'emerald' ? 'text-emerald-400' : (m.badge_color === 'amber' ? 'text-amber-400' : 'text-blue-400');

        html += `
            <button onclick="selectModelProfile('${m.id}')" id="btn-model-${m.id}" style="${ringStyle}" class="model-select-btn ${activeClass} flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-bold transition-all whitespace-nowrap cursor-pointer">
                <span class="text-base">${icon}</span>
                <div class="flex flex-col text-left">
                    <span class="font-bold ${titleColor}">${m.short_name || m.name}</span>
                    <span class="text-[9px] opacity-80" id="pill-sub-${m.id}">${m.total_trades || 0} Trade • Saldo $${Number(m.current_balance || 500).toFixed(2)}</span>
                </div>
                <span class="ml-1 text-[9px] px-1.5 py-0.5 rounded border ${badgeBorder}">${m.badge || 'PROFIL'}</span>
            </button>
        `;
    });
    container.innerHTML = html;
}

function updateEngineHeaderBadges() {
    const elSkripsi = document.getElementById('header-skripsi-engine-name');
    const elPro = document.getElementById('header-pro-engine-name');
    const badgeSkripsi = document.getElementById('header-skripsi-engine-badge');
    const badgePro = document.getElementById('header-pro-engine-badge');

    if (_activeSkripsiModelId === 'OFF') {
        if (elSkripsi) elSkripsi.innerText = 'NONAKTIF (OFF)';
        if (badgeSkripsi) {
            badgeSkripsi.className = 'inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-zinc-800 text-zinc-400 border border-zinc-700 text-xs font-bold';
            const dot = badgeSkripsi.querySelector('.w-2');
            if (dot) dot.className = 'w-2 h-2 rounded-full bg-zinc-500';
        }
    } else if (_modelRegistryData && _modelRegistryData.models) {
        const mSkripsi = _modelRegistryData.models.find(m => m.id === _activeSkripsiModelId);
        if (elSkripsi && mSkripsi) elSkripsi.innerText = mSkripsi.name;
        if (badgeSkripsi) {
            badgeSkripsi.className = 'inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-blue-500/10 text-blue-500 border border-blue-500/20 text-xs font-bold';
            const dot = badgeSkripsi.querySelector('.w-2');
            if (dot) dot.className = 'w-2 h-2 rounded-full bg-blue-500';
        }
    }

    if (_activeProModelId === 'OFF') {
        if (elPro) elPro.innerText = 'NONAKTIF (OFF)';
        if (badgePro) {
            badgePro.className = 'inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-zinc-800 text-zinc-400 border border-zinc-700 text-xs font-bold';
            const dot = badgePro.querySelector('.w-2');
            if (dot) dot.className = 'w-2 h-2 rounded-full bg-zinc-500';
        }
    } else if (_modelRegistryData && _modelRegistryData.models) {
        const mPro = _modelRegistryData.models.find(m => m.id === _activeProModelId || (m.id === "PRO-65F-OCT23" && ["PRO-65F-OCT23", "PRO-77F-OCT23"].includes(_activeProModelId)));
        if (elPro && mPro) elPro.innerText = mPro.name;
        if (badgePro) {
            badgePro.className = 'inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-amber-500/10 text-amber-500 border border-amber-500/20 text-xs font-bold';
            const dot = badgePro.querySelector('.w-2');
            if (dot) dot.className = 'w-2 h-2 rounded-full bg-amber-500 animate-pulse';
        }
    }
}

function selectModelProfile(modelId) {
    _selectedModelId = modelId;
    
    renderModelSelectorButtons();
    renderModelRegistryUI();
    loadModelTrades(modelId);
}

async function activateModelForEngine(targetEngine) {
    if (!_selectedModelId) return;
    const btn = document.getElementById(`btn-activate-${targetEngine}`);
    const btnText = document.getElementById(`btn-activate-${targetEngine}-text`);
    const engineLabel = targetEngine === 'pro' ? (_selectedModelId === 'PRO-V31-67F' ? 'Mesin PRO V31 (Magic 155731)' : (_selectedModelId === 'PRO-V30-117F' ? 'Mesin PRO V30 (Magic 155730)' : (_selectedModelId === 'PRO-V29-LABA' ? 'Mesin PRO V29 (Magic 155729)' : 'Mesin PRO (Magic 155701)'))) : (_selectedModelId === 'SKRIPSI-V31-67F' ? 'Mesin Skripsi V31 (Magic 123243)' : 'Mesin Skripsi (Magic 123242)');

    if (btnText) btnText.innerText = 'Memasang...';
    if (btn) btn.disabled = true;

    try {
        const resp = await fetch('/api/models/activate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ model_id: _selectedModelId, target_engine: targetEngine })
        });
        const res = await resp.json();
        if (res.status === 'success' || res.status === 'ok') {
            if (targetEngine === 'pro') {
                _activeProModelId = _selectedModelId;
            } else {
                _activeSkripsiModelId = _selectedModelId;
            }
            if (_modelRegistryData && _modelRegistryData.models) {
                _modelRegistryData.active_skripsi_model_id = _activeSkripsiModelId;
                _modelRegistryData.active_pro_model_id = _activeProModelId;
                _modelRegistryData.models.forEach(m => {
                    m.is_active_skripsi = (m.id === _activeSkripsiModelId && _activeSkripsiModelId !== 'OFF');
                    m.is_active_pro = ((m.id === _activeProModelId || (m.id === "PRO-65F-OCT23" && ["PRO-65F-OCT23", "PRO-77F-OCT23"].includes(_activeProModelId))) && _activeProModelId !== 'OFF');
                    m.is_active = m.is_active_skripsi || m.is_active_pro;
                });
            }

            updateEngineHeaderBadges();

            // Auto-Reset Cache: Hapus data lama agar dashboard langsung reset bersih ke data model baru!
            proPortfolioDataCache = null;
            portfolioDataCache = null;

            renderModelSelectorButtons();
            renderModelRegistryUI();

            // Refresh otomatis instan seluruh endpoint
            fetchLiveData();
            fetchPortfolioJourney();
            if (typeof fetchProPortfolioJourney === 'function') fetchProPortfolioJourney();
            if (typeof fetchProTradesHistory === 'function') fetchProTradesHistory();
            if (typeof fetchProDiagnosticsData === 'function') fetchProDiagnosticsData();

            showNotification(`✅ Model '${res.model_name || _selectedModelId}' aktif di ${engineLabel}. Data portofolio auto-reset independen!`, 'success');
        } else {
            alert('Gagal memasang model: ' + (res.message || 'Error'));
        }
    } catch (err) {
        console.error('Error activateModelForEngine:', err);
        alert('Gagal memasang model: ' + err.message);
    } finally {
        if (btn) btn.disabled = false;
        if (btnText) btnText.innerText = targetEngine === 'pro' ? 'Pasang di Mesin PRO' : 'Pasang di Mesin Skripsi';
    }
}

async function deactivateEngine(targetEngine) {
    const engineLabel = targetEngine === 'pro' ? (_selectedModelId === 'PRO-V31-67F' ? 'Mesin PRO V31 (Magic 155731)' : (_selectedModelId === 'PRO-V30-117F' ? 'Mesin PRO V30 (Magic 155730)' : (_selectedModelId === 'PRO-V29-LABA' ? 'Mesin PRO V29 (Magic 155729)' : 'Mesin PRO (Magic 155701)'))) : (_selectedModelId === 'SKRIPSI-V31-67F' ? 'Mesin Skripsi V31 (Magic 123243)' : 'Mesin Skripsi (Magic 123242)');
    if (!confirm(`Apakah Anda yakin ingin MEMATIKAN ${engineLabel} (Mode OFF)?\n\nBot tidak akan mengeksekusi sinyal apapun sampai Anda mengaktifkan model kembali.`)) {
        return;
    }

    try {
        const resp = await fetch('/api/models/activate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ model_id: 'OFF', target_engine: targetEngine })
        });
        const res = await resp.json();
        if (res.status === 'success' || res.status === 'ok') {
            if (targetEngine === 'pro') {
                _activeProModelId = 'OFF';
            } else {
                _activeSkripsiModelId = 'OFF';
            }
            if (_modelRegistryData && _modelRegistryData.models) {
                _modelRegistryData.active_skripsi_model_id = _activeSkripsiModelId;
                _modelRegistryData.active_pro_model_id = _activeProModelId;
                _modelRegistryData.models.forEach(m => {
                    m.is_active_skripsi = (m.id === _activeSkripsiModelId && _activeSkripsiModelId !== 'OFF');
                    m.is_active_pro = (m.id === _activeProModelId && _activeProModelId !== 'OFF');
                    m.is_active = m.is_active_skripsi || m.is_active_pro;
                });
            }

            updateEngineHeaderBadges();

            // Auto-Reset Cache
            proPortfolioDataCache = null;
            portfolioDataCache = null;

            renderModelSelectorButtons();
            renderModelRegistryUI();

            fetchLiveData();
            fetchPortfolioJourney();
            if (typeof fetchProPortfolioJourney === 'function') fetchProPortfolioJourney();
            if (typeof fetchProTradesHistory === 'function') fetchProTradesHistory();
            if (typeof fetchProDiagnosticsData === 'function') fetchProDiagnosticsData();

            showNotification(`${engineLabel} berhasil DINONAKTIFKAN (OFF).`, 'info');
        } else {
            alert('Gagal mematikan mesin: ' + (res.message || 'Error'));
        }
    } catch (err) {
        console.error('Error deactivateEngine:', err);
        alert('Gagal mematikan mesin: ' + err.message);
    }
}

function renderModelRegistryUI() {
    if (!_modelRegistryData || !_modelRegistryData.models) return;
    const model = _modelRegistryData.models.find(m => m.id === _selectedModelId) || _modelRegistryData.models[0];
    if (!model) return;

    const isActiveSkripsi = (_selectedModelId === _activeSkripsiModelId);
    const isActivePro = (_selectedModelId === _activeProModelId || (_selectedModelId === 'PRO-65F-OCT23' && ['PRO-65F-OCT23', 'PRO-77F-OCT23'].includes(_activeProModelId)));

    // Update selector pills highlight & active indicator
    _modelRegistryData.models.forEach(m => {
        const btn = document.getElementById(`btn-model-${m.id}`);
        if (btn) {
            if (m.id === _selectedModelId) {
                btn.classList.add('active-model-btn');
            } else {
                btn.classList.remove('active-model-btn');
            }
            if (m.id === _activeSkripsiModelId) {
                btn.style.boxShadow = '0 0 0 2px rgba(59, 130, 246, 0.8)';
            } else if (m.id === _activeProModelId || (m.id === 'PRO-65F-OCT23' && ['PRO-65F-OCT23', 'PRO-77F-OCT23'].includes(_activeProModelId))) {
                btn.style.boxShadow = '0 0 0 2px rgba(245, 158, 11, 0.8)';
            } else {
                btn.style.boxShadow = '';
            }
        }
        // Update live pill subtitle
        const pillSub = document.getElementById(`pill-sub-${m.id}`);
        if (pillSub) {
            pillSub.innerText = `${m.total_trades} Trade • Saldo $${Number(m.current_balance).toFixed(2)}`;
        }
    });

    // Badges & Headers
    const elBadge = document.getElementById('model-profile-badge');
    const elId = document.getElementById('model-profile-id');
    const elGen = document.getElementById('model-profile-gen');
    const elTitle = document.getElementById('model-profile-title');
    const elDesc = document.getElementById('model-profile-desc');
    const elTpsl = document.getElementById('model-profile-tpsl');
    const elParams = document.getElementById('model-profile-params');

    if (elBadge) {
        if (isActiveSkripsi && isActivePro) {
            elBadge.innerText = '⚡ AKTIF DI SKRIPSI & PRO';
            elBadge.className = 'px-2.5 py-0.5 rounded text-[10px] font-extrabold bg-emerald-500/20 text-emerald-400 border border-emerald-500/40 animate-pulse';
        } else if (isActiveSkripsi) {
            elBadge.innerText = '🎓 SEDANG AKTIF DI SKRIPSI';
            elBadge.className = 'px-2.5 py-0.5 rounded text-[10px] font-extrabold bg-blue-500/20 text-blue-400 border border-blue-500/30';
        } else if (isActivePro) {
            elBadge.innerText = '🏆 SEDANG AKTIF DI PRO';
            elBadge.className = 'px-2.5 py-0.5 rounded text-[10px] font-extrabold bg-amber-500/20 text-amber-400 border border-amber-500/30';
        } else {
            elBadge.innerText = model.badge || 'PROFIL TERSEDIA';
            elBadge.className = `px-2.5 py-0.5 rounded text-[10px] font-extrabold ${model.badge_color === 'emerald' ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30' : (model.badge_color === 'blue' ? 'bg-blue-500/20 text-blue-400 border border-blue-500/30' : (model.badge_color === 'amber' ? 'bg-amber-500/20 text-amber-400 border border-amber-500/30' : 'bg-purple-500/20 text-purple-400 border border-purple-500/30'))}`;
        }
    }
    if (elId) elId.innerText = model.id;
    if (elGen) elGen.innerText = `• ${model.generation} (${model.role})`;
    if (elTitle) elTitle.innerText = model.name;
    if (elDesc) elDesc.innerText = model.description;
    if (elTpsl) {
        if (model.tp_sl_label) {
            elTpsl.innerText = `${model.tp_sl_label} (~+$${Number(model.tp_dollars || 24.0).toFixed(2)} / -$${Number(model.sl_dollars || 12.0).toFixed(2)})`;
        } else {
            elTpsl.innerText = `TP: $${Number(model.tp_dollars || 8.5).toFixed(2)} • SL: $${Number(model.sl_dollars || 6.5).toFixed(2)}`;
        }
    }
    if (elParams) elParams.innerText = `${model.features_count || 65} Fitur • ${model.horizon_bars || 5} Bar H`;

    // Dual-Engine Activation Buttons & Active Indicators
    const wrapperSkripsi = document.getElementById('wrapper-active-skripsi');
    const wrapperPro = document.getElementById('wrapper-active-pro');
    const badgeSkripsi = document.getElementById('badge-active-skripsi');
    const badgePro = document.getElementById('badge-active-pro');
    const btnSkripsi = document.getElementById('btn-activate-skripsi');
    const btnPro = document.getElementById('btn-activate-pro');

    if (wrapperSkripsi) {
        wrapperSkripsi.style.display = isActiveSkripsi ? 'inline-flex' : 'none';
    }
    if (badgeSkripsi) {
        badgeSkripsi.style.display = isActiveSkripsi ? 'inline-flex' : 'none';
    }
    if (btnSkripsi) {
        btnSkripsi.style.display = isActiveSkripsi ? 'none' : 'inline-flex';
    }

    if (wrapperPro) {
        wrapperPro.style.display = isActivePro ? 'inline-flex' : 'none';
    }
    if (badgePro) {
        badgePro.style.display = isActivePro ? 'inline-flex' : 'none';
    }
    if (btnPro) {
        btnPro.style.display = isActivePro ? 'none' : 'inline-flex';
    }

    // 6 Financial Metrics
    const elBal = document.getElementById('model-stat-balance');
    const elIdr = document.getElementById('model-stat-idr');
    const elPnl = document.getElementById('model-stat-pnl');
    const elRoi = document.getElementById('model-stat-roi');
    const elWr = document.getElementById('model-stat-wr');
    const elWl = document.getElementById('model-stat-wl-count');
    const elRatio = document.getElementById('model-stat-ratio');
    const elOosPnl = document.getElementById('model-stat-oos-pnl');
    const elOosDet = document.getElementById('model-stat-oos-detail');
    const elWhipTitle = document.getElementById('model-stat-whipsaw-title');

    const curBal = Number(model.current_balance !== undefined ? model.current_balance : 500.0);
    const initBal = Number(model.starting_balance !== undefined ? model.starting_balance : 500.0);
    const pnl = Number(model.net_pnl_usd !== undefined ? model.net_pnl_usd : 0.0);
    const wr = Number(model.win_rate !== undefined ? model.win_rate : 0.0);
    const wins = Number(model.wins !== undefined ? model.wins : 0);
    const losses = Number(model.losses !== undefined ? model.losses : 0);
    const beps = Number(model.beps !== undefined ? model.beps : 0);

    if (elBal) elBal.innerText = `$${curBal.toFixed(2)}`;
    if (elIdr) elIdr.innerText = `Rp ${Number(model.net_pnl_idr || (pnl * 16200)).toLocaleString('id-ID')}`;
    if (elPnl) {
        elPnl.innerText = `${pnl >= 0 ? '+' : ''}$${pnl.toFixed(2)}`;
        elPnl.className = `text-lg font-bold font-mono ${pnl >= 0 ? 'text-emerald-400' : 'text-rose-500'} mt-0.5 block`;
    }
    if (elRoi) {
        const roi = initBal > 0 ? ((pnl / initBal) * 100).toFixed(2) : '0.00';
        elRoi.innerText = `${roi >= 0 ? '+' : ''}${roi}% ROI`;
        elRoi.className = `text-[10px] ${roi >= 0 ? 'text-emerald-500 font-bold' : 'text-rose-500 font-bold'}`;
    }
    if (elWr) elWr.innerText = `${wr.toFixed(1)}%`;
    if (elWl) {
        if (beps > 0) {
            elWl.innerText = `${wins}W / ${beps}B / ${losses}L`;
        } else {
            elWl.innerText = `${wins} Win / ${losses} Loss`;
        }
    }
    if (elRatio) {
        const ratio = Number(model.loss_win_ratio !== undefined ? model.loss_win_ratio : (wins > 0 ? (losses / wins) : 0.0));
        elRatio.innerText = `${ratio.toFixed(2)}x`;
        elRatio.className = `text-lg font-bold font-mono ${ratio <= 0.50 ? 'text-emerald-400' : 'text-rose-400'} mt-0.5 block`;
    }
    if (elOosPnl) {
        const oosPnl = Number(model.oos_pnl_usd || 0.0);
        elOosPnl.innerText = `${oosPnl >= 0 ? '+' : ''}$${oosPnl.toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2})}`;
    }
    if (elOosDet) elOosDet.innerText = `${model.oos_5k_trades || 0} Trade • ${model.oos_win_rate || 0}% WR`;
    if (elWhipTitle) elWhipTitle.innerText = (model.whipsaw_status || 'Stabil').split('(')[0].trim();
}

async function loadModelTrades(modelId) {
    try {
        const resp = await fetch(`/api/models/trades/${modelId}`);
        if (!resp.ok) throw new Error('HTTP ' + resp.status);
        _currentModelTrades = await resp.json();
        
        // Update subtab count badge
        const countBadge = document.getElementById('subtab-count-history');
        if (countBadge) countBadge.innerText = _currentModelTrades.length;

        renderModelTradesTable();
    } catch (e) {
        console.error('Error loadModelTrades:', e);
    }
}

function switchModelSubTab(subTabId) {
    _currentModelSubTab = subTabId;
    
    // Toggle active buttons
    const btnHist = document.getElementById('btn-subtab-history');
    const btnMat = document.getElementById('btn-subtab-matrix');
    const contentHist = document.getElementById('model-subtab-content-history');
    const contentMat = document.getElementById('model-subtab-content-matrix');

    if (subTabId === 'history') {
        if (btnHist) btnHist.classList.add('active');
        if (btnMat) btnMat.classList.remove('active');
        if (contentHist) contentHist.classList.remove('hidden');
        if (contentMat) contentMat.classList.add('hidden');
    } else {
        if (btnHist) btnHist.classList.remove('active');
        if (btnMat) btnMat.classList.add('active');
        if (contentHist) contentHist.classList.add('hidden');
        if (contentMat) contentMat.classList.remove('hidden');
        renderComparativeMatrix();
    }
}

function renderModelTradesTable() {
    const tbody = document.getElementById('model-trades-tbody');
    if (!tbody) return;

    if (_currentModelTrades.length === 0) {
        tbody.innerHTML = `
        <tr>
            <td colspan="10" class="text-center py-12 px-4">
                <div class="flex flex-col items-center justify-center gap-3">
                    <div class="w-12 h-12 rounded-2xl bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 flex items-center justify-center text-2xl font-bold">👑</div>
                    <div class="font-bold text-sm text-[var(--text-primary)]">Model Baru Bersih — Belum Memiliki Histori Transaksi Riil Live</div>
                    <p class="text-xs text-[var(--text-secondary)] max-w-lg leading-relaxed text-center">
                        Saldo Akun: <span class="font-mono font-bold text-emerald-400">$500.00 USD</span> (Modal Bersih Awal, 0 WIN / 0 LOSS). Transaksi live akan otomatis tercatat di sini begitu model diaktifkan dan bot MT5 mengeksekusi sinyal di market.
                    </p>
                    <span class="badge-pill bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 text-[10px] font-bold px-3 py-1 mt-1">
                        Audit OOS 5.000 Candle: 891 Trade • 69.2% Win Rate • +$3,151.65 USD
                    </span>
                </div>
            </td>
        </tr>`;
        return;
    }

    const query = (document.getElementById('model-trade-search')?.value || '').toLowerCase();
    const statusFilter = document.getElementById('model-trade-status-filter')?.value || 'ALL';

    const filtered = _currentModelTrades.filter(t => {
        const matchQuery = !query || 
            String(t.ticket || '').toLowerCase().includes(query) ||
            String(t.time || t.time_close || '').toLowerCase().includes(query) ||
            String(t.type || '').toLowerCase().includes(query) ||
            String(t.result || '').toLowerCase().includes(query);
        
        const res = (t.result || '').toUpperCase();
        const matchStatus = statusFilter === 'ALL' || res === statusFilter;
        return matchQuery && matchStatus;
    });

    if (filtered.length === 0) {
        tbody.innerHTML = `<tr><td colspan="10" class="text-center py-6 text-xs text-[var(--text-muted)]">Tidak ada data transaksi yang cocok dengan filter pencarian.</td></tr>`;
        return;
    }

    tbody.innerHTML = filtered.map(t => {
        const pnl = Number(t.profit !== undefined ? t.profit : (t.pnl !== undefined ? t.pnl : 0));
        const res = (t.result || (pnl > 0 ? 'WIN' : (pnl < 0 ? 'LOSS' : 'BEP'))).toUpperCase();
        const resClass = res === 'WIN' ? 'badge-win' : (res === 'LOSS' ? 'badge-loss' : 'badge-bep');
        const typeClass = (t.type || '').toUpperCase() === 'BUY' ? 'bg-blue-500/10 text-blue-400' : 'bg-red-500/10 text-red-400';
        const entry = Number(t.entry || t.open_price || t.entry_price || 0);
        const sl = Number(t.sl || t.stop_loss || 0);
        const tp = Number(t.tp || t.take_profit || 0);
        const bal = Number(t.balance || 0);

        return `
        <tr class="hover:bg-[var(--card-subtle-bg)] transition-colors">
            <td class="p-3 font-mono text-[11px] text-[var(--text-primary)] font-bold">#${t.ticket || t.trade_no || '-'}</td>
            <td class="p-3 text-[11px] text-[var(--text-secondary)] whitespace-nowrap">${t.time || t.time_close || t.time_open || '-'}</td>
            <td class="p-3"><span class="badge-pill ${typeClass} font-bold text-[10px] px-2 py-0.5">${t.type || 'BUY'}</span></td>
            <td class="p-3 font-mono text-[11px]">${(Number(t.lot || 0.01)).toFixed(2)}</td>
            <td class="p-3 font-mono text-[11px]">$${entry > 0 ? entry.toFixed(2) : '-'}</td>
            <td class="p-3 font-mono text-[11px] text-rose-400">$${sl > 0 ? sl.toFixed(2) : '-'}</td>
            <td class="p-3 font-mono text-[11px] text-emerald-400">$${tp > 0 ? tp.toFixed(2) : '-'}</td>
            <td class="p-3 font-mono font-bold text-[11px] ${pnl >= 0 ? 'text-emerald-400' : 'text-rose-500'}">${pnl >= 0 ? '+' : ''}$${pnl.toFixed(2)}</td>
            <td class="p-3 font-mono font-bold text-[11px] text-[var(--text-primary)]">$${bal > 0 ? bal.toFixed(2) : '-'}</td>
            <td class="p-3"><span class="badge-pill ${resClass} font-bold text-[10px] px-2 py-0.5">${res}</span></td>
        </tr>`;
    }).join('');
}

function filterModelTradesTable() {
    renderModelTradesTable();
}

function renderComparativeMatrix() {
    const tbody = document.getElementById('model-matrix-tbody');
    if (!tbody || !_modelRegistryData || !_modelRegistryData.comparative_matrix) return;

    let items = _modelRegistryData.comparative_matrix;

    if (_currentMatrixFilter === 'saved') {
        items = items.filter(r => r.is_saved);
    } else if (_currentMatrixFilter === 'different') {
        items = items.filter(r => r.is_different);
    } else if (_currentMatrixFilter === 'loss_v4') {
        items = items.filter(r => r.orig_res === 'LOSS');
    }

    tbody.innerHTML = items.map(r => {
        const v4ResClass = r.orig_res === 'WIN' ? 'badge-win' : 'badge-loss';
        const isV7Win = r.v7_res === 'WIN';
        const isV7Standby = r.v7_sig === 'STANDBY';
        
        let impactBadge = '';
        if (r.is_saved && isV7Win) {
            impactBadge = `<span class="badge-pill bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 font-bold text-[10px] px-2 py-0.5">🎯 FLIP LOSS ➔ WIN (+$8.15)</span>`;
        } else if (r.is_saved && isV7Standby) {
            impactBadge = `<span class="badge-pill bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 font-bold text-[10px] px-2 py-0.5">🛡️ HINDARI LOSS (Hemat $6.50)</span>`;
        } else if (isV7Win) {
            impactBadge = `<span class="badge-pill bg-emerald-500/10 text-emerald-400 font-semibold text-[10px] px-2 py-0.5">✅ Selaras Menang (+$8.15)</span>`;
        } else {
            impactBadge = `<span class="badge-pill bg-rose-500/10 text-rose-400 font-semibold text-[10px] px-2 py-0.5">⚠️ Terkena SL (-$6.50)</span>`;
        }

        const v5Text = r.v5_decision || '';
        const v6Text = r.v6_decision || '';
        const v5Class = v5Text.includes('WIN') ? 'text-emerald-400' : (v5Text.includes('LOSS') ? 'text-rose-400' : 'text-[var(--text-muted)]');
        const v6Class = v6Text.includes('WIN') ? 'text-emerald-400' : (v6Text.includes('LOSS') ? 'text-rose-400' : 'text-[var(--text-muted)]');
        const v7Class = isV7Win ? 'text-emerald-400 font-extrabold' : (isV7Standby ? 'text-amber-400 font-bold' : 'text-rose-400 font-bold');

        return `
        <tr class="hover:bg-[var(--card-subtle-bg)] transition-colors ${r.is_saved ? 'bg-emerald-500/[0.03]' : ''}">
            <td class="p-3 font-mono font-bold text-[11px] text-[var(--text-primary)]">#${r.trade_no}</td>
            <td class="p-3 text-[11px] text-[var(--text-secondary)] whitespace-nowrap">${r.time}</td>
            <td class="p-3">
                <div class="flex items-center gap-1.5">
                    <span class="font-bold text-[11px]">${r.orig_type}</span>
                    <span class="badge-pill ${v4ResClass} text-[9px] px-1.5 py-0.2">${r.orig_res}</span>
                </div>
            </td>
            <td class="p-3 font-mono text-[11px] ${v5Class}">${r.v5_decision}</td>
            <td class="p-3 font-mono text-[11px] ${v6Class}">${r.v6_decision}</td>
            <td class="p-3 font-mono text-[11px] ${v7Class}">
                <div class="flex items-center gap-1">
                    <span>${r.v7_decision}</span>
                    ${isV7Win ? '⭐' : ''}
                </div>
            </td>
            <td class="p-3 font-mono text-[10px] text-[var(--text-secondary)]">
                <span class="text-blue-400">${r.v7_prob_buy}% B</span> / 
                <span class="text-rose-400">${r.v7_prob_sell}% S</span> / 
                <span class="text-[var(--text-muted)]">${r.v7_prob_noise}% N</span>
            </td>
            <td class="p-3 whitespace-nowrap">${impactBadge}</td>
        </tr>`;
    }).join('');
}

function filterCompMatrix(filterType) {
    _currentMatrixFilter = filterType;
    
    // Update active button state
    ['all', 'saved', 'different', 'loss_v4'].forEach(ft => {
        const btn = document.getElementById(`filter-matrix-${ft}`);
        if (btn) {
            if (ft === filterType) {
                btn.classList.add('active-matrix-filter');
            } else {
                btn.classList.remove('active-matrix-filter');
            }
        }
    });

    renderComparativeMatrix();
}

// Model Registry global window exports
window.fetchModelRegistryData = fetchModelRegistryData;
window.selectModelProfile = selectModelProfile;
window.activateModelForEngine = activateModelForEngine;
window.activateSelectedModel = activateModelForEngine;
window.deactivateEngine = deactivateEngine;
window.switchModelSubTab = switchModelSubTab;
window.filterModelTradesTable = filterModelTradesTable;
window.filterCompMatrix = filterCompMatrix;



