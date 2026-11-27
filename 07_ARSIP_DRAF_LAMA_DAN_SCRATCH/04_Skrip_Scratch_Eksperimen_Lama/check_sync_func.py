import sys, os
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")
from Web_Dashboard_Server import sync_live_model_trades

res = sync_live_model_trades("SKRIPSI-65F-PATHDEP")
print("SKRIPSI-65F-PATHDEP trades length:", len(res) if res else None)
if res:
    print("Last trade:", res[-1])

res_pro = sync_live_model_trades("PRO-73F-GEOM-CHAMP")
print("\nPRO-73F-GEOM-CHAMP trades length:", len(res_pro) if res_pro else None)
if res_pro:
    print("Last trade:", res_pro[-1])
