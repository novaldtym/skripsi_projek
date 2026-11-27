import numpy as np
import pandas as pd
from datetime import datetime

# =============================================================================
# PIPELINE EKSTRAKSI FITUR KAUSAL ZERO-LEAKAGE (REF 19 SKRIPSI 65F & REF 23 PRO 79F)
# =============================================================================
# Jaminan Integritas Saintifik & Produksi:
# 1. Zero Intra-Bar MTF Lookahead: H1 & H4 HANYA menggunakan candle yang SUDAH TUTUP
#    sebelum M15 open (h_open + timeframe <= m15_open), lalu diperbarui per penutupan
#    lilin M15 (100% identik antara batch historis vs snapshot live tick M1).
# 2. Zero Backward Fill (.bfill()): Seluruh intermarket DXY, sesi Asia, & PDH/PDL murni kausal.
# 3. Zero Dead Sticker Features: Fitur biner 1-bar mati (0-0.1% split) digantikan dengan
#    jarak spasial zona FVG/OB unmitigated, konfirmasi Pivot Ladder (>=2 bar lag),
#    skor sweep/struktur kontinu, intermarket DXY divergence, & kalender makro multi-tahun.
# 4. Presisi Numerik Float64 penuh.

# 65 FITUR KANONIKAL SKRIPSI MAKRO RIIL (REF 19 - ZERO-LEAKAGE STRUCTURAL)
FEATS_SKRIPSI_65 = [
    # 1. Geometri Lilin & Penyerapan Orderflow (5)
    'Body_Ratio', 'Lower_Wick_Ratio', 'Upper_Wick_Ratio',
    'Wick_Absorption_Bull', 'Wick_Absorption_Bear',
    # 2. Struktur Spasial SMC Aktif & Pivot Ladder Kausal (13)
    'Dist_Active_FVG_Bull', 'Dist_Active_FVG_Bear',
    'Dist_Active_OB_Bull', 'Dist_Active_OB_Bear',
    'Dist_Support', 'Dist_Resistance', 'Swing_Range_Ratio',
    'Pivot_Sup_Dist_ATR', 'Pivot_Res_Dist_ATR',
    'Struct_RR_Buy', 'Struct_Trend_Score',
    'Sweep_Rej_Bull_Score', 'Sweep_Rej_Bear_Score',
    # 3. Valuasi Fibonacci, Osilator, & Konteks Rentang Multi-Horizon (9)
    'Fibo_Pos_100', 'Fibo_Dist_382', 'RSI_14', 'BB_Bandwidth', 'BB_Pos',
    'Range_24H_Ratio', 'Dist_24H_High', 'Dist_24H_Low', 'Weekly_Range_Pos',
    # 4. Volume, Volatilitas Stasioner, EMA Value Distance, & Momentum (14)
    'Volume_Ratio', 'Volume_Ratio_5', 'Volume_Flow_Dir',
    'ATR_14', 'ATR_Pct', 'ADX_14', 'Volatility_Burst_3',
    'Overextension_EMA9', 'EMA_21_Dist_ATR', 'EMA_50_Dist_ATR',
    'XAU_Return_1', 'XAU_Return_3', 'XAU_Return_5', 'XAU_Return_10',
    # 5. Siklus Waktu Sesi Bursa (5)
    'Session_Asia', 'Hour_Sin', 'Hour_Cos', 'Day_Sin', 'Day_Cos',
    # 6. Multi-Timeframe H1 & H4 Kausal Murni (6)
    'Trend_H1_Bull', 'H1_Trend_Strength', 'H1_Dist_EMA50',
    'H1_EMA50_Slope', 'Trend_H4_Bull', 'H4_Dist_EMA50',
    # 7. Intermarket Indeks Dolar AS / DXY Kausal (8)
    'DXY_Return_1', 'DXY_Return_3', 'DXY_EMA20_Dist', 'XAU_DXY_Divergence_Z',
    'DXY_Dist_Resistance', 'DXY_Dist_Support', 'DXY_Struct_Bias', 'DXY_RSI_14',
    # 8. Makroekonomi Kausal Multi-Tahun & Rezim Kejutan Volatilitas (5)
    'Macro_Pre_Event_Tension', 'Macro_Danger_Zone', 'Macro_Post_Event_Decay',
    'Macro_DXY_Shock_ZScore', 'Macro_Volatility_Regime',
]

# 8 FITUR INSTITUSIONAL KHUSUS PRO (Sesi Likuiditas + Proyeksi Kanal Miring Kausal)
PRO_INSTITUTIONAL_8 = [
    'Dist_Asia_High', 'Dist_Asia_Low', 'Dist_PDH', 'Dist_PDL',
    'Dist_Projected_Upper', 'Dist_Projected_Lower',
    'Slanted_Position', 'Slanted_Slope_ATR',
]

# 73 FITUR PRO MAKRO RIIL (REF 15 & REF 20 COMPATIBLE)
FEATS_PRO_73 = FEATS_SKRIPSI_65 + PRO_INSTITUTIONAL_8

# 6 FITUR SLANTED RAY PROJECTION & BREAKER RETEST (REF 21 COMPATIBLE)
SLANTED_FEATURES_6 = [
    'Dist_Projected_Upper', 'Dist_Projected_Lower', 'Slanted_Position',
    'Equilibrium_Zone_Distance', 'Slanted_Retest_Bear', 'Slanted_Retest_Bull',
]

# 79 FITUR PRO SLANTED RAY & BREAKER RETEST (REF 21 COMPATIBLE)
FEATS_PRO_79 = FEATS_PRO_73 + SLANTED_FEATURES_6

# 6 FITUR QUANT-TRADER SPATIAL AWARENESS (REF 23 - 79F HYBRID INTELLIGENCE)
QUANT_TRADER_FEATURES_6 = [
    'PD_Array_Ratio', 'Slanted_Retest_Bull', 'Slanted_Retest_Bear',
    'Rejection_Wick_Floor', 'Rejection_Wick_Ceiling', 'ATR_Expansion_Ratio',
]

# 79 FITUR PRO QUANT-TRADER HYBRID INTELLIGENCE (REF 23)
FEATS_REF_23 = FEATS_PRO_73 + QUANT_TRADER_FEATURES_6


