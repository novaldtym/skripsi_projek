# -*- coding: utf-8 -*-
import json
import re

with open('scratch_bab3_auditor.txt', 'r', encoding='utf-8') as f:
    text = f.read()

# Meta prefixes to omit
meta_prefixes = [
    '**Ganti', 'Ganti ', 'Bab III adalah',
    '**Catatan:', '**Penting:', '**Ini penting:', '**Poin yang harus',
    '**Jangan langsung', '**Perbaiki interpretasi', '**Bagian SMT',
    'Gunakan redaksi:', 'Gunakan pengantar berikut:', 'Gunakan uraian:',
    'Untuk tabel jumlah dataset', 'Untuk memperjelas pembagian',
    'DRAF NASKAH SKRIPSI LENGKAP 2(2).docx', 'Jika Bab III Anda masih'
]

raw_blocks = [b.strip() for b in text.split('\n\n') if b.strip()]

cleaned_blocks = []
for b in raw_blocks:
    if any(b.startswith(p) for p in meta_prefixes):
        continue
    # Skip markdown tables in raw text since we will inject styled docx tables
    if b.startswith('|') and '---' in b:
        continue
    cleaned_blocks.append(b)

print(f"Total cleaned blocks in Bab 3: {len(cleaned_blocks)}")

# Convert each block to item
items = []
for b in cleaned_blocks:
    if b.startswith('# **BAB III'):
        continue
    elif b.startswith('## **3.'):
        title = re.sub(r'#+\s+\*?\*?', '', b).replace('**', '').strip()
        items.append({'type': 'h2', 'text': title})
    elif b.startswith('### **3.'):
        title = re.sub(r'#+\s+\*?\*?', '', b).replace('**', '').strip()
        items.append({'type': 'h3', 'text': title})
    elif b.startswith('\\[') or b.startswith('$$'):
        form = b.replace('\\[', '').replace('\\]', '').replace('$$', '').strip()
        items.append({'type': 'formula', 'text': form})
    elif b.startswith('- ') or b.startswith('* ') or re.match(r'^[0-9]+\\?\.\s+', b):
        items.append({'type': 'bullet', 'text': b.replace('\\.', '.')})
    elif b.startswith('**') and b.endswith('**') and len(b) < 60:
        items.append({'type': 'subhead', 'text': b.replace('**', '').strip()})
    else:
        items.append({'type': 'p', 'text': b})

print(f"Total parsed items in Bab 3: {len(items)}")

# Now segment items based on anchors:
# seg_3a: up to before '3.4.2 Geometri Candlestick'
# seg_3b: '3.4.2 Geometri Candlestick' up to before '3.6.1 Perhitungan Geometri Candlestick'
# seg_3c: '3.6.1 Perhitungan Geometri Candlestick' up to before '3.7 Pemodelan dan Pelatihan'
# seg_3d: '3.7 Pemodelan' up to before '3.7.2 Konfigurasi LightGBM Tuned'
# seg_3e: '3.7.2 Konfigurasi LightGBM Tuned' up to before '3.7.3'
# seg_3f: '3.7.3' up to end of auditor text (3.10)

def find_item_idx(items, heading_prefix):
    for i, it in enumerate(items):
        if it['type'] in ('h2', 'h3') and it['text'].startswith(heading_prefix):
            return i
    return -1

idx_342 = find_item_idx(items, '3.4.2')
idx_361 = find_item_idx(items, '3.6.1')
idx_370 = find_item_idx(items, '3.7 Pemodelan')
idx_372 = find_item_idx(items, '3.7.2')
idx_373 = find_item_idx(items, '3.7.3')

print(f"Indices: 3.4.2={idx_342}, 3.6.1={idx_361}, 3.7.0={idx_370}, 3.7.2={idx_372}, 3.7.3={idx_373}")

seg_3a = items[:idx_342]
seg_3b = items[idx_342:idx_361]
seg_3c = items[idx_361:idx_370]
seg_3d = items[idx_370:idx_372]
seg_3e = items[idx_372:idx_373] if idx_373 != -1 else items[idx_372:]
seg_3f = items[idx_373:] if idx_373 != -1 else []

print(f"Segment lengths: 3A={len(seg_3a)}, 3B={len(seg_3b)}, 3C={len(seg_3c)}, 3D={len(seg_3d)}, 3E={len(seg_3e)}, 3F={len(seg_3f)}")

segments = {
    'seg_3a': seg_3a,
    'seg_3b': seg_3b,
    'seg_3c': seg_3c,
    'seg_3d': seg_3d,
    'seg_3e': seg_3e,
    'seg_3f': seg_3f
}

with open('scratch_b3_segments.json', 'w', encoding='utf-8') as out:
    json.dump(segments, out, indent=2, ensure_ascii=False)

print("Saved scratch_b3_segments.json successfully.")
