import hashlib
from config import RESULTS, MANIFEST, load_ground_truth, log

log("STEP 7: Compare carved files with the manifest")

# Hash -> original name (all originals, plus the test files from the ground truth)
original = {}
for line in MANIFEST.read_text().splitlines():
    hash_value, name = line.split(maxsplit=1)
    original[hash_value] = name.lstrip("*").strip()
ground_truth = load_ground_truth()
for row in ground_truth:
    original[row["sha256"]] = row["file"]

# Check every carved file (hashed in chunks, some carved files are huge)
exact = {}
for file in sorted((RESULTS / "photorec_carved").rglob("*")):
    if file.suffix in (".jpg", ".png", ".pdf"):
        with open(file, "rb") as f:
            sha = hashlib.file_digest(f, "sha256").hexdigest()
        if sha in original:
            exact[original[sha]] = file.name
            log(f"{file.name} -> EXACT MATCH with {original[sha]}")
        else:
            log(f"{file.name} -> no match | {file.stat().st_size} bytes")

# What happened to each deleted test file
for row in ground_truth:
    name = row["file"]
    result = f"carved as {exact[name]}" if name in exact else "NOT recovered by carving"
    log(f"{row['group']:<16} {name}: {result}")