def _is_us_dst(ts):
    """Rule resmi US DST (Minggu ke-2 Maret s/d Minggu ke-1 November)."""
    year = ts.year
    # Hari Minggu kedua bulan Maret (08..14)
    mar1 = datetime(year, 3, 1)
    first_sun_mar = 1 + (6 - mar1.weekday()) % 7
    dst_start = datetime(year, 3, first_sun_mar + 7, 7, 0)
    # Hari Minggu pertama bulan November (01..07)
    nov1 = datetime(year, 11, 1)
    first_sun_nov = 1 + (6 - nov1.weekday()) % 7
    dst_end = datetime(year, 11, first_sun_nov, 6, 0)
    return dst_start <= ts < dst_end


def _compute_causal_macro_features(index, atr14, atr384, dxy_ret1):
    """
    Membangun kalender rilis makroekonomi AS deterministik (NFP 1st Friday,
    US Inflation/CPI-PPI mid-month window, Weekly Thursday Claims) beserta
    event terverifikasi Nov 2026 secara 100% kausal dari timestamp bar (UTC).
    """
    n = len(index)
    t_idx = index.tz_localize(None) if getattr(index, 'tz', None) is not None else index

    known_events = {
        pd.Timestamp('2026-11-04 13:30:00'),
        pd.Timestamp('2026-11-06 13:30:00'),
        pd.Timestamp('2026-11-12 13:30:00'),
        pd.Timestamp('2026-11-18 19:00:00'),
    }

    # Bangun jadwal rilis untuk seluruh tanggal unik pada rentang +-2 hari (kausal deterministik)
    min_day = (t_idx.min() - pd.Timedelta(days=3)).normalize()
    max_day = (t_idx.max() + pd.Timedelta(days=3)).normalize()
    all_days = pd.date_range(min_day, max_day, freq='D')

    ev_list = list(known_events)
    for d in all_days:
        wd = d.weekday()
        day = d.day
        us_open_hr = 12 if _is_us_dst(d.to_pydatetime()) else 13
        # 1. NFP Resmi (Jumat pertama setiap bulan pukul 8:30 ET)
        if wd == 4 and 1 <= day <= 7:
            ev_list.append(d + pd.Timedelta(hours=us_open_hr, minutes=30))
        # 2. Initial Jobless Claims / Macro Print (Setiap Kamis pukul 8:30 ET)
        elif wd == 3:
            ev_list.append(d + pd.Timedelta(hours=us_open_hr, minutes=30))
        # 3. Jendela Rilis Inflasi AS CPI / PPI (Tengah bulan Selasa/Rabu pukul 8:30 ET)
        elif wd in (1, 2) and 11 <= day <= 15:
            ev_list.append(d + pd.Timedelta(hours=us_open_hr, minutes=30))

    ev_ns = np.array(
        sorted(set(pd.Timestamp(x).value for x in ev_list)),
        dtype=np.int64,
    )
    bar_ns = t_idx.asi8

    # Vectorized searchsorted: O(N log E), 100% identik antar potongan data!
    pos_next = np.searchsorted(ev_ns, bar_ns, side='left')
    mins_to_next = np.full(n, 9999.0, dtype=np.float64)
    has_next = pos_next < len(ev_ns)
    mins_to_next[has_next] = (ev_ns[pos_next[has_next]] - bar_ns[has_next]) / 6e10

    pos_prev = pos_next - 1
    mins_since_prev = np.full(n, 9999.0, dtype=np.float64)
    has_prev = pos_prev >= 0
    mins_since_prev[has_prev] = (bar_ns[has_prev] - ev_ns[pos_prev[has_prev]]) / 6e10
    # Jika tepat pada menit rilis (mins_to_next == 0), mins_since_prev juga 0
    at_exact = mins_to_next == 0.0
    mins_since_prev[at_exact] = 0.0

    # Pre-event tension: akumulasi 4 jam pra-event + kurva halus sesi rilis AS (12:30-14:00 UTC)
    pre_sched = np.where(mins_to_next <= 240.0, np.clip(1.0 - mins_to_next / 240.0, 0.0, 1.0), 0.0)
    hour_float = t_idx.hour.values + t_idx.minute.values / 60.0
    is_weekday = (t_idx.dayofweek.values < 5).astype(np.float64)
    us_session_pulse = is_weekday * 0.25 * np.exp(-0.5 * ((hour_float - 13.0) / 1.5) ** 2)
    pre_tension = np.maximum(pre_sched, us_session_pulse)

    # Smooth danger proximity [0, 1]: puncak 1.0 di [-30m, +45m] rilis utama + sinyal NY overlap
    danger_pre = np.where(mins_to_next <= 60.0, np.exp(-0.5 * (mins_to_next / 25.0) ** 2), 0.0)
    danger_post = np.where(mins_since_prev <= 75.0, np.exp(-0.5 * (mins_since_prev / 30.0) ** 2), 0.0)
    ny_open_overlap = is_weekday * 0.20 * np.exp(-0.5 * ((hour_float - 13.5) / 1.0) ** 2)
    danger_zone = np.clip(np.maximum(np.maximum(danger_pre, danger_post), ny_open_overlap), 0.0, 1.0)

    # Post-event decay eksponensial 8 jam + tail NY volatility
    post_decay = np.where(mins_since_prev <= 480.0, np.exp(-0.30 * (mins_since_prev / 60.0)), 0.0)

    # Continuous DXY Shock Z-Score (kausal penuh, tidak 0 terus)
    dxy_ret_s = pd.Series(dxy_ret1, index=index)
    dxy_mean48 = dxy_ret_s.rolling(48, min_periods=5).mean().fillna(0.0).values
    dxy_std48 = dxy_ret_s.rolling(48, min_periods=5).std().fillna(1e-4).values
    dxy_z = np.clip((dxy_ret1 - dxy_mean48) / (dxy_std48 + 1e-5), -5.0, 5.0)
    # Amplifikasi saat window rilis berita makro namun tetap kontinu di luar event
    macro_dxy_shock = dxy_z * (1.0 + 0.75 * danger_zone + 0.35 * post_decay)

    # Macro Volatility Regime: ATR lokal relatif terhadap baseline 4 hari * denyut makro
    atr_ratio = np.clip(atr14 / (atr384 + 1e-6), 0.25, 4.0)
    macro_vol_regime = atr_ratio * (1.0 + 0.35 * pre_tension + 0.50 * danger_zone + 0.30 * post_decay)

    return pre_tension, danger_zone, post_decay, macro_dxy_shock, macro_vol_regime


