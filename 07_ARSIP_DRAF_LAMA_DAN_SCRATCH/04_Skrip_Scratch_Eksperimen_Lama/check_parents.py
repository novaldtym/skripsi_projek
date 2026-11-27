from bs4 import BeautifulSoup

with open('templates/index.html', 'r', encoding='utf-8') as f:
    soup = BeautifulSoup(f.read(), 'html.parser')

views = ['view-dashboard', 'view-m15', 'view-proprietary', 'view-rekap', 'view-models', 'view-simulator']
for v in views:
    el = soup.find(id=v)
    if el:
        parent = el.parent.name + (f"#{el.parent.get('id')}" if el.parent.get('id') else "")
        print(f'{v}: Parent is {parent}, Tag: {el.name}, Direct children: {len(list(el.children))}')
    else:
        print(f'{v}: NOT FOUND!')

