import hashlib
from config import RESULTS, MANIFEST, DELETED_LIST, log

log("STEP 5: Compare carved files with the manifest")

# Hash -> original name
original = {}
for line in MANIFEST.read_text().splitlines():
    hash_value, name = line.split(maxsplit=1)
    original[hash_value] = name.lstrip("*").strip()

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

# What happened to the files you deleted
for wanted in DELETED_LIST.read_text().splitlines():
    if wanted.strip():
        result = f"carved as {exact[wanted.strip()]}" if wanted.strip() in exact else "NOT recovered by carving"
        log(f"{wanted}: {result}")