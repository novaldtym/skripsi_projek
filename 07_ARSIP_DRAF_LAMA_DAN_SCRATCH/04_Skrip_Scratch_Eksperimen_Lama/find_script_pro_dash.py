with open('templates/index.html', encoding='utf-8') as f:
    text = f.read()

import re
scripts = re.findall(r'<script.*?</script>', text, re.DOTALL)
print(f"Total script tags: {len(scripts)}")
for idx, s in enumerate(scripts):
    if 'pro-dash-balance' in s or 'pro_dash' in s or 'pro_balance' in s or 'pro-dash' in s:
        print(f"Found in script #{idx}")
        # Cari baris-baris relevan
        for line in s.split('\n'):
            if 'pro-dash-' in line:
                print("  ", line.strip())