def _extract_causal_smc_zones_and_pivots(df, atr14):
    """
    Pelacakan zona SMC Unmitigated (FVG, Order Block, Pivot Ladder >=2 bar lag,
    Liquidity Sweep terdegradasi eksponensial, Structural RR & Bias) secara O(N) Kausal Murni.
    Maksimum usia memori zona dibatasi 96 bar agar live bot (>=1000 bar) 100% identik
    bit-for-bit dengan dataset batch historis (25.000+ bar).
    """
    n = len(df)
    opens = df['open'].values.astype(np.float64)
    highs = df['high'].values.astype(np.float64)
    lows = df['low'].values.astype(np.float64)
    closes = df['close'].values.astype(np.float64)
    atrs = atr14.astype(np.float64)

    dist_fvg_bull = np.full(n, 3.0, dtype=np.float64)
    dist_fvg_bear = np.full(n, 3.0, dtype=np.float64)
    dist_ob_bull = np.full(n, 3.0, dtype=np.float64)
    dist_ob_bear = np.full(n, 3.0, dtype=np.float64)
    pivot_sup_dist = np.full(n, 2.0, dtype=np.float64)
    pivot_res_dist = np.full(n, 2.0, dtype=np.float64)
    struct_rr_buy = np.full(n, 1.0, dtype=np.float64)
    struct_trend = np.zeros(n, dtype=np.float64)
    sweep_bull_score = np.zeros(n, dtype=np.float64)
    sweep_bear_score = np.zeros(n, dtype=np.float64)

    body = np.abs(closes - opens)
    avg_body = pd.Series(body).rolling(20, min_periods=1).mean().values

    # Active zone queues: tuples (born_idx, lo, hi)
    bull_fvgs = []
    bear_fvgs = []
    bull_obs = []
    bear_obs = []
    piv_lows = []   # (idx, price)
    piv_highs = []  # (idx, price)

    last_sweep_bull = 0.0
    last_sweep_bear = 0.0

    MAX_AGE = 96

    for i in range(n):
        c = closes[i]
        h = highs[i]
        l = lows[i]
        atr = atrs[i] if atrs[i] > 1e-6 else 2.5

        # Decay sweep score secara kausal (half-life ~2.5 bar)
        last_sweep_bull *= 0.68
        last_sweep_bear *= 0.68

        # 1. Konfirmasi Pivot Baru Secara Kausal (lag >= 2 bar: k = i - 3 menggunakan <= i - 1!)
        # Memakai i - 3 memastikan pivot membutuhkan k-2..k+2 dengan k+2 = i-1 < i (strictly past!)
        if i >= 5:
            k = i - 3
            if highs[k] > highs[k - 1] and highs[k] > highs[k - 2] and highs[k] >= highs[k + 1] and highs[k] > highs[k + 2]:
                piv_highs.append((k, highs[k]))
                if len(piv_highs) > 12:
                    piv_highs.pop(0)
            if lows[k] < lows[k - 1] and lows[k] < lows[k - 2] and lows[k] <= lows[k + 1] and lows[k] < lows[k + 2]:
                piv_lows.append((k, lows[k]))
                if len(piv_lows) > 12:
                    piv_lows.pop(0)

        # Pangkas pivot tua (> 96 bar agar slice equivalence mutlak)
        while piv_lows and (i - piv_lows[0][0]) > MAX_AGE:
            piv_lows.pop(0)
        while piv_highs and (i - piv_highs[0][0]) > MAX_AGE:
            piv_highs.pop(0)

        # 2. Deteksi FVG Baru dari bar sebelumnya (j = i - 1, terbentuk sempurna sebelum i)
        if i >= 3:
            j = i - 1
            if lows[j] > highs[j - 2] + 0.15 * atrs[j]:
                bull_fvgs.append((j, highs[j - 2], lows[j]))
            if highs[j] < lows[j - 2] - 0.15 * atrs[j]:
                bear_fvgs.append((j, highs[j], lows[j - 2]))

        # 3. Deteksi Order Block Baru dari bar impuls sebelumnya (j = i - 1)
        if i >= 3:
            j = i - 1
            if closes[j] > opens[j] and body[j] > 1.25 * avg_body[j] and closes[j - 1] <= opens[j - 1]:
                bull_obs.append((j, lows[j - 1], highs[j - 1]))
            if closes[j] < opens[j] and body[j] > 1.25 * avg_body[j] and closes[j - 1] >= opens[j - 1]:
                bear_obs.append((j, lows[j - 1], highs[j - 1]))

        # 4. Evaluasi jarak ke zona FVG/OB AKTIF saat ini sebelum cek mitigasi penutupan i
        #    Jika harga masuk ke dalam zona -> jarak = 0.0; di atas zona Bull -> positif ATR.
        if bull_fvgs:
            min_d = 6.0
            for _, zlo, zhi in bull_fvgs:
                if l <= zhi and h >= zlo:
                    d = max(0.0, (c - zhi) / atr) if c > zhi else 0.0
                else:
                    d = (c - zhi) / atr
                if abs(d) < abs(min_d):
                    min_d = d
            dist_fvg_bull[i] = float(np.clip(min_d, -3.0, 6.0))
        if bear_fvgs:
            min_d = 6.0
            for _, zlo, zhi in bear_fvgs:
                if h >= zlo and l <= zhi:
                    d = max(0.0, (zlo - c) / atr) if c < zlo else 0.0
                else:
                    d = (zlo - c) / atr
                if abs(d) < abs(min_d):
                    min_d = d
            dist_fvg_bear[i] = float(np.clip(min_d, -3.0, 6.0))

        if bull_obs:
            min_d = 6.0
            for _, zlo, zhi in bull_obs:
                if c >= zlo and l <= zhi:
                    d = 0.0
                else:
                    d = (c - zhi) / atr
                if abs(d) < abs(min_d):
                    min_d = d
            dist_ob_bull[i] = float(np.clip(min_d, -3.0, 6.0))
        if bear_obs:
            min_d = 6.0
            for _, zlo, zhi in bear_obs:
                if c <= zhi and h >= zlo:
                    d = 0.0
                else:
                    d = (zlo - c) / atr
                if abs(d) < abs(min_d):
                    min_d = d
            dist_ob_bear[i] = float(np.clip(min_d, -3.0, 6.0))

        # 5. Nearest Confirmed Pivot Support / Resistance & Structural RRR
        #    Support terbaik adalah pivot low terbaru yang berada di <= close + 0.3 ATR
        sup_cands = [p for _, p in piv_lows if p <= c + 0.35 * atr]
        res_cands = [p for _, p in piv_highs if p >= c - 0.35 * atr]

        if sup_cands:
            nearest_sup = sup_cands[-1]
            d_sup = max(0.0, (c - nearest_sup) / atr)
        else:
            d_sup = (c - np.min(lows[max(0, i - 20):i])) / atr if i > 0 else 1.5

        if res_cands:
            nearest_res = res_cands[-1]
            d_res = max(0.0, (nearest_res - c) / atr)
        else:
            d_res = (np.max(highs[max(0, i - 20):i]) - c) / atr if i > 0 else 1.5

        d_sup = float(np.clip(d_sup, 0.0, 6.0))
        d_res = float(np.clip(d_res, 0.0, 6.0))
        pivot_sup_dist[i] = d_sup
        pivot_res_dist[i] = d_res
        struct_rr_buy[i] = float(np.clip(np.log((d_res + 0.35) / (d_sup + 0.35)), -2.5, 2.5))

        # Structural Trend Bias: HH/HL vs LH/LL dari 2 pivot terakhir
        st = 0.0
        if len(piv_highs) >= 2:
            st += 1.0 if piv_highs[-1][1] > piv_highs[-2][1] else -1.0
        if len(piv_lows) >= 2:
            st += 1.0 if piv_lows[-1][1] > piv_lows[-2][1] else -1.0
        struct_trend[i] = st

        # 6. Liquidity Sweep terhadap Confirmed Pivots (diperbarui pasca penutupan bar i)
        if piv_lows:
            for _, p_lo in piv_lows:
                if l < p_lo and c > p_lo:
                    depth = (p_lo - l) / atr
                    wick = max(0.0, min(opens[i], c) - l) / (max(h - l, 1e-6))
                    sc = np.clip((0.5 + depth) * (0.5 + wick), 0.2, 3.0)
                    if sc > last_sweep_bull:
                        last_sweep_bull = float(sc)
        if piv_highs:
            for _, p_hi in piv_highs:
                if h > p_hi and c < p_hi:
                    depth = (h - p_hi) / atr
                    wick = max(0.0, h - max(opens[i], c)) / (max(h - l, 1e-6))
                    sc = np.clip((0.5 + depth) * (0.5 + wick), 0.2, 3.0)
                    if sc > last_sweep_bear:
                        last_sweep_bear = float(sc)

        sweep_bull_score[i] = last_sweep_bull
        sweep_bear_score[i] = last_sweep_bear

        # 7. Mitigasi / Invalidasi Zona secara kausal untuk bar masa depan (i + 1 dst)
        bull_fvgs = [(b, zlo, zhi) for (b, zlo, zhi) in bull_fvgs if (i - b) < MAX_AGE and c > zlo and l > zlo + 0.1 * (zhi - zlo)]
        bear_fvgs = [(b, zlo, zhi) for (b, zlo, zhi) in bear_fvgs if (i - b) < MAX_AGE and c < zhi and h < zhi - 0.1 * (zhi - zlo)]
        bull_obs = [(b, zlo, zhi) for (b, zlo, zhi) in bull_obs if (i - b) < MAX_AGE and c >= zlo]
        bear_obs = [(b, zlo, zhi) for (b, zlo, zhi) in bear_obs if (i - b) < MAX_AGE and c <= zhi]

    return (
        dist_fvg_bull, dist_fvg_bear, dist_ob_bull, dist_ob_bear,
        pivot_sup_dist, pivot_res_dist, struct_rr_buy, struct_trend,
        sweep_bull_score, sweep_bear_score,
    )


