import sys, os
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")
os.chdir(r"d:\SKRIPSI INFORMATIKA")
import ref25_ref26_engine as eng
import joblib

m = joblib.load('model_m15_pro_v27.pkl')
print('Type:', type(m))
print('Attrs:', [a for a in dir(m) if not a.startswith('__')])
if hasattr(m, 'fcols'):
    print('Fcols count:', len(m.fcols))
    vol_feats = [f for f in m.fcols if any(k in f.lower() for k in ['atr', 'adx', 'vol', 'range', 'bb', 'width', 'regime', 'trend'])]
    print('Vol/Range features:', vol_feats)
elif hasattr(m, 'model'):
    print('Inner model:', type(m.model))
    if hasattr(m.model, 'feature_name_'):
        print('Inner features:', len(m.model.feature_name_))
