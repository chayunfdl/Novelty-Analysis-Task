from pathlib import Path
import csv, re
from collections import defaultdict, Counter

# ================== File input & output ==================
CANDIDATE_NAMES = [
    "Referensi Metpen.RIS", "Referensi Metpen.ris",
    "Referensi Metpen.TXT", "Referensi Metpen.txt",
]

def find_source_file():
    for name in CANDIDATE_NAMES:
        p = Path(name)
        if p.exists():
            return p
    return None

SRC = find_source_file()
if not SRC:
    raise FileNotFoundError("File 'Referensi Metpen.RIS' atau 'Referensi Metpen.txt' tidak ditemukan.")

OUT_CSV = Path("thesaurus_vosviewer.csv")
OUT_TXT = Path("thesaurus_vosviewer.txt")
TAGS_SUMMARY = Path("ris_tags_summary.tsv")

# ================== Util umum ==================
TAG_LINE = re.compile(r"^([A-Z0-9]{2,4})\s*-\s*(.*)$")
END_REC  = re.compile(r"\nER\s*-\s*", flags=re.IGNORECASE)
SPLIT_PAT = re.compile(r"[;,/]|(\s\|\s)")

KEYWORD_TAGS = ("KW","DE","ID","OT","K1","MH","SU","KP","SC")

def normalize_text(t: str) -> str:
    return t.replace("\r\n","\n").replace("\r","\n").lstrip("\ufeff")

def parse_record_fields(record_text: str):
    fields = []
    cur_tag, cur_val = None, []
    for line in record_text.splitlines():
        m = TAG_LINE.match(line)
        if m:
            if cur_tag is not None:
                fields.append((cur_tag, " ".join(cur_val).strip()))
            cur_tag, cur_val = m.group(1), [m.group(2).strip()]
        else:
            if cur_tag is not None:
                s = line.strip()
                if s: cur_val.append(s)
    if cur_tag is not None:
        fields.append((cur_tag, " ".join(cur_val).strip()))
    return fields

def split_keywords(raw: str):
    parts = [p.strip() for p in SPLIT_PAT.split(raw) if p and not SPLIT_PAT.match(p)]
    return [p for p in parts if p]

def canonize(term: str) -> str:
    t = term.strip().lower()
    t = re.sub(r"[-_]+", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    parts = t.split()
    if len(parts)==1:
        w = parts[0]
        if len(w)>4 and w.endswith("ies"): w = w[:-3]+"y"
        elif len(w)>3 and (w.endswith("ses") or w.endswith("xes") or w.endswith("zes")): w = w[:-2]
        elif len(w)>3 and w.endswith("s") and not w.endswith("ss"): w = w[:-1]
        t = w
    return t

# ================== Ekstraksi keywords ==================
def extract_all_keywords(records):
    all_kws = []
    hit_tags = Counter()
    for rec in records:
        fields = parse_record_fields(rec)
        for tag,val in fields:
            if tag in KEYWORD_TAGS:
                kws = split_keywords(val) or ([val] if val.strip() else [])
                if kws:
                    all_kws.extend(kws); hit_tags[tag]+=1
        for tag,val in fields:
            if tag in ("AB","N1","N2","NO","NT"):
                m = re.search(r"(?i)\bkeywords?\s*:\s*(.+)$", val)
                if m:
                    kws = split_keywords(m.group(1)) or [m.group(1).strip()]
                    if kws:
                        all_kws.extend(kws); hit_tags[f"{tag}:Keywords"]+=1
    return all_kws, hit_tags

def build_thesaurus(keywords):
    groups = defaultdict(Counter)
    for kw in keywords:
        canon = canonize(kw)
        if canon:
            groups[canon][kw.strip()]+=1
    rows = [("label","replace by")]
    for canon,variants in groups.items():
        preferred = sorted(variants.items(), key=lambda x:(len(x[0]),-x[1]))[0][0]
        preferred = re.sub(r"\s+"," ",preferred).strip()
        for var,_c in variants.items():
            label = re.sub(r"\s+"," ",var).strip()
            rows.append((label,preferred))
    return rows, len(groups), sum(len(v) for v in groups.values())

# ================== Main ==================
def main():
    print(f"[i] Membaca: {SRC.resolve()}")
    text = normalize_text(SRC.read_text(encoding="utf-8",errors="ignore"))
    records = [r for r in END_REC.split(text) if r.strip()]
    print(f"[i] Total record: {len(records)}")

    keywords, hit_tags = extract_all_keywords(records)
    if not keywords:
        print("[!] Tidak ada keywords ditemukan. Cek manual isi file.")
        return

    rows, uniq_groups, total_variants = build_thesaurus(keywords)

    # Simpan ke CSV
    with OUT_CSV.open("w",encoding="utf-8",newline="") as f:
        csv.writer(f).writerows(rows)

    # Simpan juga ke TXT (tab-separated)
    with OUT_TXT.open("w",encoding="utf-8") as f:
        for label, repl in rows:
            f.write(f"{label}\t{repl}\n")

    print(f"[OK] Thesaurus tersimpan:")
    print(f"    • {OUT_CSV.resolve()}")
    print(f"    • {OUT_TXT.resolve()}")
    print(f"    • Keywords ditemukan : {len(keywords)}")
    print(f"    • Kelompok unik      : {uniq_groups}")
    print(f"    • Total varian term  : {total_variants}")
    print(f"    • Tag terpakai       : {dict(hit_tags)}")

if __name__=="__main__":
    main()
