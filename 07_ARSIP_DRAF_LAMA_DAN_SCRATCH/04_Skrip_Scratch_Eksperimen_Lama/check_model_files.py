import os
import sys
sys.path.append("d:/SKRIPSI INFORMATIKA")
import joblib
import lightgbm as lgb
import ref25_ref26_engine

print("Testing loading v27 and v28 models:")
for name in ["model_m15_skripsi_v27.pkl", "model_m15_pro_v27.pkl", "model_m15_pro_v28.pkl"]:
    p = os.path.join("d:/SKRIPSI INFORMATIKA", name)
    if os.path.exists(p):
        try:
            m = joblib.load(p)
            print(f"Loaded {name}: type={type(m)}")
            booster = None
            if hasattr(m, 'booster_'):
                booster = m.booster_
            elif hasattr(m, '_Booster'):
                booster = m._Booster
            elif isinstance(m, lgb.Booster):
                booster = m
            elif hasattr(m, 'model') and hasattr(m.model, 'booster_'):
                booster = m.model.booster_
            elif hasattr(m, 'model') and hasattr(m.model, '_Booster'):
                booster = m.model._Booster
            elif hasattr(m, 'model') and isinstance(m.model, lgb.Booster):
                booster = m.model
            
            if booster:
                txt_name = p.replace(".pkl", ".txt")
                booster.save_model(txt_name)
                print(f"  -> Successfully exported to text booster: {os.path.basename(txt_name)}")
            else:
                print(f"  -> No booster attribute found! Attributes: {dir(m)}")
        except Exception as e:
            import traceback
            traceback.print_exc()
