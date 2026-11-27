import sys, os, json, openpyxl
from datetime import datetime

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"

# 1. Inspect models in models_registry_full.json
reg_path = os.path.join(BASE_DIR, "models_registry_full.json")
with open(reg_path, "r", encoding="utf-8") as f:
    registry = json.load(f)

print(f"Total models in registry: {len(registry.get('models', []))}")
for m in registry.get("models", []):
    m_id = m.get("id", "")
    m_name = m.get("name", "")
    m_excel = m.get("excel_path", "")
    trades = m.get("total_trades", 0)
    bal = m.get("current_balance", 500.0)
    print(f"[{m_id:<24}] {m_name:<50} | Excel: {m_excel:<45} | Trd: {trades} | Bal: ${bal:.2f}")

