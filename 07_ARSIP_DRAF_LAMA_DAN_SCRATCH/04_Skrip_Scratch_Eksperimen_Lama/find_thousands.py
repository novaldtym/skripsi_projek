with open('BUKU_BESAR_ACUAN_UTAMA_SKRIPSI.md', 'r', encoding='utf-8', errors='ignore') as f:
    text = f.read()

import re
pattern = r'.{0,100}(?:ribuan|\+\$[1-9][\.,]\d{3}|\b[1-9]\.\d{3}\b(?:\s*USD)?).{0,100}'
matches = re.findall(pattern, text, re.IGNORECASE)
print(f'Matches count: {len(matches)}')
for m in matches[:25]:
    print('-', m.strip().replace('\n', ' '))
