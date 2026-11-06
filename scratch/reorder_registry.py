import json, os

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
reg_file = os.path.join(BASE_DIR, "models_registry_full.json")

with open(reg_file, "r", encoding="utf-8") as f:
    d = json.load(f)

models = d.get("models", [])
v19 = next((m for m in models if m.get("id") == "SKRIPSI-65F-V19"), None)
v20 = next((m for m in models if m.get("id") == "PRO-73F-V20"), None)

others = [m for m in models if m.get("id") not in ["SKRIPSI-65F-V19", "PRO-73F-V20"]]
new_models = []
if v19: new_models.append(v19)
if v20: new_models.append(v20)
new_models.extend(others)

d["models"] = new_models

with open(reg_file, "w", encoding="utf-8") as f:
    json.dump(d, f, indent=2)

print("models_registry_full.json reordered: V19 and V20 are at the very front!")

