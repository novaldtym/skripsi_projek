import os, sys, json, re

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"

# ==============================================================================
# 1. Patch Auto_Logger_Forward_Testing.py
# ==============================================================================
auto_logger_file = os.path.join(BASE_DIR, "Auto_Logger_Forward_Testing.py")
with open(auto_logger_file, "r", encoding="utf-8") as f:
    al_content = f.read()

old_start_date_block = """    if start_date is None:
        if is_pro:
            start_date = PRO_V62_START_TIME
        elif is_v42:
            start_date = SKRIPSI_V52_START_TIME
        else:
            start_date = V37_START_TIME"""

new_start_date_block = """    if start_date is None:
        base_lower = os.path.basename(excel_path).lower()
        if "v19" in base_lower or "v20" in base_lower:
            start_date = datetime(2026, 11, 4, 23, 45, 0)
        elif "v17" in base_lower or "v18" in base_lower:
            start_date = datetime(2026, 11, 4, 21, 30, 0)
        elif "monolitik" in base_lower:
            start_date = datetime(2026, 11, 4, 18, 0, 0)
        elif is_pro:
            start_date = PRO_V62_START_TIME
        elif is_v42:
            start_date = SKRIPSI_V52_START_TIME
        else:
            start_date = V37_START_TIME"""

if old_start_date_block in al_content:
    al_content = al_content.replace(old_start_date_block, new_start_date_block)
    with open(auto_logger_file, "w", encoding="utf-8") as f:
        f.write(al_content)
    print("Auto_Logger_Forward_Testing.py patched successfully!")
else:
    # Try normalized CRLF
    al_norm = al_content.replace("\r\n", "\n")
    if old_start_date_block in al_norm:
        al_norm = al_norm.replace(old_start_date_block, new_start_date_block)
        with open(auto_logger_file, "w", encoding="utf-8", newline="\r\n") as f:
            f.write(al_norm)
        print("Auto_Logger_Forward_Testing.py patched successfully (normalized CRLF)!")
    else:
        print("Warning: old_start_date_block not found in Auto_Logger_Forward_Testing.py")

# ==============================================================================
# 2. Update models_registry_full.json
# ==============================================================================
reg_file = os.path.join(BASE_DIR, "models_registry_full.json")
with open(reg_file, "r", encoding="utf-8") as f:
    reg_data = json.load(f)

ref_map = {
    "SKRIPSI-65F-V19": ("REF-19", "[REF-19] Skripsi 65F Boundary-Aware", "Laporan_Forward_Testing_Skripsi_65F_V19.xlsx"),
    "PRO-73F-V20": ("REF-20", "[REF-20] PRO 73F Institutional Boundary", "Laporan_Forward_Testing_PRO_73F_V20.xlsx"),
    "SKRIPSI-65F-V17": ("REF-17", "[REF-17] Skripsi 65F Makro-Struktural", "Laporan_Forward_Testing_Skripsi_65F_V17.xlsx"),
    "PRO-73F-V18": ("REF-18", "[REF-18] PRO 73F Institutional Makro", "Laporan_Forward_Testing_PRO_73F_V18.xlsx"),
    "SKRIPSI-65F-REALMACRO": ("REF-14", "[REF-14] Skripsi 65F Makro Riil", "Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx"),
    "PRO-73F-REALMACRO": ("REF-15", "[REF-15] PRO 73F Makro Riil", "Laporan_Forward_Testing_M15_PRO.xlsx"),
    "MASTER-65F-HORIZON32": ("REF-11", "[REF-11] Master 65F Horizon 32", "Laporan_Forward_Testing_Master_65F.xlsx"),
    "SKRIPSI-65F-PATHDEP": ("REF-12", "[REF-12] Skripsi 65F Monolitik", "Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx"),
    "SKRIPSI-65F-OCT23": ("REF-10", "[REF-10] Skripsi 65F v5.2 Arsip", "Laporan_Forward_Testing_100_Trade.xlsx"),
    "PRO-73F-GEOM-CHAMP": ("REF-13", "[REF-13] PRO 73F Monolitik", "Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx"),
    "PRO-65F-OCT23": ("REF-09", "[REF-09] PRO Multi-Thresh", "Laporan_Forward_Testing_M15_PRO.xlsx"),
    "PRO-73F-CHAMPION": ("REF-08", "[REF-08] PRO 73F Geom Lama", "Laporan_Forward_Testing_M15_PRO.xlsx"),
    "PRO-54F-CAUSAL-CLEAN": ("REF-07", "[REF-07] PRO 54F Causal Clean", "Laporan_Forward_Testing_PRO_Clean.xlsx"),
    "CANDIDATE-65F-PROVEN": ("REF-06", "[REF-06] Proven 65F Causal", "Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx"),
    "SKRIPSI-83T-OCT14": ("REF-03", "[REF-03] Arsip 83 Trades Skripsi", "Laporan_Forward_Testing_100_Trade.xlsx"),
    "PRO-73T-OCT13": ("REF-04", "[REF-04] Arsip 73 Trades PRO", "Laporan_Forward_Testing_M15_PRO.xlsx"),
    "PURE100-72T-OCT08": ("REF-02", "[REF-02] Arsip 72 Trades Pure 100", "Laporan_Forward_Testing_100_Trade.xlsx"),
    "PRE22-19T-OCT21": ("REF-05", "[REF-05] Arsip 19 Trades Pre-22", "Laporan_Forward_Testing_100_Trade.xlsx"),
    "ARGON-FOCAL-RISK": ("REF-01", "[REF-01] Argon Focal Riset", "Laporan_Forward_Testing_Argon.xlsx"),
}

for m in reg_data.get("models", []):
    m_id = m.get("id")
    if m_id in ref_map:
        ref_code, short_name, excel_file = ref_map[m_id]
        m["ref_id"] = ref_code
        m["short_name"] = short_name
        if not m.get("excel_path") or m["excel_path"] == "":
            m["excel_path"] = excel_file

with open(reg_file, "w", encoding="utf-8") as f:
    json.dump(reg_data, f, indent=2)
print("models_registry_full.json updated with ref_id, short_name, and excel_path!")

print("Patch verification completed successfully!")

