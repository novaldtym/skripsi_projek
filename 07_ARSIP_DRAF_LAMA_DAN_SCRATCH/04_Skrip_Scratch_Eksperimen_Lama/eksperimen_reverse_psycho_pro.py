"""
EKSPERIMEN GILA Q1: REVERSE PSYCHO ENGINE (PRO MODEL CONTRARIAN)
- Membaca prediksi model PRO (mis. model_m15_pro_79f_quant_trader_v23.pkl atau V21),
  lalu membalik arah eksekusi:
    Model Prediksi BUY  -> Eksekusi SELL
    Model Prediksi SELL -> Eksekusi BUY
- Target TP = +$6.50 (65 pips @ 0.01 lot) dan SL = -$8.50 (85 pips @ 0.01 lot).
- Default mode adalah --backtest (simulasi aman 7 hari & 76.5 hari). Untuk live test terpisah di MT5
  harus dijalankan manual dengan flag eksplisit `--live-demo --magic 155799`.
"""
import argparse, os, sys, time, warnings, joblib
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE)

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
import real_macro_pipeline as rmp

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
DEFAULT_MODEL = os.path.join(BASE, "backup_pre_causal_fix", "model_m15_pro_79f_quant_trader_v23.pkl")
CONF_MIN = 0.545
TP_USD = 6.50
SL_USD = 8.50
FRICTION = 0.35

def load_data(bars=6000):
    assert mt5.initialize(path=MT5_PATH), f"MT5 init gagal: {mt5.last_error()}"
    sym = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
    to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
    m15 = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, bars))
    h1  = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1,  0, max(500, bars // 3)))
    h4  = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4,  0, max(200, bars // 10)))
    dxy = to_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, bars))
    mt5.shutdown()
    dxy_al = pd.merge_asof(
        pd.DataFrame({"time": m15.index}).sort_values("time"),
        dxy.rename_axis("dt").reset_index().sort_values("dt"),
        left_on="time", right_on="dt", direction="backward"
    ).set_index("time")[["open", "high", "low", "close", "tick_volume"]]
    return sym, rmp.extract_real_macro_features(m15, df_h1=h1, df_h4=h4, df_dxy=dxy_al).iloc[:-1].copy()

def run_backtest(model_path, days=7):
    _, df = load_data(bars=6000)
    mod = joblib.load(model_path)
    if isinstance(mod, dict): mod = mod["model"]
    sub = df[df.index >= (df.index[-1] - pd.Timedelta(days=days))].copy()
    X = sub[rmp.FEATS_PRO_79].replace([np.inf, -np.inf], np.nan).fillna(0.0).values
    p = mod.predict_proba(X)
    raw_sig = np.where((p[:, 1] >= CONF_MIN) & (p[:, 1] > p[:, 2]), 1,
                       np.where((p[:, 2] >= CONF_MIN) & (p[:, 2] > p[:, 1]), -1, 0))
    # REVERSE PSYCHO: BUY -> SELL (-1), SELL -> BUY (+1)
    rev_sig = -raw_sig
    cl = sub["close"].values; hi = sub["high"].values; lo = sub["low"].values
    pnls = []; i = 0
    while i < len(cl) - 1:
        s = rev_sig[i]
        if s == 0: i += 1; continue
        en = cl[i]; end = min(len(cl) - 1, i + 8); ex = end
        rp = (cl[end] - en) if s == 1 else (en - cl[end])
        for j in range(i + 1, end + 1):
            if s == 1:
                if lo[j] <= en - SL_USD: rp = -SL_USD; ex = j; break
                if hi[j] >= en + TP_USD: rp =  TP_USD; ex = j; break
            else:
                if hi[j] >= en + SL_USD: rp = -SL_USD; ex = j; break
                if lo[j] <= en - TP_USD: rp =  TP_USD; ex = j; break
        pnls.append(rp - FRICTION); i = ex + 1
    a = np.array(pnls)
    print(f"[REVERSE PSYCHO BACKTEST | {days} hari | {os.path.basename(model_path)}]")
    if len(a) == 0:
        print("  0 transaksi terpicu.")
        return
    print(f"  Trades={len(a)} | Win={(a>0).sum()} | Loss={(a<=0).sum()} | WR={(a>0).mean()*100:.1f}% | Net=${a.sum():+.2f}")

