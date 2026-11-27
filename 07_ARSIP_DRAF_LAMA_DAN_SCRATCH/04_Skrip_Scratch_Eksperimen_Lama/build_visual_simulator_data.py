import os
import sys
import json
import joblib
import numpy as np
import pandas as pd
import MetaTrader5 as mt5

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.append(BASE_DIR)

from Eksekusi_Otomatis_Trading_Bot import extract_50_features, FEATURES_65

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
if not mt5.initialize(path=MT5_PATH):
    if not mt5.initialize():
        print("Gagal konek MT5")
        sys.exit(1)

symbol = "XAUUSD"
print("Mengambil data MT5...")
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 1500)
rates_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 500)
rates_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 200)
rates_d1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_D1, 0, 100)
rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 1500)
mt5.shutdown()

df_m = pd.DataFrame(rates_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(rates_h1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(rates_h4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
df_d = pd.DataFrame(rates_d1); df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
df_x = pd.DataFrame(rates_dxy); df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

print("Mengekstrak 65 fitur stasioner...")
df_feats = extract_50_features(df_m, df_1, df_4, df_x, df_d)

model = joblib.load(os.path.join(BASE_DIR, "model_m15_canonical_65.pkl"))

# Simulasi Sekuensial & Koleksi Replay Lilin Lengkap
CONF_THRESH = 55.0 # Evaluasi pada threshold 55%
TP_VAL = 6.50
SL_VAL = 6.50
HORIZON = 5 # 75 menit

n_bars = len(df_feats)
trades_data = []

in_pos = False
pos_type = 0
entry_price = 0.0
entry_idx = 0
entry_time = None
trade_prob_b = 0.0
trade_prob_s = 0.0
trade_prob_n = 0.0
entry_features = {}

for i in range(100, n_bars - HORIZON):
    if in_pos:
        cur_h = df_feats['high'].iloc[i]
        cur_l = df_feats['low'].iloc[i]
        cur_c = df_feats['close'].iloc[i]
        bars_held = i - entry_idx
        
        closed = False
        outcome = ""
        pnl_usd = 0.0
        exit_price = 0.0
        exit_reason = ""
        
        if pos_type == 1: # BUY
            if cur_h >= entry_price + TP_VAL:
                outcome = "WIN"
                pnl_usd = 6.15 # $6.50 TP - $0.35 friction
                exit_price = entry_price + TP_VAL
                exit_reason = f"Hit TP Penuh (+${TP_VAL:.2f})"
                closed = True
            elif cur_l <= entry_price - SL_VAL:
                outcome = "LOSS"
                pnl_usd = -6.85 # -$6.50 SL - $0.35 friction
                exit_price = entry_price - SL_VAL
                exit_reason = f"Hit Stop Loss (-${SL_VAL:.2f})"
                closed = True
            elif bars_held >= HORIZON:
                pnl_pts = cur_c - entry_price
                pnl_usd = pnl_pts - 0.35
                outcome = "WIN" if pnl_usd > 0 else "LOSS"
                exit_price = cur_c
                exit_reason = f"Horizon Close 75 Menit ({pnl_pts:+.2f} pts)"
                closed = True
        elif pos_type == 2: # SELL
            if cur_l <= entry_price - TP_VAL:
                outcome = "WIN"
                pnl_usd = 6.15
                exit_price = entry_price - TP_VAL
                exit_reason = f"Hit TP Penuh (+${TP_VAL:.2f})"
                closed = True
            elif cur_h >= entry_price + SL_VAL:
                outcome = "LOSS"
                pnl_usd = -6.85
                exit_price = entry_price + SL_VAL
                exit_reason = f"Hit Stop Loss (-${SL_VAL:.2f})"
                closed = True
            elif bars_held >= HORIZON:
                pnl_pts = entry_price - cur_c
                pnl_usd = pnl_pts - 0.35
                outcome = "WIN" if pnl_usd > 0 else "LOSS"
                exit_price = cur_c
                exit_reason = f"Horizon Close 75 Menit ({pnl_pts:+.2f} pts)"
                closed = True
                
        if closed:
            # Rekam seluruh lilin dari 10 lilin sebelum entry s/d lilin exit + 2 lilin konfirmasi
            start_window = max(0, entry_idx - 40)
            end_window   = min(n_bars, i + 10)
            
            candles = []
            for k in range(start_window, end_window):
                c_row = df_feats.iloc[k]
                c_time_str = df_feats.index[k].strftime("%Y-%m-%d %H:%M")
                candles.append({
                    "time": c_time_str,
                    "open": round(float(c_row['open']), 2),
                    "high": round(float(c_row['high']), 2),
                    "low": round(float(c_row['low']), 2),
                    "close": round(float(c_row['close']), 2),
                    "volume": int(c_row['tick_volume']) if 'tick_volume' in c_row else 100,
                    "is_entry": (k == entry_idx),
                    "is_exit": (k == i)
                })
                
            # POV Trader Manusia vs POV AI
            action_str = "BUY" if pos_type == 1 else "SELL"
            
            # Analisis Price Action Otomatis
            pa_notes = []
            r_val = entry_features.get('RSI_14', 50)
            bb_val = entry_features.get('BB_Pos', 0.5)
            h1_bull = entry_features.get('Trend_H1_Bull', 0)
            dxy_tr = entry_features.get('DXY_Trend', 0)
            dist_res = entry_features.get('Dist_Resistance', 0)
            dist_sup = entry_features.get('Dist_Support', 0)
            lw_ratio = entry_features.get('Lower_Wick_Ratio', 0)
            uw_ratio = entry_features.get('Upper_Wick_Ratio', 0)
            body_ratio = entry_features.get('Body_Ratio', 0)
            
            if action_str == "BUY":
                if h1_bull == 1: pa_notes.append("✅ Selaras dengan Tren Makro H1 (Bullish).")
                else: pa_notes.append("⚠️ Counter-Trend: H1 sedang Bearish, rawan tertahan resistensi.")
                if lw_ratio >= 0.25: pa_notes.append("✅ Terdapat Pinbar/Rejection Lower Wick di area Support.")
                if dist_res <= 0.0010: pa_notes.append("⚠️ Membeli tepat di bawah Resistensi Swing High.")
                if dxy_tr == 0: pa_notes.append("✅ Indeks Dolar DXY sedang melemah (Mendukung penguatan emas).")
                else: pa_notes.append("⚠️ Dolar DXY sedang menguat (Tekanan jual pada emas).")
            else: # SELL
                if h1_bull == 0: pa_notes.append("✅ Selaras dengan Tren Makro H1 (Bearish).")
                else: pa_notes.append("⚠️ Counter-Trend: H1 sedang Bullish kuat, shorting sangat berisiko melawan arus.")
                if uw_ratio >= 0.25: pa_notes.append("✅ Terdapat Upper Wick Rejection di area Resistensi.")
                if dist_sup <= 0.0010: pa_notes.append("⚠️ Melakukan Sell tepat di atas Support Swing Low.")
                if dxy_tr == 1: pa_notes.append("✅ Indeks Dolar DXY sedang menguat (Mendukung penurunan emas).")
                else: pa_notes.append("⚠️ Dolar DXY sedang melemah (Mendorong kenaikan emas).")
                
            trader_verdict = " ".join(pa_notes)
            
            trade_obj = {
                "trade_id": len(trades_data) + 1,
                "action": action_str,
                "entry_time": entry_time.strftime("%Y-%m-%d %H:%M"),
                "exit_time": df_feats.index[i].strftime("%Y-%m-%d %H:%M"),
                "entry_price": round(float(entry_price), 2),
                "exit_price": round(float(exit_price), 2),
                "tp_price": round(float(entry_price + TP_VAL if pos_type == 1 else entry_price - TP_VAL), 2),
                "sl_price": round(float(entry_price - SL_VAL if pos_type == 1 else entry_price + SL_VAL), 2),
                "outcome": outcome,
                "pnl_usd": round(float(pnl_usd), 2),
                "bars_held": bars_held,
                "exit_reason": exit_reason,
                "ai_probs": {
                    "prob_buy": round(float(trade_prob_b), 1),
                    "prob_sell": round(float(trade_prob_s), 1),
                    "prob_noise": round(float(trade_prob_n), 1)
                },
                "key_features": {
                    "RSI_14": round(float(r_val), 1),
                    "BB_Pos": round(float(bb_val), 2),
                    "Trend_H1": "BULLISH" if h1_bull == 1 else "BEARISH",
                    "Trend_H4": "BULLISH" if entry_features.get('Trend_H4_Bull', 0) == 1 else "BEARISH",
                    "DXY_Trend": "BULLISH (Kuat)" if dxy_tr == 1 else "BEARISH (Lemah)",
                    "Swing_Range_Ratio": round(float(entry_features.get('Swing_Range_Ratio', 0))*100, 2),
                    "Dist_Resistance_pts": round(float(dist_res * entry_price), 2),
                    "Dist_Support_pts": round(float(dist_sup * entry_price), 2),
                    "Lower_Wick_Pct": round(float(lw_ratio * 100), 1),
                    "Upper_Wick_Pct": round(float(uw_ratio * 100), 1),
                    "Body_Pct": round(float(body_ratio * 100), 1)
                },
                "pov_ai": f"Model LightGBM mengevaluasi 65 fitur stasioner dan mendeteksi probabilitas {action_str} sebesar {trade_prob_b if pos_type==1 else trade_prob_s:.1f}% (melampaui ambang batas {CONF_THRESH:.0f}%). Model mengandalkan perpaduan momentum indikator dan regresi bobot GOSS.",
                "pov_human_trader": trader_verdict,
                "candles": candles
            }
            trades_data.append(trade_obj)
            in_pos = False
    else:
        # Evaluasi Lilin
        vec = df_feats[FEATURES_65].iloc[i:i+1]
        probs = model.predict_proba(vec)[0]
        pn = probs[0] * 100
        pb = probs[1] * 100
        ps = probs[2] * 100
        
        if pb >= CONF_THRESH and pb > ps and pb > pn:
            in_pos = True
            pos_type = 1 # BUY
            entry_price = df_feats['close'].iloc[i]
            entry_idx = i
            entry_time = df_feats.index[i]
            trade_prob_b = pb
            trade_prob_s = ps
            trade_prob_n = pn
            entry_features = df_feats.iloc[i].to_dict()
        elif ps >= CONF_THRESH and ps > pb and ps > pn:
            in_pos = True
            pos_type = 2 # SELL
            entry_price = df_feats['close'].iloc[i]
            entry_idx = i
            entry_time = df_feats.index[i]
            trade_prob_b = pb
            trade_prob_s = ps
            trade_prob_n = pn
            entry_features = df_feats.iloc[i].to_dict()

print(f"Total Trade Terekam: {len(trades_data)}")
out_json_path = os.path.join(BASE_DIR, "visual_trade_sim_data.json")
with open(out_json_path, "w", encoding="utf-8") as f:
    json.dump(trades_data, f, indent=2)

print(f"File simulasi tersimpan rapi: {out_json_path}")
