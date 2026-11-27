import docx
import re
from docx.oxml import parse_xml

W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

src = docx.Document('d:/SKRIPSI INFORMATIKA/01_DOKUMEN_SKRIPSI/Naskah_Draf_Utama/DRAF_LENGKAP_BAB_1_2_3_SKRIPSI_65_FITUR_FIX.docx')

cleaned_count = 0
for idx, elem in enumerate(src._body._element):
    if elem.tag.split('}')[-1] != 'p':
        continue
    full_text = ''.join(elem.itertext())
    has_eq_num = bool(re.search(r'\([1-5]\.\d+\)', full_text))
    pPr = elem.pPr
    
    # check tabs
    tabs = list(pPr.iter(f"{W_NS}tabs")) if pPr is not None else []
    
    if has_eq_num or tabs:
        cleaned_count += 1
        # 1. Clean tabs in pPr
        if pPr is not None:
            for old_t in tabs:
                pPr.remove(old_t)
            new_tabs = parse_xml('<w:tabs xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:tab w:val="center" w:pos="4392"/><w:tab w:val="right" w:pos="8784"/></w:tabs>')
            pPr.append(new_tabs)
        
        # 2. Prepend tab run if not present
        non_pPr_children = [c for c in elem if c.tag != f"{W_NS}pPr"]
        if non_pPr_children:
            first_c = non_pPr_children[0]
            first_has_tab = bool(list(first_c.iter(f"{W_NS}tab"))) or ('\t' in ''.join(first_c.itertext()))
            if not first_has_tab:
                tab_run = parse_xml('<w:r xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:tab/></w:r>')
                # insert before first non-pPr child
                first_c.addprevious(tab_run)
                
        # 3. Clean dots and ensure tab before (X.X)
        for r in elem.iter(f"{W_NS}r"):
            for t in r.iter(f"{W_NS}t"):
                if t.text:
                    t.text = re.sub(r'\.{2,}', '', t.text)
                    if re.search(r'\([1-5]\.\d+\)', t.text):
                        t.text = t.text.strip()
                        has_tab_in_r = bool(list(r.iter(f"{W_NS}tab")))
                        if not has_tab_in_r and not t.text.startswith('\t'):
                            t.text = '\t' + t.text

print(f"Total equations processed and cleaned: {cleaned_count}")

sample_indices = [61, 75, 76, 94, 95, 96, 98, 99, 109, 111, 115, 124, 131, 241, 303, 321, 332, 334, 336]
for i in sample_indices:
    if i < len(src.paragraphs):
        p = src.paragraphs[i]
        print(f"P{i:3d}: text={repr(p.text[:60])} tabs={[(t.position.inches, str(t.alignment)) for t in p.paragraph_format.tab_stops]}")
