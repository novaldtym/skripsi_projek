import os
import re
import sys
import unicodedata
import zipfile
from lxml import etree
from docx import Document

BASE = r"d:\SKRIPSI INFORMATIKA"
BACKUP_DOCX = os.path.join(BASE, r"01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF NASKAH SKRIPSI LENGKAP bersih_BACKUP_PRA_REF31.docx")
TARGET_DOCX = os.path.join(BASE, r"01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF NASKAH SKRIPSI LENGKAP bersih.docx")
sys.path.insert(0, BASE)
import ref31_engine as r31

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
NS = {"w": W_NS, "m": M_NS}


def full_para_text(p_elem):
    """Extract concatenated w:t and m:t text inside a paragraph element."""
    parts = []
    for node in p_elem.iter():
        if node.tag == f"{{{W_NS}}}t" and node.text:
            parts.append(node.text)
        elif node.tag == f"{{{M_NS}}}t" and node.text:
            parts.append(node.text)
        elif node.tag == f"{{{W_NS}}}tab":
            parts.append("\t")
    return "".join(parts)


def extract_omath_text(omath_elem):
    return "".join(n.text for n in omath_elem.iter() if n.tag == f"{{{M_NS}}}t" and n.text)


def check_zip_xml(path):
    bad = []
    with zipfile.ZipFile(path, "r") as zf:
        for name in zf.namelist():
            if name.endswith(".xml") or name.endswith(".rels"):
                try:
                    etree.fromstring(zf.read(name))
                except Exception as e:
                    bad.append((name, str(e)))
    return bad


