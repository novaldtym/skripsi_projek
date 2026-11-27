with open('Eksekusi_Otomatis_Trading_Bot.py', 'r', encoding='utf-8', errors='ignore') as f:
    text = f.read()

import re
# Find list of features in the script
for line in text.split('\n'):
    if 'FEATURE_NAMES' in line or 'CANONICAL_FEATURES' in line or 'FEATURES' in line:
        print(line[:100])

# search for slanted or slope in python files
import glob
print("\n--- Searching for 'slanted' or 'slope' in python files ---")
for pyfile in glob.glob('*.py'):
    with open(pyfile, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()
        if 'slanted' in content.lower() or 'slope' in content.lower():
            print(f"Found in {pyfile}:")
            for l in content.split('\n'):
                if any(w in l.lower() for w in ['slanted', 'slope', 'channel_slope', 'reg_slope']):
                    print("   ", l.strip()[:100])
