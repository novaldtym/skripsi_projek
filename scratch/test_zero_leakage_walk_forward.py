import os, sys, json
import numpy as np
import pandas as pd
import joblib

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
SCRATCH_DIR = os.path.join(BASE_DIR, "scratch")
sys.path.insert(0, BASE_DIR)
sys.path.insert(0, SCRATCH_DIR)

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from canonical_65_pipeline import extract_canonical_65_features, CANONICAL_65
from pro_73_features import extract_73_pro_features, PRO_73_FEATS

def run_causal_audit():
    print("=" * 80)
    print("🔬 AUDIT KEJUJURAN KEBOCORAN DATA (DATA LEAKAGE & LOOKAHEAD BIAS)")
    print("   UJI MODEL SKRIPSI (65F) & MODEL PRO (73F) PADA DATA SINTETIS NATURAL")
    print("=" * 80)
    
    csv_path = os.path.join(BASE_DIR, "DATA_SYNTHETIC_FORWARD_DXY.csv")
    df_raw = pd.read_csv(csv_path)
    df_raw['time'] = pd.to_datetime(df_raw['time'])
    
    df_m15 = df_raw[['time', 'open', 'high', 'low', 'close', 'tick_volume']].copy()
    df_idx = df_m15.set_index('time')
    
    df_dxy = pd.DataFrame({
        'time': df_raw['time'],
        'open': df_raw['dxy_open'],
        'high': df_raw['dxy_high'],
        'low': df_raw['dxy_low'],
        'close': df_raw['dxy_close'],
        'tick_volume': df_raw['dxy_volume']
    }).set_index('time')
    
    # -------------------------------------------------------------
    # 1. PENGUJIAN LEAKAGE BIAS: UN-SHIFTED vs STRICTLY CAUSAL SHIFTED
    # -------------------------------------------------------------
    # UN-SHIFTED (Ada potensi kebocoran lilin penutupan H1/H4 di depan):
    df_h1_raw = df_idx.resample('1h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'}).dropna()
    df_h4_raw = df_idx.resample('4h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'}).dropna()
    df_d1_raw = df_idx.resample('1D').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'}).dropna()
    
    # STRICTLY CAUSAL (100% BEBAS LEAKAGE - Lilin H1/H4/D1 hanya diketahui setelah periode berakhir):
    # Di M15, lilin H1 hanya boleh diambil dari H1 yang SUDAH SELESAI ditutup (shift 1 bar H1):
    df_h1_causal = df_h1_raw.shift(1).dropna()
    df_h4_causal = df_h4_raw.shift(1).dropna()
    df_d1_causal = df_d1_raw.shift(1).dropna()
    
    print("\n[A] Ekstraksi Fitur Mode 1: Dengan Resample Mentah (Potensi Bocor)")
    df_f_raw = extract_canonical_65_features(df_m15, df_h1_raw, df_h4_raw, df_dxy, df_d1_raw)
    
    print("[B] Ekstraksi Fitur Mode 2: STRICTLY CAUSAL ZERO-LEAKAGE (Lilin MTF Digeser Causal)")
    df_f_causal = extract_canonical_65_features(df_m15, df_h1_causal, df_h4_causal, df_dxy, df_d1_causal)
    
    # Muat Kedua Model: Skripsi 65F dan PRO 73F
    m_skripsi = joblib.load(os.path.join(BASE_DIR, "model_m15_canonical_65.pkl"))
    m_pro_73  = joblib.load(os.path.join(BASE_DIR, "model_m15_pro_73_features.pkl"))
    
    X_skripsi_raw = df_f_raw[CANONICAL_65].fillna(0).values
    X_skripsi_cau = df_f_causal[CANONICAL_65].fillna(0).values
    
    prob_skripsi_raw = m_skripsi.predict_proba(X_skripsi_raw)
    prob_skripsi_cau = m_skripsi.predict_proba(X_skripsi_cau)
    
    # Fitur 73 untuk PRO
    df_f73_raw = extract_73_pro_features(df_m15, df_h1_raw, df_h4_raw, df_dxy, df_d1_raw)
    df_f73_cau = extract_73_pro_features(df_m15, df_h1_causal, df_h4_causal, df_dxy, df_d1_causal)
    
    X_pro_raw = df_f73_raw[PRO_73_FEATS].fillna(0).values
    X_pro_cau = df_f73_cau[PRO_73_FEATS].fillna(0).values
    
    prob_pro_raw = m_pro_73.predict_proba(X_pro_raw)
    prob_pro_cau = m_pro_73.predict_proba(X_pro_cau)
    
    closes = df_m15['close'].values
    highs  = df_m15['high'].values
    lows   = df_m15['low'].values
    n = len(df_m15)
    
    # Fungsi Evaluasi Trading Murni
    def simulate_trading(probs, title, conf=0.60, tp=8.50, sl=6.50):
        pb = probs[:, 1]
        ps = probs[:, 2]
        pn = probs[:, 0]
        
        trades = []
        in_pos = False
        pos_type = None
        entry_p = 0.0
        entry_idx = 0
        tp_p = 0.0
        sl_p = 0.0
        cooldown = 0
        
        for i in range(50, n - 6):
            if in_pos:
                bars_held = i - entry_idx
                h_close = closes[min(n - 1, entry_idx + 5)]
                
                if pos_type == 'BUY':
                    hit_tp = highs[i] >= tp_p
                    hit_sl = lows[i] <= sl_p
                    h_up = h_close > entry_p
                    if hit_tp and hit_sl:
                        trades.append({'type': 'BUY', 'pnl': -sl, 'res': 'LOSS', 'align': 'LOSS_SELARAS' if h_up else 'LOSS_TIDAK_SELARAS', 'bars': bars_held})
                        in_pos = False; cooldown = i + 3
                    elif hit_tp:
                        trades.append({'type': 'BUY', 'pnl': tp, 'res': 'WIN', 'align': 'WIN_SELARAS' if h_up else 'WIN_TIDAK_SELARAS', 'bars': bars_held})
                        in_pos = False; cooldown = i + 3
                    elif hit_sl:
                        trades.append({'type': 'BUY', 'pnl': -sl, 'res': 'LOSS', 'align': 'LOSS_SELARAS' if h_up else 'LOSS_TIDAK_SELARAS', 'bars': bars_held})
                        in_pos = False; cooldown = i + 3
                    elif bars_held >= 16:
                        pnl = closes[i] - entry_p
                        trades.append({'type': 'BUY', 'pnl': pnl, 'res': 'WIN' if pnl > 0.25 else 'LOSS', 'align': 'WIN_SELARAS' if pnl > 0.25 else 'LOSS_TIDAK_SELARAS', 'bars': bars_held})
                        in_pos = False; cooldown = i + 3
                else: # SELL
                    hit_tp = lows[i] <= tp_p
                    hit_sl = highs[i] >= sl_p
                    h_dn = h_close < entry_p
                    if hit_tp and hit_sl:
                        trades.append({'type': 'SELL', 'pnl': -sl, 'res': 'LOSS', 'align': 'LOSS_SELARAS' if h_dn else 'LOSS_TIDAK_SELARAS', 'bars': bars_held})
                        in_pos = False; cooldown = i + 3
                    elif hit_tp:
                        trades.append({'type': 'SELL', 'pnl': tp, 'res': 'WIN', 'align': 'WIN_SELARAS' if h_dn else 'WIN_TIDAK_SELARAS', 'bars': bars_held})
                        in_pos = False; cooldown = i + 3
                    elif hit_sl:
                        trades.append({'type': 'SELL', 'pnl': -sl, 'res': 'LOSS', 'align': 'LOSS_SELARAS' if h_dn else 'LOSS_TIDAK_SELARAS', 'bars': bars_held})
                        in_pos = False; cooldown = i + 3
                    elif bars_held >= 16:
                        pnl = entry_p - closes[i]
                        trades.append({'type': 'SELL', 'pnl': pnl, 'res': 'WIN' if pnl > 0.25 else 'LOSS', 'align': 'WIN_SELARAS' if pnl > 0.25 else 'LOSS_TIDAK_SELARAS', 'bars': bars_held})
                        in_pos = False; cooldown = i + 3
                        
            if not in_pos and i >= cooldown:
                p_b = pb[i]; p_s = ps[i]; p_n = pn[i]
                if p_b >= conf and p_b > p_s and p_b > (p_n * 1.15):
                    in_pos = True; pos_type = 'BUY'; entry_p = closes[i]; entry_idx = i
                    tp_p = entry_p + tp; sl_p = entry_p - sl
                elif p_s >= conf and p_s > p_b and p_s > (p_n * 1.15):
                    in_pos = True; pos_type = 'SELL'; entry_p = closes[i]; entry_idx = i
                    tp_p = entry_p - tp; sl_p = entry_p + sl
                    
        df_t = pd.DataFrame(trades)
        if len(df_t) == 0:
            print(f"[{title}] 0 trades.")
            return
            
        wins = df_t[df_t['pnl'] > 0.25]
        losses = df_t[df_t['pnl'] < 0.0]
        wr = len(wins) / len(df_t) * 100
        gp = wins['pnl'].sum()
        gl = abs(losses['pnl'].sum())
        pf = gp / gl if gl > 0 else 99.0
        net = df_t['pnl'].sum()
        eq = 500.0 + df_t['pnl'].cumsum()
        dd = (eq.cummax() - eq).max()
        
        ws = (df_t['align'] == 'WIN_SELARAS').sum()
        wt = (df_t['align'] == 'WIN_TIDAK_SELARAS').sum()
        ls = (df_t['align'] == 'LOSS_SELARAS').sum()
        lt = (df_t['align'] == 'LOSS_TIDAK_SELARAS').sum()
        
        print(f"\n📌 {title}")
        print(f"   Trades: {len(df_t)} | Win Rate: {wr:.1f}% ({len(wins)}W / {len(losses)}L)")
        print(f"   Profit Factor: {pf:.2f} | Net PnL: +${net:.2f} USD (Saldo: ${500+net:.2f})")
        print(f"   Max Drawdown: ${dd:.2f} USD | 4-Kategori: [🟩 WS: {ws}] [🟨 WT: {wt}] [🟨 LS: {ls}] [🟥 LT: {lt}]")
        
    print("\n" + "=" * 80)
    print("HASIL KOMPARASI KESTABILAN MURNI: MODEL SKRIPSI (65F) vs MODEL PRO (73F)")
    print("=" * 80)
    
    simulate_trading(prob_skripsi_raw, "1. Model SKRIPSI (65F) - Fitur Mentah (Ada Intraday Resample Peek)", conf=0.60)
    simulate_trading(prob_skripsi_cau, "2. Model SKRIPSI (65F) - STRICTLY CAUSAL ZERO-LEAKAGE (100% Bersih)", conf=0.60)
    
    simulate_trading(prob_pro_raw, "3. Model PRO (73F Geometric) - Fitur Mentah", conf=0.60)
    simulate_trading(prob_pro_cau, "4. Model PRO (73F Geometric) - STRICTLY CAUSAL ZERO-LEAKAGE (100% Bersih)", conf=0.60)

if __name__ == "__main__":
    run_causal_audit()
