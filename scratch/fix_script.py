with open(r"d:\SKRIPSI INFORMATIKA\scratch\build_and_run_master_notebook_65f.py", "r", encoding="utf-8") as f:
    content = f.read()

# Replace cells.append(new_code_cell(""" with cells.append(new_code_cell(r"""
content = content.replace('cells.append(new_code_cell("""', 'cells.append(new_code_cell(r"""')
content = content.replace('cells.append(new_markdown_cell("""', 'cells.append(new_markdown_cell(r"""')

with open(r"d:\SKRIPSI INFORMATIKA\scratch\build_and_run_master_notebook_65f.py", "w", encoding="utf-8") as f:
    f.write(content)

print("Successfully replaced all triple-quoted cell strings with raw strings!")
