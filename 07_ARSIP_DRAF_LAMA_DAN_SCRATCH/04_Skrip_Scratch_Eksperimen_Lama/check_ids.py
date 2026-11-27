with open('templates/index.html', 'r', encoding='utf-8') as f:
    html = f.read()

ids = [
    'header-pro-engine-badge', 'header-pro-engine-name', 'header-skripsi-engine-badge',
    'header-skripsi-engine-name', 'model-selector-container', 'model-trades-tbody',
    'model-matrix-tbody', 'model-profile-badge', 'model-profile-id', 'model-profile-title',
    'model-profile-desc', 'subtab-count-history', 'view-models', 'view-rekap', 'rekap-trades-tbody'
]
for i in ids:
    found = f'id="{i}"' in html or f"id='{i}'" in html
    print(f'ID {i}:', 'FOUND' if found else 'NOT FOUND')

