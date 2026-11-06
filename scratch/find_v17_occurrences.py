with open('Web_Dashboard_Server.py', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = [m.start() for m in re.finditer(r'SKRIPSI-65F-V17', text)]
print('Matches count:', len(matches))
for m in matches:
    print('At', m)
    print(text[max(0, m-80):min(len(text), m+200)])
    print('='*50)

