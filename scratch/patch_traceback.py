with open('Eksekusi_Otomatis_Trading_Bot.py', 'r', encoding='utf-8') as f:
    c = f.read()

if 'import traceback' not in c:
    c = c.replace('import warnings', 'import warnings\nimport traceback')

old_err = 'log_m15(f"Error loop M15 Kanonikal: {e}")'
new_err = 'log_m15(f"Error loop M15 Kanonikal: {e}\\n{traceback.format_exc()}")'
c = c.replace(old_err, new_err)

with open('Eksekusi_Otomatis_Trading_Bot.py', 'w', encoding='utf-8') as f:
    f.write(c)

print("Traceback patch applied successfully!")

