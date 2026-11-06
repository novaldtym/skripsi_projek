with open('templates/index.html', encoding='utf-8') as f:
    text = f.read()

import re
sections = re.findall(r'<section\s+id=[\'"]([^\'"]+)[\'"]', text)
print("Sections found:", sections)

for s in sections:
    pos = text.find(f'id="{s}"')
    if pos != -1:
        line_num = text[:pos].count('\n') + 1
        print(f"  - {s:25s} at line {line_num}")
