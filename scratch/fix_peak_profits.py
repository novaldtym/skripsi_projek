with open('Eksekusi_Otomatis_Trading_Bot_M15_PRO.py', 'r', encoding='utf-8') as f:
    text = f.read()

target = 'MAGIC_M15_PRO = 155701\nLOT_SIZE = 0.01'
replacement = 'MAGIC_M15_PRO = 155701\nLOT_SIZE = 0.01\npeak_profits_pro = {}\n_last_pro_auto_sync_ts = 0\n_last_pro_active_pos_count = 0'

target_crlf = target.replace('\n', '\r\n')
replacement_crlf = replacement.replace('\n', '\r\n')

if target_crlf in text:
    text = text.replace(target_crlf, replacement_crlf, 1)
    print("Replaced CRLF")
elif target in text:
    text = text.replace(target, replacement, 1)
    print("Replaced LF")
else:
    print("Target not found!")

with open('Eksekusi_Otomatis_Trading_Bot_M15_PRO.py', 'w', encoding='utf-8') as f:
    f.write(text)

import shutil
shutil.copy2('Eksekusi_Otomatis_Trading_Bot_M15_PRO.py', 'mempermudah/Eksekusi_Otomatis_Trading_Bot_M15_PRO.py')
print("Mirrored to mempermudah")

