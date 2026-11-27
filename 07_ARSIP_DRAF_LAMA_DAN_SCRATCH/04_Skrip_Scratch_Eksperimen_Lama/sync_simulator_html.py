import os

src_file = r"d:\SKRIPSI INFORMATIKA\visual_trade_simulator.html"
dst_file = r"d:\SKRIPSI INFORMATIKA\templates\simulator.html"

with open(src_file, 'r', encoding='utf-8') as f:
    content = f.read()

# Pastikan script tag menggunakan path yang benar untuk web server Flask
content = content.replace('src="lightweight-charts.standalone.production.js"', 'src="/lightweight-charts.standalone.production.js"')
content = content.replace('src="visual_trade_sim_data.js"', 'src="/visual_trade_sim_data.js"')
content = content.replace('src="live_trades_28_sim_data.js"', 'src="/live_trades_28_sim_data.js"')

with open(dst_file, 'w', encoding='utf-8') as f:
    f.write(content)

print(f"✅ Successfully copied and adapted {src_file} to {dst_file} ({len(content)} chars)")
