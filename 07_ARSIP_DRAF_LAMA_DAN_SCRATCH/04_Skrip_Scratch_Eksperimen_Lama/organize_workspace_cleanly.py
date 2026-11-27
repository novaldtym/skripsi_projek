# -*- coding: utf-8 -*-
"""
Reorganizes d:\SKRIPSI INFORMATIKA cleanly without breaking:
- 02_AUDIT_EKSPERIMEN_REF27 (LOCKED canonical paper package)
- Active production bots, Web Server, Laptop Sync (CORE_SYNC_FILES), or models in models_registry_full.json
- scratch/tmp (used by Auto_Logger_Forward_Testing.py)
Creates:
- 05_LAB_BACKTEST_BERSIH_ZERO_LEAKAGE/
- 06_KARANTINA_LEAKAGE_JANGAN_DIPAKAI/ (with [LEAKAGE_IN_SAMPLE]_ prefix)
- 07_ARSIP_DRAF_LAMA_DAN_SCRATCH/ (4 clean subfolders)
"""
import os, shutil

BASE = r"d:\SKRIPSI INFORMATIKA"
LAB_DIR  = os.path.join(BASE, "05_LAB_BACKTEST_BERSIH_ZERO_LEAKAGE")
LEAK_DIR = os.path.join(BASE, "06_KARANTINA_LEAKAGE_JANGAN_DIPAKAI")
ARCH_DIR = os.path.join(BASE, "07_ARSIP_DRAF_LAMA_DAN_SCRATCH")
SUB_ROOT_SCRATCH = os.path.join(ARCH_DIR, "01_Skrip_Scratch_Sementara_Root")
SUB_OLD_DOCX     = os.path.join(ARCH_DIR, "02_Draf_Skripsi_Dan_Test_Docx_Lama")
SUB_OLD_MODELS   = os.path.join(ARCH_DIR, "03_Model_Usang_NonAktif")
SUB_OLD_SCRATCH  = os.path.join(ARCH_DIR, "04_Skrip_Scratch_Eksperimen_Lama")

for d in [LAB_DIR, LEAK_DIR, SUB_ROOT_SCRATCH, SUB_OLD_DOCX, SUB_OLD_MODELS, SUB_OLD_SCRATCH]:
    os.makedirs(d, exist_ok=True)

def safe_move(src, dst):
    if not os.path.exists(src):
        return False
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.exists(dst):
        base_n, ext = os.path.splitext(dst)
        dst = f"{base_n}_dup{ext}"
    shutil.move(src, dst)
    return True

moved_counts = {"lab": 0, "leak": 0, "root_scratch": 0, "old_docx": 0, "old_models": 0, "old_scratch": 0}

# 1. Clean Zero-Leakage scripts -> 05_LAB_BACKTEST_BERSIH_ZERO_LEAKAGE/ with explicit BACKTEST_ZEROLEAK_ prefix
clean_map = [
    (os.path.join(BASE, "scratch_full_verification.py"),                     "BACKTEST_ZEROLEAK_NOV20_VERIFICATION.py"),
    (os.path.join(BASE, "scratch", "verify_paper_zero_leakage_readonly.py"), "AUDIT_ZEROLEAK_PAPER_SKRIPSI_READONLY.py"),
    (os.path.join(BASE, "scratch", "solve_walkforward_champion.py"),         "BACKTEST_ZEROLEAK_4FOLD_WALKFORWARD_ROOT_ENGINE.py"),
    (os.path.join(BASE, "scratch", "compare_audit_vs_root_engine_data.py"),  "AUDIT_COMPARE_PAPER_VS_ROOT_ENGINE_FORMULAS.py"),
    (os.path.join(BASE, "scratch", "explain_631_vs_193_gap.py"),             "AUDIT_EXPLAIN_WINDOW_AND_CAP_GAP.py"),
    (os.path.join(BASE, "scratch", "test_audit_formula_vs_root_formula_wf.py"), "BACKTEST_ZEROLEAK_4FOLD_AUDIT_VS_ROOT_FORMULA.py"),
    (os.path.join(BASE, "scratch", "lab_anti_wick_zero_leakage.py"),         "BACKTEST_ZEROLEAK_LAB_ANTIWICK.py"),
    (os.path.join(BASE, "scratch", "lab_ultimate_antiwick_adapt.py"),        "BACKTEST_ZEROLEAK_LAB_ANTIWICK_ADAPT.py"),
    (os.path.join(BASE, "scratch", "lab_varratio_ensemble.py"),              "BACKTEST_ZEROLEAK_LAB_VARRATIO_ENSEMBLE.py"),
    (os.path.join(BASE, "scratch", "lab_oof_meta_ev_champion.py"),           "BACKTEST_ZEROLEAK_LAB_OOF_METAEV.py"),
    (os.path.join(BASE, "scratch", "audit_live_nov25.py"),                   "AUDIT_LIVE_MT5_DEALS_NOV25.py"),
    (os.path.join(BASE, "scratch", "verify_leakage_vs_unseen_truth.py"),     "AUDIT_LEAKAGE_VS_TRUE_UNSEEN_TRUTH.py"),
]
for src, new_name in clean_map:
    if safe_move(src, os.path.join(LAB_DIR, new_name)):
        moved_counts["lab"] += 1

