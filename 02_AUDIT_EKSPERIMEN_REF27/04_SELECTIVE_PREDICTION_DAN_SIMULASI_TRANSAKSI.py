# -*- coding: utf-8 -*-
"""
KODE 04: SELECTIVE PREDICTION DENGAN REJECT OPTION & SIMULASI TRANSAKSI OOS
Menerapkan Teori Chow (1970), Hard Time Exit (48 Lilin / 12 Jam), dan Friksi Spread Exness $0.35.
"""

import numpy as np

def run_trades_simulation(df_oos, signal_series, tp_series, sl_series, friction=0.35, max_h=48):
    """
    Mensimulasikan eksekusi transaksi pada data lilin OOS secara kronologis murni.
    Signal: +1 (BUY), -1 (SELL), 0 (STANDBY / REJECT OPTION)
    Aturan Disiplin:
      - Non-overlapping single position (posisi baru tidak dibuka jika posisi aktif masih floating)
      - Hard Time Exit pada lilin ke-48 (sinkron dengan horizon pelabelan H=48)
      - Conservative Worst-Case: Stop Loss dievaluasi lebih dulu jika TP dan SL tersentuh di lilin yang sama
    """
    c_ = df_oos["close"].values
    h_ = df_oos["high"].values
    l_ = df_oos["low"].values
    t_ = df_oos.index.astype(str).values
    n = len(c_)
    
    raw_pnl = []
    trade_bars = []
    trade_details = []
    i = 0
    
    while i < n - 1:
        s = int(signal_series[i])
        if s == 0:
            i += 1
            continue
            
        side_str = "BUY" if s == 1 else "SELL"
        en = c_[i]
        td = float(tp_series[i])
        sd = float(sl_series[i])
        sl_p = (en - sd) if s == 1 else (en + sd)
        tp_p = (en + td) if s == 1 else (en - td)
        
        ex = min(i + max_h, n - 1)
        rp = (c_[ex] - en) if s == 1 else (en - c_[ex])
        reason = "TIME_EXIT_BAR48"
        exit_p = c_[ex]
        
        for j in range(i + 1, min(i + max_h + 1, n)):
            if s == 1: # Posisi BUY
                if l_[j] <= en - sd:
                    rp = -sd; ex = j; reason = "STOP_LOSS"; exit_p = sl_p; break
                if h_[j] >= en + td:
                    rp =  td; ex = j; reason = "TAKE_PROFIT"; exit_p = tp_p; break
            else:      # Posisi SELL
                if h_[j] >= en + sd:
                    rp = -sd; ex = j; reason = "STOP_LOSS"; exit_p = sl_p; break
                if l_[j] <= en - td:
                    rp =  td; ex = j; reason = "TAKE_PROFIT"; exit_p = tp_p; break
                    
        net = rp - friction
        raw_pnl.append(rp)
        trade_bars.append(i)
        trade_details.append({
            "trade_id": len(trade_details) + 1,
            "entry_bar": i, "entry_time": t_[i], "side": side_str,
            "entry_price": round(en, 3), "sl_price": round(sl_p, 3), "tp_price": round(tp_p, 3),
            "exit_bar": ex, "exit_time": t_[ex], "exit_price": round(exit_p, 3),
            "duration_bars": ex - i, "reason": reason,
            "gross_pnl": round(rp, 2), "friction": friction, "net_pnl": round(net, 2)
        })
        i = ex + 1 # Non-overlapping: lompat ke bar setelah posisi resmi ditutup
        
    return np.array(raw_pnl, dtype=float), np.array(trade_bars, dtype=int), trade_details

def evaluate_performance_summary(raw_pnl, friction=0.35, tot_bars=5000):
    """
    Menghitung metrik performa transaksi realistis dengan memperhitungkan spread broker.
    """
    if len(raw_pnl) == 0:
        return dict(trades=0, win=0, loss=0, wr=0.0, pnl=0.0, pf=0.0, dd=0.0, tr_mo=0.0)
        
    a = raw_pnl - friction
    eq = np.cumsum(a)
    pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    
    w = int((a > 0).sum())
    l = int((a <= 0).sum())
    ws = float(a[a > 0].sum())
    ls = float(-a[a <= 0].sum())
    
    return dict(
        trades=int(len(a)),
        win=w,
        loss=l,
        wr=round(100.0 * w / len(a), 2),
        pnl=round(float(a.sum()), 2),
        pf=round(ws / ls if ls > 1e-9 else 99.0, 2),
        dd=round(float(np.max(np.maximum(0.0, pk - eq))), 2),
        tr_mo=round(len(a) / (tot_bars / (4.0 * 24.0 * 21.0)), 1)
    )
