import re

for fname in ['Eksekusi_Otomatis_Trading_Bot.py', 'Eksekusi_Otomatis_Trading_Bot_M15_PRO.py']:
    with open(fname, 'r', encoding='utf-8') as f:
        c = f.read()

    # 1. vector copy
    c = c.replace(
        "vector_closed = df_feats[feats_to_use].iloc[-2:-1]",
        "vector_closed = df_feats[feats_to_use].iloc[-2:-1].copy()"
    )
    c = c.replace(
        "vector_live   = df_feats[feats_to_use].iloc[-1:]",
        "vector_live   = df_feats[feats_to_use].iloc[-1:].copy()"
    )
    c = c.replace(
        "vector_live = df_feats[feats_to_use].iloc[-1:]",
        "vector_live = df_feats[feats_to_use].iloc[-1:].copy()"
    )

    # 2. n_jobs=1 after joblib.load
    c = c.replace(
        "m = joblib.load(m_path)",
        "m = joblib.load(m_path)\n            try: m.set_params(n_jobs=1)\n            except Exception: pass"
    )
    c = c.replace(
        "m = joblib.load(p)",
        "m = joblib.load(p)\n                try: m.set_params(n_jobs=1)\n                except Exception: pass"
    )
    c = c.replace(
        'model = joblib.load(new_cfg["model_path"])',
        'model = joblib.load(new_cfg["model_path"])\n                                        try: model.set_params(n_jobs=1)\n                                        except Exception: pass'
    )

    with open(fname, 'w', encoding='utf-8') as f:
        f.write(c)
    print(f"Patched {fname} for contiguity and single-thread inference!")

