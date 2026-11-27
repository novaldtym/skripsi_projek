import os
import sys
sys.path.append("d:/SKRIPSI INFORMATIKA")
import joblib
import lightgbm as lgb
import numpy as np

p = "d:/SKRIPSI INFORMATIKA/model_m15_skripsi_v27.pkl"
bundle = joblib.load(p)
print("Bundle loaded successfully.")

lgbm = bundle.stage1_lgbm
print("Type of stage1_lgbm:", type(lgbm))
booster = lgbm.booster_ if hasattr(lgbm, 'booster_') else lgbm._Booster
model_str = booster.model_to_string()
print("Model string length:", len(model_str))

# Test reloading from model_str with fresh Booster
b_fresh = lgb.Booster(model_str=model_str)
dummy_X = np.zeros((1, len(bundle.feature_cols)))
preds = b_fresh.predict(dummy_X)
print("Fresh booster prediction:", preds)
