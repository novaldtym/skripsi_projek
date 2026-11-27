import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from Eksekusi_Otomatis_Trading_Bot import FEATURES_65
import re

with open('scratch/find_offensive_champion_model.py', 'r', encoding='utf-8') as f:
    content = f.read()

match = re.search(r'CANONICAL_65 = \[(.*?)\]', content, re.DOTALL)
lines = [x.strip() for x in match.group(1).split('\n') if x.strip()]
canonical_65 = []
for l in lines:
    parts = [p.strip().strip("'").strip('"') for p in l.split(',') if p.strip()]
    for p in parts:
        if p and p not in canonical_65:
            canonical_65.append(p)

print(f"Live Bot FEATURES_65 count: {len(FEATURES_65)}")
print(f"Trained CANONICAL_65 count: {len(canonical_65)}")
diff_count = sum(1 for a, b in zip(FEATURES_65, canonical_65) if a != b)
print(f"Positions where feature names DO NOT MATCH: {diff_count} out of 65!")

print("\n--- Side-by-Side Feature Alignment ---")
for i in range(len(FEATURES_65)):
    f_live = FEATURES_65[i]
    f_train = canonical_65[i] if i < len(canonical_65) else 'N/A'
    match_str = 'MATCH' if f_live == f_train else 'MISMATCH'
    print(f"[{i:02d}] Live: {f_live:<28} | Train: {f_train:<28} | {match_str}")
