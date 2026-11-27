import json, os

for reg_name in ["models_registry_full.json", "models_registry.json"]:
    if not os.path.exists(reg_name):
        continue
    with open(reg_name, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    modified = False
    for m in data.get("models", []):
        if m.get("id") == "PRO-65F-OCT23":
            m["excel_path"] = "Laporan_Forward_Testing_M15_PRO_Arsip_65F.xlsx"
            modified = True
            print(f"Updated {m.get('id')} excel_path in {reg_name}")
        elif m.get("id") == "PRO-73T-OCT13":
            m["excel_path"] = "Laporan_Forward_Testing_M15_PRO_Arsip_73T.xlsx"
            modified = True
            print(f"Updated {m.get('id')} excel_path in {reg_name}")
        elif m.get("id") == "PRO-73F-CHAMPION" and m.get("status") == "ARCHIVED":
            m["excel_path"] = "Laporan_Forward_Testing_M15_PRO_Arsip_73F.xlsx"
            modified = True
            print(f"Updated {m.get('id')} excel_path in {reg_name}")
        elif m.get("id") == "PRO-73F-REALMACRO" and m.get("status") == "ARCHIVED":
            m["excel_path"] = "Laporan_Forward_Testing_M15_PRO_Arsip_RealMacro.xlsx"
            modified = True
            print(f"Updated {m.get('id')} excel_path in {reg_name}")

    if modified:
        with open(reg_name, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        print(f"Successfully saved {reg_name}")
