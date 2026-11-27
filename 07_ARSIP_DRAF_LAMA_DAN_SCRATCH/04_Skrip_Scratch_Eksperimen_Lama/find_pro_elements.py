with open('templates/index.html', encoding='utf-8') as f:
    text = f.read()

import re
matches = re.findall(r'id=["\'](pro-[^"\']+)["\']', text)
print('IDs starting with pro-:', sorted(list(set(matches))))

# Cari fungsi yang mengupdate card proprietary
funcs = re.findall(r'function\s+([a-zA-Z0-9_]+)\s*\(', text)
for fn in funcs:
    if 'pro' in fn.lower() or 'prop' in fn.lower() or 'summary' in fn.lower():
        print('Function:', fn)