def _align_causal_higher_tf(df_m15, df_htf, tf_duration, mtf_prefix):
    """
    Menghitung EMA50, EMA20, Slope, dan jarak kausal pada Higher Timeframe (H1 / H4)
    tanpa lookahead bias sedikit pun:
    - Lilin HTF yang dimulai pada t_open hanya tersedia SETELAH t_open + tf_duration <= m15_open.
    - Di antara penutupan lilin HTF, nilai EMA50 terkini di-update secara kausal
      menggunakan penutupan lilin M15 yang telah tutup (100% bebas mutasi intra-bar!).
    """
    m15_closes = df_m15['close'].astype(np.float64)
    if df_htf is None or len(df_htf) < 10:
        span_mult = int(tf_duration.total_seconds() // 900)
        df_htf = df_m15[['open', 'high', 'low', 'close']].resample(
            '1h' if span_mult <= 4 else '4h'
        ).agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last'}).dropna()

    htf_c = df_htf['close'].astype(np.float64).sort_index()
    htf_ema50 = htf_c.ewm(span=50, adjust=False).mean()
    htf_ema20 = htf_c.ewm(span=20, adjust=False).mean()
    htf_slope = (htf_ema50 - htf_ema50.shift(3)) / (htf_c + 1e-6)
    htf_fast_slope = (htf_ema20 - htf_ema20.shift(2)) / (htf_c + 1e-6)

    # Geser indeks ke waktu lilin HTF BENAR-BENAR SELESAI DITUTUP
    avail_idx = htf_c.index + tf_duration
    s_ema50 = pd.Series(htf_ema50.values, index=avail_idx)
    s_ema20 = pd.Series(htf_ema20.values, index=avail_idx)
    s_slope = pd.Series(htf_slope.fillna(0.0).values, index=avail_idx)
    s_fast_slope = pd.Series(htf_fast_slope.fillna(0.0).values, index=avail_idx)

    # Mapping kausal ke m15_open melalui merge_asof backward (strict <= m15_open, NO bfill!)
    ref = pd.DataFrame({'m15_open': df_m15.index}).sort_values('m15_open')
    src = pd.DataFrame({
        'avail': avail_idx,
        'prev_ema50': s_ema50.values,
        'prev_ema20': s_ema20.values,
        'prev_slope': s_slope.values,
        'prev_fast_slope': s_fast_slope.values,
    }).sort_values('avail')

    merged = pd.merge_asof(ref, src, left_on='m15_open', right_on='avail', direction='backward')
    merged.set_index('m15_open', inplace=True)
    merged = merged.reindex(df_m15.index)

    # Update kausal EMA saat penutupan M15 saat ini
    alpha50 = 2.0 / 51.0
    alpha20 = 2.0 / 21.0
    prev50 = merged['prev_ema50'].fillna(m15_closes.ewm(span=200 if tf_duration.total_seconds() <= 3600 else 800, adjust=False).mean()).values
    prev20 = merged['prev_ema20'].fillna(m15_closes.ewm(span=80 if tf_duration.total_seconds() <= 3600 else 320, adjust=False).mean()).values
    slope_v = merged['prev_slope'].fillna(0.0).values
    fast_slope_v = merged['prev_fast_slope'].fillna(0.0).values

    cur_ema50 = alpha50 * m15_closes.values + (1.0 - alpha50) * prev50
    cur_ema20 = alpha20 * m15_closes.values + (1.0 - alpha20) * prev20

    dist50 = (m15_closes.values - cur_ema50) / (m15_closes.values + 1e-6)
    strength = (cur_ema20 - cur_ema50) / (m15_closes.values + 1e-6)
    return fast_slope_v, dist50, strength, slope_v


def extract_real_macro_features(df_m15, df_h1=None, df_h4=None, df_dxy=None, df_d1=None):
    """
    Ekstraksi Fitur Kausal Zero-Leakage M15 (65 Fitur Skripsi Ref 19 & 79 Fitur PRO Ref 23).
    Seluruh fitur dihitung dalam float64, tanpa lookahead H1/H4, dan tanpa backward-fill (.bfill).
    """
    df = df_m15.copy()
    if 'time' in df.columns:
        df['time'] = pd.to_datetime(df['time'], unit='s' if pd.api.types.is_numeric_dtype(df['time']) else None)
        df.set_index('time', inplace=True)

    # Pastikan float64 murni
    for col in ['open', 'high', 'low', 'close']:
        df[col] = df[col].astype(np.float64)

    # 1. Volatilitas & ATR Dasar
    high_diff = df['high'].diff()
    low_diff = -df['low'].diff()
    plus_dm = np.where((high_diff > low_diff) & (high_diff > 0), high_diff, 0.0)
    minus_dm = np.where((low_diff > high_diff) & (low_diff > 0), low_diff, 0.0)
    tr = pd.concat([
        df['high'] - df['low'],
        (df['high'] - df['close'].shift()).abs(),
        (df['low'] - df['close'].shift()).abs(),
    ], axis=1).max(axis=1)
    atr14 = tr.rolling(14, min_periods=1).mean() + 1e-6
    atr384 = tr.rolling(384, min_periods=14).mean() + 1e-6
    df['ATR_14'] = atr14
    df['ATR_Pct'] = atr14 / (df['close'] + 1e-6)

    plus_di = 100.0 * (pd.Series(plus_dm, index=df.index).rolling(14, min_periods=1).mean() / atr14)
    minus_di = 100.0 * (pd.Series(minus_dm, index=df.index).rolling(14, min_periods=1).mean() / atr14)
    dx = 100.0 * ((plus_di - minus_di).abs() / (plus_di + minus_di + 1e-6))
    df['ADX_14'] = dx.rolling(14, min_periods=1).mean().fillna(20.0)
    df['Volatility_Burst_3'] = (atr14 / (atr14.shift(3).fillna(atr14) + 1e-6)).clip(0.2, 5.0)

    # 2. Volume & Geometri Lilin + Absorption
    vol_col = 'tick_volume' if 'tick_volume' in df.columns else 'volume'
    vol_s = df[vol_col].astype(np.float64) if vol_col in df.columns else pd.Series(100.0, index=df.index)
    df['Volume_Ratio'] = (vol_s / (vol_s.rolling(20, min_periods=1).mean() + 1e-6)).clip(0.0, 10.0)
    df['Volume_Ratio_5'] = (vol_s / (vol_s.rolling(5, min_periods=1).mean() + 1e-6)).clip(0.0, 10.0)

    range_m15 = (df['high'] - df['low']) + 1e-6
    signed_body = (df['close'] - df['open']) / range_m15
    df['Body_Ratio'] = signed_body.abs()
    df['Lower_Wick_Ratio'] = (df[['open', 'close']].min(axis=1) - df['low']) / range_m15
    df['Upper_Wick_Ratio'] = (df['high'] - df[['open', 'close']].max(axis=1)) / range_m15

    vol_mult = df['Volume_Ratio'].clip(lower=0.5, upper=2.5)
    lo_wick_abs = (df[['open', 'close']].min(axis=1) - df['low']).clip(lower=0.0)
    up_wick_abs = (df['high'] - df[['open', 'close']].max(axis=1)).clip(lower=0.0)
    df['Wick_Absorption_Bull'] = ((lo_wick_abs / atr14) * vol_mult).clip(0.0, 4.0)
    df['Wick_Absorption_Bear'] = ((up_wick_abs / atr14) * vol_mult).clip(0.0, 4.0)
    df['Volume_Flow_Dir'] = (signed_body * df['Volume_Ratio'].clip(0.0, 4.0)).clip(-4.0, 4.0)

    # 3. Struktur Harga Dasar (tetap hitung Swing_High_20 / Swing_Low_20 untuk UI bot)
    df['Swing_High_20'] = df['high'].shift(1).rolling(20, min_periods=1).max().fillna(df['high'])
    df['Swing_Low_20'] = df['low'].shift(1).rolling(20, min_periods=1).min().fillna(df['low'])
    df['Dist_Support'] = (df['close'] - df['Swing_Low_20']) / (df['close'] + 1e-6)
    df['Dist_Resistance'] = (df['Swing_High_20'] - df['close']) / (df['close'] + 1e-6)
    df['Swing_Range_Ratio'] = (df['Swing_High_20'] - df['Swing_Low_20']) / (df['close'] + 1e-6)

    # 4. Pelacakan Aktif Kausal SMC Zones & Confirmed Pivot Ladder (zero sticker!)
    (
        fvg_b, fvg_s, ob_b, ob_s,
        piv_sup_d, piv_res_d, st_rr, st_tr,
        swp_b, swp_s,
    ) = _extract_causal_smc_zones_and_pivots(df, atr14.values)

    df['Dist_Active_FVG_Bull'] = fvg_b
    df['Dist_Active_FVG_Bear'] = fvg_s
    df['Dist_Active_OB_Bull'] = ob_b
    df['Dist_Active_OB_Bear'] = ob_s
    df['Pivot_Sup_Dist_ATR'] = piv_sup_d
    df['Pivot_Res_Dist_ATR'] = piv_res_d
    df['Struct_RR_Buy'] = st_rr
    df['Struct_Trend_Score'] = st_tr
    df['Sweep_Rej_Bull_Score'] = swp_b
    df['Sweep_Rej_Bear_Score'] = swp_s

    # 5. Valuasi Fibonacci, Osilator, Bollinger Bands, EMA Value Distance, & Return
    lookback_fibo = 100
    roll_high = df['high'].shift(1).rolling(lookback_fibo, min_periods=1).max().fillna(df['high'])
    roll_low = df['low'].shift(1).rolling(lookback_fibo, min_periods=1).min().fillna(df['low'])
    roll_range = (roll_high - roll_low).clip(lower=1e-4)
    df['Fibo_Pos_100'] = ((df['close'] - roll_low) / roll_range).clip(-0.5, 1.5)
    df['Fibo_Dist_382'] = (df['close'] - (roll_high - roll_range * 0.382)) / (df['close'] + 1e-6)

    delta15 = df['close'].diff()
    gain15 = delta15.where(delta15 > 0, 0.0).rolling(14, min_periods=1).mean()
    loss15 = (-delta15.where(delta15 < 0, 0.0)).rolling(14, min_periods=1).mean()
    df['RSI_14'] = (100.0 - (100.0 / (1.0 + (gain15 / (loss15 + 1e-6))))).fillna(50.0)

    sma20 = df['close'].rolling(20, min_periods=1).mean()
    std20 = df['close'].rolling(20, min_periods=1).std().fillna(0.0)
    df['BB_Bandwidth'] = (4.0 * std20) / (sma20 + 1e-9)
    df['BB_Pos'] = ((df['close'] - (sma20 - 2.0 * std20)) / (4.0 * std20 + 1e-6)).clip(-0.5, 1.5)

    df['XAU_Return_1'] = df['close'].pct_change(1).fillna(0.0)
    df['XAU_Return_3'] = df['close'].pct_change(3).fillna(0.0)
    df['XAU_Return_5'] = df['close'].pct_change(5).fillna(0.0)
    df['XAU_Return_10'] = df['close'].pct_change(10).fillna(0.0)

    ema9 = df['close'].ewm(span=9, adjust=False).mean()
    ema21 = df['close'].ewm(span=21, adjust=False).mean()
    ema50 = df['close'].ewm(span=50, adjust=False).mean()
    df['Overextension_EMA9'] = (df['close'] - ema9) / atr14
    df['EMA_21_Dist_ATR'] = (df['close'] - ema21) / atr14
    df['EMA_50_Dist_ATR'] = (df['close'] - ema50) / atr14

    sw_hi_96 = df['high'].shift(1).rolling(96, min_periods=1).max().fillna(df['high'])
    sw_lo_96 = df['low'].shift(1).rolling(96, min_periods=1).min().fillna(df['low'])
    df['Range_24H_Ratio'] = (sw_hi_96 - sw_lo_96) / (df['close'] + 1e-6)
    df['Dist_24H_High'] = (sw_hi_96 - df['close']) / (df['close'] + 1e-6)
    df['Dist_24H_Low'] = (df['close'] - sw_lo_96) / (df['close'] + 1e-6)

    sw_hi_480 = df['high'].shift(1).rolling(480, min_periods=1).max().fillna(df['high'])
    sw_lo_480 = df['low'].shift(1).rolling(480, min_periods=1).min().fillna(df['low'])
    df['Weekly_Range_Pos'] = ((df['close'] - sw_lo_480) / ((sw_hi_480 - sw_lo_480) + 1e-6)).clip(-0.2, 1.2)

    # 6. Siklus Waktu Kausal
    hours = df.index.hour
    df['Session_Asia'] = ((hours >= 21) | (hours < 7)).astype(int)
    df['Hour_Sin'] = np.sin(2.0 * np.pi * hours / 24.0)
    df['Hour_Cos'] = np.cos(2.0 * np.pi * hours / 24.0)
    df['Day_Sin'] = np.sin(2.0 * np.pi * df.index.dayofweek / 7.0)
    df['Day_Cos'] = np.cos(2.0 * np.pi * df.index.dayofweek / 7.0)

    # 7. Multi-Timeframe H1 & H4 Strictly Causal Closed-Bar Aligned (Continuous Non-Redundant)
    h1_fast_slope, h1_dist50, h1_str, h1_slope = _align_causal_higher_tf(df, df_h1, pd.Timedelta(hours=1), 'H1')
    _, h4_dist50, h4_str, _ = _align_causal_higher_tf(df, df_h4, pd.Timedelta(hours=4), 'H4')
    df['Trend_H1_Bull'] = h1_fast_slope
    df['H1_Dist_EMA50'] = h1_dist50
    df['H1_Trend_Strength'] = h1_str
    df['H1_EMA50_Slope'] = h1_slope
    df['Trend_H4_Bull'] = h4_str
    df['H4_Dist_EMA50'] = h4_dist50

    # 8. Intermarket DXY Strictly Causal (ZERO .bfill()!)
    if df_dxy is not None and len(df_dxy) > 0:
        dxy_s = df_dxy['close'].astype(np.float64).sort_index()
        # Reindex murni forward-fill; jika bar awal belum punya DXY sama sekali -> netral (NaN -> aman)
        dxy_close = dxy_s.reindex(df.index, method='ffill')
        has_dxy = dxy_close.notna()
        df['DXY_Return_1'] = dxy_close.pct_change(1).fillna(0.0).clip(-0.02, 0.02)
        df['DXY_Return_3'] = dxy_close.pct_change(3).fillna(0.0).clip(-0.04, 0.04)

        dxy_ema20 = dxy_close.ewm(span=20, adjust=False).mean()
        df['DXY_EMA20_Dist'] = ((dxy_close - dxy_ema20) / (dxy_close + 1e-6)).fillna(0.0)

        # SMT Beta-Divergence Z-score (koreksi volatilitas antara XAU & inverse DXY)
        x_z = df['XAU_Return_1'] / (df['XAU_Return_1'].rolling(48, min_periods=5).std().fillna(1e-4) + 1e-6)
        d_z = df['DXY_Return_1'] / (df['DXY_Return_1'].rolling(48, min_periods=5).std().fillna(1e-4) + 1e-6)
        df['XAU_DXY_Divergence_Z'] = np.where(has_dxy, (x_z + d_z).clip(-5.0, 5.0), 0.0)

        dxy_hi20 = dxy_close.shift(1).rolling(20, min_periods=1).max()
        dxy_lo20 = dxy_close.shift(1).rolling(20, min_periods=1).min()
        df['DXY_Dist_Resistance'] = ((dxy_hi20 - dxy_close) / (dxy_close + 1e-6)).fillna(0.0)
        df['DXY_Dist_Support'] = ((dxy_close - dxy_lo20) / (dxy_close + 1e-6)).fillna(0.0)

        dxy_hi40 = dxy_close.shift(1).rolling(40, min_periods=1).max()
        dxy_lo40 = dxy_close.shift(1).rolling(40, min_periods=1).min()
        df['DXY_Struct_Bias'] = ((dxy_close - dxy_lo40) / ((dxy_hi40 - dxy_lo40) + 1e-5)).fillna(0.5).clip(0.0, 1.0)

        dxy_delta = dxy_close.diff()
        dxy_gain = dxy_delta.where(dxy_delta > 0, 0.0).rolling(14, min_periods=1).mean()
        dxy_loss = (-dxy_delta.where(dxy_delta < 0, 0.0)).rolling(14, min_periods=1).mean()
        df['DXY_RSI_14'] = (100.0 - (100.0 / (1.0 + (dxy_gain / (dxy_loss + 1e-6))))).fillna(50.0)
    else:
        df['DXY_Return_1'] = 0.0
        df['DXY_Return_3'] = 0.0
        df['DXY_EMA20_Dist'] = 0.0
        df['XAU_DXY_Divergence_Z'] = 0.0
        df['DXY_Dist_Resistance'] = 0.0
        df['DXY_Dist_Support'] = 0.0
        df['DXY_Struct_Bias'] = 0.5
        df['DXY_RSI_14'] = 50.0

    # 9. Makroekonomi Kausal Multi-Tahun (2024-2027) & Rezim Kejutan Volatilitas
    pre_t, dng_z, post_d, dxy_shk, mac_vol = _compute_causal_macro_features(
        df.index, atr14.values, atr384.values, df['DXY_Return_1'].values,
    )
    df['Macro_Pre_Event_Tension'] = pre_t
    df['Macro_Danger_Zone'] = dng_z
    df['Macro_Post_Event_Decay'] = post_d
    df['Macro_DXY_Shock_ZScore'] = dxy_shk
    df['Macro_Volatility_Regime'] = mac_vol

    # 10. Fitur Institusional PRO (Asia Session Range + PDH/PDL - Strictly Causal, ZERO .bfill!)
    is_asia = (hours >= 0) & (hours < 7)
    roll_28_hi = df['high'].shift(1).rolling(28, min_periods=1).max().fillna(df['high'])
    roll_28_lo = df['low'].shift(1).rolling(28, min_periods=1).min().fillna(df['low'])
    asia_hi = df['high'].where(is_asia).groupby(df.index.date).cummax().ffill().fillna(roll_28_hi)
    asia_lo = df['low'].where(is_asia).groupby(df.index.date).cummin().ffill().fillna(roll_28_lo)
    df['Dist_Asia_High'] = ((asia_hi - df['close']) / (atr14 + 1e-6)).clip(-8.0, 8.0)
    df['Dist_Asia_Low'] = ((df['close'] - asia_lo) / (atr14 + 1e-6)).clip(-8.0, 8.0)

    # Previous UTC Day High / Low (shifted 1 full UTC day, no bfill)
    d_hi = df['high'].groupby(df.index.date).max().shift(1)
    d_lo = df['low'].groupby(df.index.date).min().shift(1)
    d_dt = pd.Series(df.index.date, index=df.index)
    roll_96_hi = df['high'].shift(1).rolling(96, min_periods=1).max().fillna(df['high'])
    roll_96_lo = df['low'].shift(1).rolling(96, min_periods=1).min().fillna(df['low'])
    pdh = d_dt.map(d_hi).ffill().fillna(roll_96_hi)
    pdl = d_dt.map(d_lo).ffill().fillna(roll_96_lo)
    df['Dist_PDH'] = ((pdh - df['close']) / (atr14 + 1e-6)).clip(-10.0, 10.0)
    df['Dist_PDL'] = ((df['close'] - pdl) / (atr14 + 1e-6)).clip(-10.0, 10.0)

    # 11. Slanted Ray Projection & Causal Channel Geometry (Ref 21 & Ref 23)
    df = extract_slanted_ray_features(df, window=48)

    # 12. Quant-Trader Spatial Awareness (PD Array, Rejection Wicks, ATR Expansion)
    s_high_40 = df['high'].shift(1).rolling(40, min_periods=1).max().fillna(df['high'])
    s_low_40 = df['low'].shift(1).rolling(40, min_periods=1).min().fillna(df['low'])
    s_range_40 = (s_high_40 - s_low_40).clip(lower=0.01)
    pd_ratio = ((df['close'] - s_low_40) / s_range_40).clip(lower=0.0, upper=1.0)
    df['PD_Array_Ratio'] = pd_ratio

    # Kontinu (tidak biner nol-mati) menggabungkan posisi diskon/premium + sumbu penolakan
    c_range = (df['high'] - df['low']).clip(lower=0.01)
    up_w = (df['high'] - np.maximum(df['open'], df['close'])).clip(lower=0.0)
    lo_w = (np.minimum(df['open'], df['close']) - df['low']).clip(lower=0.0)
    u_rat = up_w / c_range
    l_rat = lo_w / c_range

    floor_prox = np.maximum(1.0 - pd_ratio, 1.0 - np.clip(df['Dist_Projected_Lower'], 0.0, 1.0))
    ceil_prox = np.maximum(pd_ratio, 1.0 - np.clip(df['Dist_Projected_Upper'], 0.0, 1.0))
    df['Rejection_Wick_Floor'] = (l_rat * floor_prox).clip(0.0, 1.0)
    df['Rejection_Wick_Ceiling'] = (u_rat * ceil_prox).clip(0.0, 1.0)

    mean_atr = atr14.rolling(50, min_periods=10).mean().fillna(atr14) + 1e-6
    df['ATR_Expansion_Ratio'] = (atr14 / mean_atr).clip(lower=0.4, upper=3.0)

    return df


def extract_slanted_ray_features(df, window=48):
    """
    Ekstraksi Proyeksi Kanal Miring Kausal (2-bar confirmed pivots, strictly past <= i - 1).
    Menggunakan presisi float64 penuh dan juga menghasilkan kolom pola untuk telemetri UI.
    """
    n = len(df)
    highs = df['high'].values.astype(np.float64)
    lows = df['low'].values.astype(np.float64)
    closes = df['close'].values.astype(np.float64)
    atrs = (
        df['ATR_14'].values.astype(np.float64)
        if 'ATR_14' in df.columns
        else (df['high'] - df['low']).rolling(14, min_periods=1).mean().values.astype(np.float64)
    )
    up_wicks = df['Upper_Wick_Ratio'].values.astype(np.float64) if 'Upper_Wick_Ratio' in df.columns else np.zeros(n)
    lo_wicks = df['Lower_Wick_Ratio'].values.astype(np.float64) if 'Lower_Wick_Ratio' in df.columns else np.zeros(n)

    dist_upper = np.zeros(n, dtype=np.float64)
    dist_lower = np.zeros(n, dtype=np.float64)
    slanted_pos = np.full(n, 0.5, dtype=np.float64)
    slanted_slope = np.zeros(n, dtype=np.float64)
    eq_dist = np.zeros(n, dtype=np.float64)
    retest_bear = np.zeros(n, dtype=np.float64)
    retest_bull = np.zeros(n, dtype=np.float64)

    is_asc = np.zeros(n, dtype=int)
    is_desc = np.zeros(n, dtype=int)
    is_rw = np.zeros(n, dtype=int)
    is_fw = np.zeros(n, dtype=int)

    # Konfirmasi pivot strictly past: k = i - 3 butuh k+2 = i-1 < i
    is_piv_h = np.zeros(n, dtype=bool)
    is_piv_l = np.zeros(n, dtype=bool)
    for k in range(2, max(2, n - 2)):
        if highs[k] > highs[k - 1] and highs[k] > highs[k - 2] and highs[k] >= highs[k + 1] and highs[k] > highs[k + 2]:
            is_piv_h[k] = True
        if lows[k] < lows[k - 1] and lows[k] < lows[k - 2] and lows[k] <= lows[k + 1] and lows[k] < lows[k + 2]:
            is_piv_l[k] = True

    for i in range(1, n):
        w_start = max(0, i - window)
        w_end = max(w_start, i - 2)  # index terakhir inklusif i-3 -> max neighbor i-1 (zero leakage!)

        piv_h_idx = np.where(is_piv_h[w_start:w_end])[0] + w_start
        piv_l_idx = np.where(is_piv_l[w_start:w_end])[0] + w_start

        atr = atrs[i] if not np.isnan(atrs[i]) and atrs[i] > 1e-6 else 2.5
        slope_u = 0.0
        slope_l = 0.0

        # Upper Trendline
        if len(piv_h_idx) >= 2:
            x1, x2 = int(piv_h_idx[-2]), int(piv_h_idx[-1])
            y1, y2 = highs[x1], highs[x2]
            if x2 > x1:
                slope_u = float(np.clip((y2 - y1) / (x2 - x1), -atr * 0.45, atr * 0.45))
                proj_u = y2 + slope_u * (i - x2)
            else:
                proj_u = float(highs[w_start:i].max())
        elif len(piv_h_idx) == 1:
            proj_u = float(highs[piv_h_idx[0]])
        else:
            proj_u = float(highs[w_start:i].max()) if i > w_start else closes[i] + atr * 2.0

        # Lower Trendline
        if len(piv_l_idx) >= 2:
            x1, x2 = int(piv_l_idx[-2]), int(piv_l_idx[-1])
            y1, y2 = lows[x1], lows[x2]
            if x2 > x1:
                slope_l = float(np.clip((y2 - y1) / (x2 - x1), -atr * 0.45, atr * 0.45))
                proj_l = y2 + slope_l * (i - x2)
            else:
                proj_l = float(lows[w_start:i].min())
        elif len(piv_l_idx) == 1:
            proj_l = float(lows[piv_l_idx[0]])
        else:
            proj_l = float(lows[w_start:i].min()) if i > w_start else closes[i] - atr * 2.0

        if proj_u <= proj_l + 0.5 * atr:
            mid = 0.5 * (proj_u + proj_l)
            proj_u = mid + atr
            proj_l = mid - atr

        d_u = (proj_u - closes[i]) / (atr + 1e-6)
        d_l = (closes[i] - proj_l) / (atr + 1e-6)
        width = proj_u - proj_l
        pos = float(np.clip((closes[i] - proj_l) / (width + 1e-6), 0.0, 1.0))

        dist_upper[i] = float(np.clip(d_u, -8.0, 8.0))
        dist_lower[i] = float(np.clip(d_l, -8.0, 8.0))
        slanted_pos[i] = pos
        slanted_slope[i] = float(np.clip((slope_u + slope_l) / (2.0 * atr + 1e-6), -0.5, 0.5))
        eq_dist[i] = abs(pos - 0.5)

        if slope_u > 0.02 * atr and slope_l > 0.02 * atr:
            if slope_l > slope_u * 1.15:
                is_rw[i] = 1
            else:
                is_asc[i] = 1
        elif slope_u < -0.02 * atr and slope_l < -0.02 * atr:
            if slope_u < slope_l * 1.15:
                is_fw[i] = 1
            else:
                is_desc[i] = 1

        # Role Reversal Retest Kontinu (Support <-> Resistance)
        broke_below = False
        for b in range(1, 9):
            if i - b >= 0 and closes[i - b] < proj_l:
                broke_below = True
                break
        if broke_below and closes[i] <= proj_l + atr * 0.25:
            prox_r = max(0.0, 1.0 - abs(highs[i] - proj_l) / (1.25 * atr))
            retest_bear[i] = float(np.clip(prox_r * (0.5 + up_wicks[i]), 0.0, 2.0))

        broke_above = False
        for b in range(1, 9):
            if i - b >= 0 and closes[i - b] > proj_u:
                broke_above = True
                break
        if broke_above and closes[i] >= proj_u - atr * 0.25:
            prox_s = max(0.0, 1.0 - abs(lows[i] - proj_u) / (1.25 * atr))
            retest_bull[i] = float(np.clip(prox_s * (0.5 + lo_wicks[i]), 0.0, 2.0))

    df['Dist_Projected_Upper'] = dist_upper
    df['Dist_Projected_Lower'] = dist_lower
    df['Slanted_Position'] = slanted_pos
    df['Slanted_Channel_Pos'] = slanted_pos
    df['Slanted_Slope_ATR'] = slanted_slope
    df['Equilibrium_Zone_Distance'] = eq_dist
    df['Slanted_Retest_Bear'] = retest_bear
    df['Slanted_Retest_Bull'] = retest_bull
    df['Is_Ascending_Channel'] = is_asc
    df['Is_Descending_Channel'] = is_desc
    df['Is_Rising_Wedge'] = is_rw
    df['Is_Falling_Wedge'] = is_fw

    return df