def main():
    print("=== 1. XML WELL-FORMEDNESS CHECK ===")
    bad_xml = check_zip_xml(TARGET_DOCX)
    print(f"Corrupt XML parts: {len(bad_xml)}")
    for name, err in bad_xml:
        print("  ERR:", name, err)

    doc_bak = Document(BACKUP_DOCX)
    doc_new = Document(TARGET_DOCX)

    print("\n=== 2. STRUCTURAL INVARIANTS ===")
    print(f"Paragraphs: backup={len(doc_bak.paragraphs)} new={len(doc_new.paragraphs)}")
    print(f"Tables:     backup={len(doc_bak.tables)} new={len(doc_new.tables)}")
    print(f"Sections:   backup={len(doc_bak.sections)} new={len(doc_new.sections)}")
    for i, (sb, sn) in enumerate(zip(doc_bak.sections, doc_new.sections)):
        mb = (sb.top_margin.cm, sb.left_margin.cm, sb.bottom_margin.cm, sb.right_margin.cm)
        mn = (sn.top_margin.cm, sn.left_margin.cm, sn.bottom_margin.cm, sn.right_margin.cm)
        print(f"  Sec {i} margins cm (T,L,B,R): bak={[round(x,2) for x in mb]} new={[round(x,2) for x in mn]}")

    # Drawings check
    def get_drawings(doc):
        out = []
        for idx, p in enumerate(doc.paragraphs):
            cnt = len(p._element.findall(f".//{{{W_NS}}}drawing"))
            if cnt:
                out.append((idx, cnt))
        return out

    dr_bak = get_drawings(doc_bak)
    dr_new = get_drawings(doc_new)
    print(f"Drawings match: {dr_bak == dr_new} | bak={dr_bak} | new={dr_new}")

    # Headings check
    def get_headings(doc):
        out = []
        for idx, p in enumerate(doc.paragraphs):
            sname = p.style.name if p.style else ""
            if sname.startswith("Heading"):
                out.append((idx, sname, full_para_text(p._element).strip()))
        return out

    h_bak = get_headings(doc_bak)
    h_new = get_headings(doc_new)
    print(f"Headings count: bak={len(h_bak)} new={len(h_new)}")
    for hb, hn in zip(h_bak, h_new):
        if hb != hn:
            print(f"  HEADING DIFF: bak={hb} -> new={hn}")

    # Fields check
    def get_field_paras(doc):
        out = []
        for idx, p in enumerate(doc.paragraphs):
            if p._element.findall(f".//{{{W_NS}}}fldChar") or p._element.findall(f".//{{{W_NS}}}instrText"):
                out.append((idx, full_para_text(p._element).strip()[:80]))
        return out

    f_bak = get_field_paras(doc_bak)
    f_new = get_field_paras(doc_new)
    print(f"Field paragraphs: bak={len(f_bak)} new={len(f_new)}")
    bak_f_idxs = {x[0] for x in f_bak}
    new_f_idxs = {x[0] for x in f_new}
    if bak_f_idxs != new_f_idxs:
        print(f"  Missing field indices: {sorted(bak_f_idxs - new_f_idxs)}")
        print(f"  Added field indices:   {sorted(new_f_idxs - bak_f_idxs)}")

    print("\n=== 3. STALE TERMS / NUMBERS REGEX SCAN ===")
    stale_patterns = [
        ("65 fitur", r"\b65\s+fitur\b"),
        ("97 fitur (aktif/usulan, bukan pembanding terdahulu)", r"(?<!rancangan awal )(?<!versi )(?<!arsitektur )(?<!terdahulu )(?<!konfigurasi )\b97\s+fitur\b(?! terdahulu)(?! sebelumnya)(?! lama)"),
        ("56.205", r"56[.,]205"),
        ("51.061", r"51[.,]061"),
        ("7.450 / 7.500", r"7[.,](?:450|500)\b"),
        ("35.000", r"35[.,]000"),
        ("50.000", r"50[.,]000"),
        ("70%", r"\b70\s*%"),
        ("66,95 / 66,88", r"66[.,](?:95|88)"),
        ("0,7410 / 0,6120 / 0,2085", r"0[.,](?:7410|6120|2085)"),
        ("t+5", r"\bt\+5\b"),
        ("purging 10 bar", r"(?:purg\w*|embargo)\s*(?:sepanjang|sejauh|sebesar|=|:)?\s*10\s*bar"),
        ("18,5 ms", r"18[.,]5\s*ms"),
        ("44.98", r"44[.,]98"),
        ("SL Cap", r"\bSL\s+Cap\b"),
        ("QuantLGB / v5.2", r"QuantLGB|v5\.2"),
        ("Is_NFP / Is_CPI / Is_FOMC", r"Is_(?:NFP|CPI|FOMC)"),
        ("old feature names", r"\b(?:FVG_Bull|OB_Bull|SMT_Divergence|Ret_DXY_M15|Dist_EMA50_H1|Dist_EMA200_H4|RSI14_M15)\b"),
        ("300 pohon / M=300", r"300\s+pohon|\bM\s*=\s*300\b"),
        ("ketiga rumusan", r"ketiga\s+rumusan|tiga\s+rumusan|ketiga\s+tujuan"),
        ("typo Informatikai", r"Informatikai"),
        ("raw latex delimiters", r"\\\(|\\\)|\\\[|\\\]|\$\$"),
        ("isolated tau", r"\btau\b"),
        ("0.10 x 0.3200", r"0[.,]10\s*[×x]\s*0[.,]3200"),
        ("305 candle", r"305\s+candle"),
        ("After candle (old)", r"After\s+candle\b(?! closure)"),
        ("forward testing", r"forward\s+testing"),
        ("Reg_lambda = 2,0", r"(?:Reg_lambda|reg_lambda)\s*=\s*2[.,]0"),
        ("trailing double dots ..", r"(?<!\.)\.\.(?!\.)(?!\d)"),
        ("unrendered markdown **", r"\*\*"),
        ("OMML literal backslash _", r"\\_"),
        # Stage-3 Audit & Sim C Consistency Patterns
        ("claim probabilitas terkalibrasi", r"probabilitas\s+terkalibrasi"),
        ("phantom cite Hafizh", r"\bHafizh\b"),
        ("wrong spread $1.35/oz", r"\$1[.,]35\s*/\s*oz"),
        ("old 50x Coin-Flip", r"50x\s+Coin-?Flip"),
        ("old Z=+2,67", r"Z\s*=\s*\+?2[.,]67"),
        ("old SimA +1.696,02 (utama)", r"1[.,]696[.,]02"),
        ("old slice 7,408e-08", r"7[.,]408e-08"),
        ("old unseen 339 only Nov20-26", r"339\s+bar\s+unseen\s+20[–-]26"),
        ("overclaim zero leakage", r"zero\s+leakage\s+(?:terbukti|mutlak)"),
        ("overclaim membuktikan signifikansi", r"membuktikan\s+signifikansi"),
        ("overclaim mengungguli seluruh metrik", r"mengungguli\s+(?:pada\s+)?seluruh\s+metrik"),
        ("overclaim sempurna", r"(?<!keterkalibrasian )(?<!jika )\bsempurna\b"),
    ]

    hits = []
    for idx, p in enumerate(doc_new.paragraphs):
        txt = full_para_text(p._element)
        for label, pat in stale_patterns:
            m = re.search(pat, txt, flags=re.IGNORECASE)
            if m:
                hits.append(("P", idx, label, m.group(0), txt.strip()[:140]))

    for ti, tbl in enumerate(doc_new.tables):
        for ri, row in enumerate(tbl.rows):
            for ci, cell in enumerate(row.cells):
                txt = cell.text
                for label, pat in stale_patterns:
                    m = re.search(pat, txt, flags=re.IGNORECASE)
                    if m:
                        hits.append(("T", ti, ri, ci, label, m.group(0), txt.strip()[:120]))

    print(f"Total regex hits: {len(hits)}")
    for h in hits:
        print("  HIT:", h)

    print("\n=== 4. OMML EQUATIONS AUDIT ===")
    omath_paras = []
    for idx, p in enumerate(doc_new.paragraphs):
        omaths = p._element.findall(f".//{{{M_NS}}}oMath")
        if omaths:
            texts = [extract_omath_text(o) for o in omaths]
            full_t = full_para_text(p._element).strip()
            omath_paras.append((idx, len(omaths), texts, full_t))
    print(f"Paragraphs with <m:oMath>: {len(omath_paras)}")
    for idx, cnt, texts, full_t in omath_paras:
        empty_flag = any(not t.strip() for t in texts)
        # Check trailing equation number
        m_num = re.search(r"\((\d+\.\d+)\)\s*$", full_t)
        eq_num = m_num.group(1) if m_num else "NO_NUM"
        preview = " | ".join(texts)[:90]
        flag = "EMPTY!" if empty_flag else "OK"
        print(f"  P{idx:03d} [{eq_num}] ({cnt}x) {flag}: {preview}")

    print("\n=== 5. TABLE DIMENSIONS & 67-FEATURE SYNC ===")
    for ti, tbl in enumerate(doc_new.tables):
        print(f"  Table {ti:2d}: {len(tbl.rows)}x{len(tbl.columns)} | header={[c.text.strip()[:25] for c in tbl.rows[0].cells]}")

    t1 = doc_new.tables[1]
    t1_feats = [t1.rows[r].cells[1].text.strip() for r in range(1, len(t1.rows))]
    core_feats = list(r31.CORE_67_COLS)
    print(f"Table 1 feature count={len(t1_feats)} | r31.CORE_67_COLS={len(core_feats)}")
    print(f"Exact set match: {set(t1_feats) == set(core_feats)}")
    if set(t1_feats) != set(core_feats):
        print("  In T1 not engine:", set(t1_feats) - set(core_feats))
        print("  In engine not T1:", set(core_feats) - set(t1_feats))

    # Check alphabetical order of citations (skip heading P595 after +1 Kesimpulan para)
    dp_list = []
    dp_start = next((i for i, p in enumerate(doc_new.paragraphs) if p.text.strip() == "DAFTAR PUSTAKA"), 594)
    for idx in range(dp_start, len(doc_new.paragraphs)):
        t = full_para_text(doc_new.paragraphs[idx]._element).strip()
        if t:
            dp_list.append((idx, t))
            print(f"  P{idx}: {t[:105]}")
    cites = [x[1] for x in dp_list if x[0] > dp_start]
    sorted_cites = sorted(cites, key=lambda s: unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii").lower())
    print(f"Daftar Pustaka A-Z sorted: {cites == sorted_cites} ({len(cites)} entries)")

    print("\n=== 6B. CITATION VS DAFTAR PUSTAKA CROSS-CHECK ===")
    body_text = "\n".join(full_para_text(doc_new.paragraphs[i]._element) for i in range(180, dp_start))
    # Extract all "(Author..., YYYY)" and "Author... (YYYY)" patterns in body
    cite_refs = set()
    for m in re.finditer(r"\(([A-Z][A-Za-zÀ-ÿ'&\-\s.,]+?,\s*(?:19|20)\d{2}[a-z]?)\)", body_text):
        for chunk in m.group(1).split(";"):
            cm_m = re.search(r"([A-Z][A-Za-zÀ-ÿ'\-]+).*?((?:19|20)\d{2})", chunk)
            if cm_m:
                cite_refs.add((cm_m.group(1), cm_m.group(2)))
    for m in re.finditer(r"\b([A-Z][A-Za-zÀ-ÿ'\-]+(?:\s+(?:&|dan|et\s+al\.?)\s+[A-Z][A-Za-zÀ-ÿ'\-]+)?)\s*\(((?:19|20)\d{2}[a-z]?)\)", body_text):
        first_author = m.group(1).split()[0]
        if first_author not in {"Gambar", "Tabel", "Bab", "Persamaan", "Bulan", "Periode", "Tahun", "Fold", "Pilar", "Waktu"}:
            cite_refs.add((first_author, m.group(2)[:4]))

    dp_joined = "\n".join(cites).lower()
    missing_cites = []
    for auth, yr in sorted(cite_refs):
        if not (auth.lower() in dp_joined and yr in dp_joined):
            missing_cites.append((auth, yr))
    print(f"Detected distinct body citations: {len(cite_refs)} | Missing from Daftar Pustaka: {len(missing_cites)}")
    for mc_item in missing_cites:
        print(f"  MISSING IN DP: {mc_item}")

    print("\n=== 7. DETAILED CHECK P173-175, P418-420, P584-593 ===")
    for pid in [173, 174, 175, 418, 419, 420, 584, 585, 586, 587, 588, 589, 590, 591, 592, 593]:
        if pid < len(doc_new.paragraphs):
            print(f"  [P{pid}] {full_para_text(doc_new.paragraphs[pid]._element)}")

    print("\n=== 8. VERIFY P355 & CASES OMML XML STRUCTURE ===")
    for pid in [293, 315, 350, 355, 507, 518]:
        el = doc_new.paragraphs[pid]._element
        xml_str = etree.tostring(el, encoding="unicode")
        has_acc = "m:acc" in xml_str or f"{{{M_NS}}}acc" in xml_str
        print(f"  P{pid}: len={len(xml_str)} has_m_acc={has_acc} | preview={xml_str[:220]}")


if __name__ == "__main__":
    main()
