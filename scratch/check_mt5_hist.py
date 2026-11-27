import MetaTrader5 as mt5
import pandas as pd

ok = mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
print("MT5:", ok)
if ok:
    for tf, nm, cnt in [
        (mt5.TIMEFRAME_M5, "M5", 80000),
        (mt5.TIMEFRAME_M15, "M15", 80000),
        (mt5.TIMEFRAME_M30, "M30", 80000),
        (mt5.TIMEFRAME_H1, "H1", 60000),
        (mt5.TIMEFRAME_D1, "D1", 5000),
    ]:
        r = mt5.copy_rates_from_pos("XAUUSD", tf, 0, cnt)
        if r is None:
            for c2 in [50000, 30000, 15000]:
                r = mt5.copy_rates_from_pos("XAUUSD", tf, 0, c2)
                if r is not None:
                    break
        if r is not None and len(r) > 0:
            t0 = pd.to_datetime(r[0]["time"], unit="s")
            t1 = pd.to_datetime(r[-1]["time"], unit="s")
            print(f"{nm}: {len(r)} bars | {t0} -> {t1}")
        else:
            print(f"{nm}: None")
    mt5.shutdown()
