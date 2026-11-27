import json

with open("models_registry_full.json", encoding="utf-8") as f:
    data = json.load(f)

matrix = data.get("comparative_matrix", [])
print(f"Total matrix items: {len(matrix)}")
if matrix:
    print("First item keys:", matrix[0].keys())
    print("First item:", matrix[0])
    # Check for missing keys across all items
    for idx, item in enumerate(matrix):
        for k in ['v5_decision', 'v6_decision', 'v7_decision', 'trade_no', 'orig_res']:
            if k not in item or item[k] is None:
                print(f"Item #{idx} missing or None for key '{k}'!")

