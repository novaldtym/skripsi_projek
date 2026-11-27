with open('templates/index.html', encoding='utf-8') as f:
    text = f.read()

idx = text.find('pro-dash-balance')
while idx != -1:
    print(text[idx-50:idx+200])
    print('---')
    idx = text.find('pro-dash-balance', idx+20)
