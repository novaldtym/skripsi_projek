with open('d:/SKRIPSI INFORMATIKA/ref25_ref26_engine.py', 'r', encoding='utf-8') as f:
    text = f.read()

idx = text.find('class SingleStageScaleInvBundle')
if idx != -1:
    print(text[idx:idx+2500])
