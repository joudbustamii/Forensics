import hashlib
import pandas as pd
from config import RESULTS, MANIFEST, DELETED_LIST, log


def file_hashes(folder):
    hashes = set()
    for file in folder.rglob("*"):
        if file.is_file():
            with open(file, "rb") as f:
                hashes.add(hashlib.file_digest(f, "sha256").hexdigest())
    return hashes


log("STEP 6: Results table")

original = {}
for line in MANIFEST.read_text().splitlines():
    hash_value, name = line.split(maxsplit=1)
    original[name.lstrip("*").strip()] = hash_value

metadata = file_hashes(RESULTS / "python_recovered")
carving = file_hashes(RESULTS / "photorec_carved")

rows = []
for name in DELETED_LIST.read_text().splitlines():
    name = name.strip()
    if name:
        m = original[name] in metadata
        c = original[name] in carving
        rows.append({"File": name, "Metadata": m, "Carving": c, "Hybrid": m or c})

table = pd.DataFrame(rows)
log("\n" + table.to_string(index=False))
table.to_csv(RESULTS / "results_table.csv", index=False)