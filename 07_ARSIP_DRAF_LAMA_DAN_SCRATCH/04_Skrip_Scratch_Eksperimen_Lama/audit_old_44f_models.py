# -*- coding: utf-8 -*-
import json, os, glob, re, sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

base = r"d:\SKRIPSI INFORMATIKA"
mr = json.load(open(os.path.join(base, "models_registry_full.json"), encoding="utf-8"))
print("=== REGISTRY MODELS REF-01..15 ===")
for m in mr.get("models", []):
    rid = str(m.get("ref_id", ""))
    if any(rid == f"REF-{i:02d}" for i in range(1, 16)) or "54" in str(m.get("id")) or "44" in str(m.get("id")):
        kvals = {k: v for k, v in m.items() if k not in ("features", "feature_list", "trade_history", "trades", "equity_curve", "equity_data")}
        print(f"\n[{rid}] {m.get('id')} | feats={m.get('features_count')}")
        for k, v in kvals.items():
            s = str(v)
            if len(s) > 260: s = s[:260] + "..."
            print(f"  {k}: {s}")

print("\n=== SEARCH BUKU_BESAR FOR 44F / 50F / 54F / ~$300 ===")
bb = open(os.path.join(base, "BUKU_BESAR_ACUAN_UTAMA_SKRIPSI.md"), encoding="utf-8").read().splitlines()
for i, l in enumerate(bb, 1):
    if re.search(r"(44\s*[fF]|44\s+fitur|54\s*[fF]|50\s*[fF]|3\d{2}\.\d{2}|REF-07|REF-MDL-01|PRO-ZERO-54F|causal_clean)", l):
        print(f"  BB L{i}: {l[:170]}")

print("\n=== CHECK OLD TRAINERS FOR LEAKAGE & ~$300 OOS ===")
for fn in [
    "train_and_save_final_50_features_model.py",
    "causal_clean_features.py",
    "train_and_save_final_65_features_model.py",
    "train_master_model_production.py",
    "train_and_save_pro_77_features.py",
    "train_and_save_pro_v54_master_77_features.py",
    "retrain_and_deploy_both_triple_barrier_models.py",
]:
    p = os.path.join(base, fn)
    if os.path.exists(p):
        txt = open(p, encoding="utf-8", errors="replace").read()
        lines = txt.splitlines()
        leaks = [f"L{i}:{l.strip()[:120]}" for i, l in enumerate(lines, 1)
                 if any(w in l for w in ["bfill", "shift(-", "center=True", "train_test_split", "iloc[-", ".max()", ".min()"])
                 and ("bfill" in l or "shift(-" in l or "center=True" in l)]
        print(f"\n{fn} ({len(lines)}L): leaks_found={len(leaks)}")
        for lk in leaks[:8]:
            print("   LEAK?", lk)

