import os
import sys
sys.path.append("d:/SKRIPSI INFORMATIKA")
import joblib
import lightgbm as lgb
import numpy as np
import ref25_ref26_engine

models = [
    "model_m15_skripsi_v27.pkl",
    "model_m15_pro_v27.pkl",
    "model_m15_pro_v28.pkl"
]

for name in models:
    path = os.path.join("d:/SKRIPSI INFORMATIKA", name)
    if os.path.exists(path):
        bundle = joblib.load(path)
        # Ensure lgb_model_str is set
        if hasattr(bundle.stage1_lgbm, "booster_"):
            bundle.lgb_model_str = bundle.stage1_lgbm.booster_.model_to_string()
        elif hasattr(bundle.stage1_lgbm, "_Booster"):
            bundle.lgb_model_str = bundle.stage1_lgbm._Booster.model_to_string()
        bundle._booster = None
        
        # Test predict_proba
        dummy = np.zeros((1, len(bundle.feature_cols)))
        pred = bundle.predict_proba(dummy)
        print(f"Verified {name}: pred={pred}")
        
        # Save back
        joblib.dump(bundle, path, compress=3)
        print(f"Successfully re-saved {name} with portable booster string.")

print("\nAll models fortified against C-API access violation!")
