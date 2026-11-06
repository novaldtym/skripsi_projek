import os

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
index_file = os.path.join(BASE_DIR, "templates", "index.html")

with open(index_file, "r", encoding="utf-8") as f:
    html = f.read()

v19_v20_buttons = """                        <div class="flex items-center gap-2 overflow-x-auto pb-1 scrollbar-none" id="model-selector-container">
                            <button onclick="selectModelProfile('SKRIPSI-65F-V19')" id="btn-model-SKRIPSI-65F-V19" class="model-select-btn active-model-btn flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-bold transition-all whitespace-nowrap">
                                <span class="text-base">🎓</span>
                                <div class="flex flex-col text-left">
                                    <span class="font-bold text-emerald-400">[REF-19] Skripsi 65F Boundary-Aware</span>
                                    <span class="text-[9px] opacity-80" id="pill-sub-SKRIPSI-65F-V19">0 Trade Live • Saldo $500.00</span>
                                </div>
                                <span class="ml-1 text-[9px] px-1.5 py-0.5 rounded bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">BACKBONE V19</span>
                            </button>

                            <button onclick="selectModelProfile('PRO-73F-V20')" id="btn-model-PRO-73F-V20" class="model-select-btn flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-bold transition-all whitespace-nowrap">
                                <span class="text-base">🏆</span>
                                <div class="flex flex-col text-left">
                                    <span class="font-extrabold text-amber-400">[REF-20] PRO 73F Institutional Boundary</span>
                                    <span class="text-[9px] opacity-80" id="pill-sub-PRO-73F-V20">0 Trade Live • Saldo $500.00</span>
                                </div>
                                <span class="ml-1 text-[9px] px-1.5 py-0.5 rounded bg-amber-500/20 text-amber-400 border border-amber-500/30">CHAMPION V20</span>
                            </button>"""

target_str = '<div class="flex items-center gap-2 overflow-x-auto pb-1 scrollbar-none" id="model-selector-container">'

if "btn-model-SKRIPSI-65F-V19" not in html:
    html = html.replace(target_str, v19_v20_buttons, 1)
    with open(index_file, "w", encoding="utf-8") as f:
        f.write(html)
    print("templates/index.html updated with [REF-19] and [REF-20] pills!")
else:
    print("templates/index.html already contains [REF-19]!")

