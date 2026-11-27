with open('static/app.js', encoding='utf-8') as f:
    text = f.read()

lines = text.split('\n')
for i, l in enumerate(lines):
    if 'pro-dash' in l or 'pro_dash' in l or '575.34' in l or '75.34' in l:
        print(f"{i+1}: {l.strip()[:120]}")
