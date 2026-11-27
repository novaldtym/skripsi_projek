import re

HTML_PATH = r"d:\SKRIPSI INFORMATIKA\visual_trade_simulator.html"

with open(HTML_PATH, 'r', encoding='utf-8') as f:
    text = f.read()

target_block = """            const x1 = (xStart !== null) ? xStart : 0;
            const x2 = (xEnd !== null) ? xEnd : w;
            const minX = Math.min(x1, x2);
            const maxX = Math.max(x1, x2);
            const boxW = Math.max(maxX - minX, 18);
            const minY = Math.min(yUpper, yLower);
            const maxY = Math.max(yUpper, yLower);
            const boxH = Math.max(maxY - minY, 18);"""

new_block = """            // Lebar 5 lilin M15 presisi: dari batas kiri lilin t+1 hingga batas kanan lilin t+5
            const numIntervals = Math.max((box.candle_count || 5) - 1, 1);
            const barSpacing = Math.abs(xEnd - xStart) / numIntervals;
            const minX = Math.min(xStart, xEnd) - (barSpacing * 0.5);
            const maxX = Math.max(xStart, xEnd) + (barSpacing * 0.5);
            const boxW = Math.max(maxX - minX, 24);

            // Tinggi mencakup keseluruhan pergerakan harga 5 lilin + level TP/SL
            const minY = Math.min(yUpper, yLower);
            const maxY = Math.max(yUpper, yLower);
            const boxH = Math.max(maxY - minY, 24);"""

assert target_block in text, "Target block not found!"
text = text.replace(target_block, new_block)

# Also update footer label text in box
text = text.replace(
    'const footerText = `⏳ 5 Candle M15 (75 Menit) | Close 75m: $${box.close_75m ? box.close_75m.toFixed(2) : \'-\'}`;',
    'const footerText = `⏳ Horizon 5 Lilin M15 (75 Menit) | Lilin +1 s/d +5 | Close: $${box.close_75m ? box.close_75m.toFixed(2) : \'-\'}`;'
)

with open(HTML_PATH, 'w', encoding='utf-8') as f:
    f.write(text)

print("Updated box boundaries in visual_trade_simulator.html successfully!")
