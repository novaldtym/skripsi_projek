import sys
import nbformat

with open('02_RISET_DAN_AUDIT_MODEL/Eksperimen_Scratch_Scripts/notebook_output_dump_utf8.txt', 'w', encoding='utf-8') as out:
    nb = nbformat.read('Uji_Coba_LightGBM_XAUUSD.ipynb', as_version=4)
    out.write(f"Total cells: {len(nb.cells)}\n")
    for idx, cell in enumerate(nb.cells):
        if cell.cell_type == 'code':
            ec = cell.get('execution_count', 'N/A')
            out.write(f"\n==================== CELL {idx:02d} (Exec Count: {ec}) ====================\n")
            first_line = cell.source.splitlines()[0] if cell.source.splitlines() else ''
            out.write(f"Code Preview: {first_line}\n")
            for o in cell.get('outputs', []):
                if o.output_type == 'stream':
                    out.write(f"[STREAM OUTPUT ({o.name})]:\n{o.text}\n")
                elif o.output_type == 'display_data':
                    out.write(f"[DISPLAY DATA]: Keys = {list(o.data.keys())}\n")
                elif o.output_type == 'execute_result':
                    out.write(f"[EXECUTE RESULT]: {o.data.get('text/plain', '')[:200]}\n")
                elif o.output_type == 'error':
                    out.write(f"[ERROR]: {o.ename}: {o.evalue}\n")
