import sys
import nbformat

sys.stdout.reconfigure(encoding='utf-8')

nb = nbformat.read('Uji_Coba_LightGBM_XAUUSD.ipynb', as_version=4)
print(f"Total cells: {len(nb.cells)}")
for idx, cell in enumerate(nb.cells):
    if cell.cell_type == 'code':
        ec = cell.get('execution_count', 'N/A')
        print(f"\n==================== CELL {idx:02d} (Exec Count: {ec}) ====================")
        first_line = cell.source.splitlines()[0] if cell.source.splitlines() else ''
        print(f"Code Preview: {first_line}")
        for o in cell.get('outputs', []):
            if o.output_type == 'stream':
                print(f"[STREAM OUTPUT ({o.name})]:\n{o.text}")
            elif o.output_type == 'display_data':
                print(f"[DISPLAY DATA]: Keys = {list(o.data.keys())}")
            elif o.output_type == 'execute_result':
                print(f"[EXECUTE RESULT]: {o.data.get('text/plain', '')[:200]}")
            elif o.output_type == 'error':
                print(f"[ERROR]: {o.ename}: {o.evalue}")
