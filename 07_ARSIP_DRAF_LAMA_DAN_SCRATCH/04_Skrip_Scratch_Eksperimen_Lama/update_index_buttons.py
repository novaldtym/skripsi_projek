with open('templates/index.html', 'r', encoding='utf-8') as f:
    html = f.read()

container_start = '<div class="flex items-center gap-2 overflow-x-auto pb-1 scrollbar-none" id="model-selector-container">'
if container_start in html and 'btn-model-SKRIPSI-65F-V17' not in html:
    new_btns = '''<div class="flex items-center gap-2 overflow-x-auto pb-1 scrollbar-none" id="model-selector-container">
                            <button onclick="selectModelProfile('SKRIPSI-65F-V17')" id="btn-model-SKRIPSI-65F-V17" class="model-select-btn active-model-btn flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-bold transition-all whitespace-nowrap">
                                <span class="text-base">🎓</span>
                                <div class="flex flex-col text-left">
                                    <span class="font-bold text-emerald-400">[REF-17] Skripsi 65F Makro-Struktural</span>
                                    <span class="text-[9px] opacity-80" id="pill-sub-SKRIPSI-65F-V17">0 Trade Live • Saldo $500.00</span>
                                </div>
                                <span class="ml-1 text-[9px] px-1.5 py-0.5 rounded bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">BACKBONE V17</span>
                            </button>

                            <button onclick="selectModelProfile('PRO-73F-V18')" id="btn-model-PRO-73F-V18" class="model-select-btn flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-bold transition-all whitespace-nowrap">
                                <span class="text-base">🏆</span>
                                <div class="flex flex-col text-left">
                                    <span class="font-extrabold text-amber-400">[REF-18] PRO 73F Institutional Makro</span>
                                    <span class="text-[9px] opacity-80" id="pill-sub-PRO-73F-V18">0 Trade Live • Saldo $500.00</span>
                                </div>
                                <span class="ml-1 text-[9px] px-1.5 py-0.5 rounded bg-amber-500/20 text-amber-400 border border-amber-500/30">CHAMPION V18</span>
                            </button>'''
    html = html.replace(container_start, new_btns, 1)
    with open('templates/index.html', 'w', encoding='utf-8') as f:
        f.write(html)
    print("templates/index.html placeholder buttons updated with REF-17 and REF-18!")
else:
    print("Already updated or container_start not found!")

