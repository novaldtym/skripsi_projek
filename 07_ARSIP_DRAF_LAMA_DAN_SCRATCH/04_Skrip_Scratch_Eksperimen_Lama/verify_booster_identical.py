import os
import sys
sys.path.append("d:/SKRIPSI INFORMATIKA")
import joblib
import lightgbm as lgb
import numpy as np

p = "d:/SKRIPSI INFORMATIKA/model_m15_skripsi_v27.pkl"
bundle = joblib.load(p)
booster = bundle.stage1_lgbm.booster_
model_str = booster.model_to_string()

b_fresh = lgb.Booster(model_str=model_str)
dummy = np.random.randn(2, len(bundle.feature_cols))
p_booster = b_fresh.predict(dummy)
p_clf = bundle.stage1_lgbm.predict_proba(dummy)

print("Booster predict shape:", p_booster.shape)
print("Classifier predict_proba shape:", p_clf.shape)
diff = np.max(np.abs(p_booster - p_clf))
print("Max diff between Booster.predict and LGBMClassifier.predict_proba:", diff)