def run_live_demo(model_path, magic=155799, lot=0.01):
    assert mt5.initialize(path=MT5_PATH), f"MT5 init gagal: {mt5.last_error()}"
    ai = mt5.account_info()
    if ai is None or ai.trade_mode == mt5.ACCOUNT_TRADE_MODE_REAL:
        mt5.shutdown()
        raise RuntimeError("PENGAMAN AKTIF: Akun REAL diblokir untuk eksperimen Reverse Psycho.")
    sym = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
    mod = joblib.load(model_path)
    if isinstance(mod, dict): mod = mod["model"]
    print(f"[REVERSE PSYCHO LIVE DEMO] Aktif di {sym}, Magic={magic}, TP=+${TP_USD}, SL=-${SL_USD}")
    last_bar_ts = None
    try:
        while True:
            rates = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 500)
            if rates is not None and len(rates) >= 400:
                closed_ts = int(rates[-2]["time"])
                if closed_ts != last_bar_ts:
                    last_bar_ts = closed_ts
                    open_pos = [p for p in (mt5.positions_get(symbol=sym) or []) if p.magic == magic]
                    if not open_pos:
                        to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
                        m15 = to_df(rates); h1 = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1, 0, 200))
                        h4 = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4, 0, 100)); dxy = to_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 500))
                        dxy_al = pd.merge_asof(pd.DataFrame({"time": m15.index}).sort_values("time"), dxy.rename_axis("dt").reset_index().sort_values("dt"),
                                               left_on="time", right_on="dt", direction="backward").set_index("time")[["open","high","low","close","tick_volume"]]
                        df_f = rmp.extract_real_macro_features(m15, df_h1=h1, df_h4=h4, df_dxy=dxy_al)
                        row = df_f[rmp.FEATS_PRO_79].iloc[-2:-1].replace([np.inf, -np.inf], np.nan).fillna(0.0).values
                        pb, ps = float(mod.predict_proba(row)[0, 1]), float(mod.predict_proba(row)[0, 2])
                        tick = mt5.symbol_info_tick(sym)
                        # REVERSE PSYCHO: Prediksi BUY -> Order SELL; Prediksi SELL -> Order BUY
                        if pb >= CONF_MIN and pb > ps:
                            req = dict(action=mt5.TRADE_ACTION_DEAL, symbol=sym, volume=lot, type=mt5.ORDER_TYPE_SELL,
                                       price=tick.bid, sl=round(tick.bid + SL_USD, 2), tp=round(tick.bid - TP_USD, 2),
                                       magic=magic, comment="REV_PSY_SELL", type_filling=mt5.ORDER_FILLING_IOC)
                            print("Model Prediksi BUY", round(pb*100,1), "% -> Eksekusi REVERSE SELL:", mt5.order_send(req))
                        elif ps >= CONF_MIN and ps > pb:
                            req = dict(action=mt5.TRADE_ACTION_DEAL, symbol=sym, volume=lot, type=mt5.ORDER_TYPE_BUY,
                                       price=tick.ask, sl=round(tick.ask - SL_USD, 2), tp=round(tick.ask + TP_USD, 2),
                                       magic=magic, comment="REV_PSY_BUY", type_filling=mt5.ORDER_FILLING_IOC)
                            print("Model Prediksi SELL", round(ps*100,1), "% -> Eksekusi REVERSE BUY:", mt5.order_send(req))
            time.sleep(5)
    finally:
        mt5.shutdown()

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--live-demo", action="store_true")
    ap.add_argument("--magic", type=int, default=155799)
    args = ap.parse_args()
    if args.live_demo:
        run_live_demo(args.model, magic=args.magic)
    else:
        run_backtest(args.model, days=args.days)

