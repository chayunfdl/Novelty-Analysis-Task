from pathlib import Path

# folder tempat semua file RIS kamu
folder = Path("data")

# ambil semua file dengan ekstensi .ris atau .RIS
files = list(folder.glob("*.ris")) + list(folder.glob("*.RIS"))

entries = []
titles_seen = set()

for fpath in files:
    text = fpath.read_text(encoding="utf-8")
    raw_entries = text.strip().split("\nER  -")  # ER  - = akhir entry
    
    for entry in raw_entries:
        if not entry.strip():
            continue
        entry = entry.strip() + "\nER  -"
        # cari judul (TI atau T1)
        title = None
        for line in entry.splitlines():
            if line.startswith("TI  -") or line.startswith("T1  -"):
                title = line[5:].strip().lower()
                break
        if title and title not in titles_seen:
            titles_seen.add(title)
            entries.append(entry)

# gabung semua entries
merged = "\n\n".join(entries)

# simpan hasil dengan nama Referensi Metpen.RIS di folder utama
output_file = Path("Referensi Metpen.RIS")
output_file.write_text(merged, encoding="utf-8")
print("Selesai! File tersimpan sebagai", output_file)