# 2. Quarantine Leaked Scripts -> 06_KARANTINA_LEAKAGE_JANGAN_DIPAKAI/
leaked_files = [
    "audit_strict_zero_lookahead_pnl.py",
    "auditor_certified_rigorous_test.py",
    "test_market_order_loosened_gates.py",
    "search_best_pro_method_ref27.py",
    "register_pro_v27.py",
    "benchmark_oos_apple_to_apple.py",
    "benchmark_apple_to_apple.py",
    "test_trailing_stop_oos_proper.py",
    "test_trailing_stop_oos.py",
    "market_order_loosened_results.json",
    "pro_search_results_ref27.json",
    "LEDGER_LENGKAP_PILIHAN_A_AUDITOR_CERTIFIED.csv",
    "exact_counts_and_super_results.json",
    "harvest_80pct_accuracy_pure_ml.py",
    "high_wr_high_pnl_pure_ml.json",
    "run_thorough_aggressive_comparison.py",
    "test_aggressive_modes.py",
    "hasil_simulasi_mode_agresif.json",
    "find_higher_pnl_and_exact_counts.py",
    "find_highest_winrate_and_2x_ratio.py",
    "top_high_winrate_candidates.json",
    "solve_high_wr_and_high_rr_sync.py",
    "eval_both_pilihan_a.py",
    "compare_margin_lgbm_vs_ensemble.py",
    "view_limit_search.py",
    "view_pro_search.py",
    "summarize_loosened.py",
    "test_mg05_grid.py",
    "print_super_results.py",
]
for fn in leaked_files:
    src = os.path.join(BASE, "scratch", fn)
    if safe_move(src, os.path.join(LEAK_DIR, f"[LEAKAGE_IN_SAMPLE]_{fn}")):
        moved_counts["leak"] += 1

# 3. Root temporary scratch_* files -> 07_ARSIP_DRAF_LAMA_DAN_SCRATCH/01_Skrip_Scratch_Sementara_Root
for fn in os.listdir(BASE):
    fp = os.path.join(BASE, fn)
    if os.path.isfile(fp) and fn.startswith("scratch_"):
        if safe_move(fp, os.path.join(SUB_ROOT_SCRATCH, fn)):
            moved_counts["root_scratch"] += 1

# 4. Root obsolete test/draft docx & dumps -> 07_ARSIP_DRAF_LAMA_DAN_SCRATCH/02_Draf_Skripsi_Dan_Test_Docx_Lama
old_docx_files = [
    "test_clean_bb_eqs.docx", "test_clean_eq.docx", "test_clean_eq_logic.py",
    "test_clean_template.docx", "test_copy_elem.docx", "test_copy_math.docx",
    "test_element_copy.py", "test_fixed.npz", "test_fix_eq.py", "test_flowchart.png",
    "test_omml_equation.docx", "test_omml_num.docx", "test_patch.docx",
    "test_simple.xlsx", "test_tabs.docx", "dump_fix_docx.txt", "dump_revisi_auditor.txt",
    "BAB I – PENDAHULUAN.docx", "BAB II – TINJAUAN PUSTAKA.docx", "BAB III – METODOLOGI PENELITIAN.docx",
    "AUDIT_2.md", "AUDIT_3md.md", "AUDIT_3_2.txt", "5.2 VS 5.3_AUDITOR_D_UNTUK_PENULISAN_SKRIPSI.md",
]
for fn in old_docx_files:
    if safe_move(os.path.join(BASE, fn), os.path.join(SUB_OLD_DOCX, fn)):
        moved_counts["old_docx"] += 1

# 5. Root unreferenced legacy model artifacts -> 07_ARSIP_DRAF_LAMA_DAN_SCRATCH/03_Model_Usang_NonAktif
protected_models = {
    "model_m15_skripsi_v27.pkl",
    "model_m15_pro_v27.pkl",
    "model_m15_pro_v28.pkl",
    "model_m15_skripsi_v25.pkl",
    "model_m15_pro_v26.pkl",
    "model_m15_pro_73f_real_macro_v20.pkl",
    "model_m15_pro_73f_real_macro_v20.npz",
    "model_m15_pro_73f_real_macro_v20.json",
    "model_m15_pro_79f_slanted_v21.npz",
    "model_m15_pro_79f_quant_trader_v23.pkl",
    "model_m15_pro_79f_quant_trader_v23.npz",
    "model_m15_skripsi_65f_real_macro_v19.pkl",
    "model_m15_skripsi_65f_real_macro_v19.npz",
    "model_m15_pro_77_features_meta.pkl",
}
for fn in os.listdir(BASE):
    fp = os.path.join(BASE, fn)
    if os.path.isfile(fp) and fn.startswith("model_") and fn not in protected_models:
        if safe_move(fp, os.path.join(SUB_OLD_MODELS, fn)):
            moved_counts["old_models"] += 1

# 6. Remaining temporary files inside scratch/ (KEEP scratch/tmp/ intact!) -> 07_ARSIP_DRAF_LAMA_DAN_SCRATCH/04_Skrip_Scratch_Eksperimen_Lama
scratch_root = os.path.join(BASE, "scratch")
for fn in os.listdir(scratch_root):
    if fn in ("tmp", "__pycache__", "organize_workspace_cleanly.py"):
        continue
    fp = os.path.join(scratch_root, fn)
    if os.path.isfile(fp):
        if safe_move(fp, os.path.join(SUB_OLD_SCRATCH, fn)):
            moved_counts["old_scratch"] += 1

print("CLEANUP SUMMARY:", moved_counts)
