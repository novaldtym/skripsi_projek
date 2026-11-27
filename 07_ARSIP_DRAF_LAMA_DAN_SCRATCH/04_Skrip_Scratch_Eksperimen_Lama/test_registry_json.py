import json, os

# Test models_registry_full.json
reg_path = "models_registry_full.json"
if os.path.exists(reg_path):
    with open(reg_path, encoding="utf-8") as f:
        data = json.load(f)
    print("models_registry_full.json is valid JSON!")
    print(f"Total models: {len(data.get('models', []))}")
    print(f"Active skripsi: {data.get('active_skripsi_model_id')}")
    print(f"Active pro: {data.get('active_pro_model_id')}")
else:
    print("models_registry_full.json NOT FOUND!")

