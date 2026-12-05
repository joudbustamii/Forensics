
import hashlib
import shutil
import csv
from config import RESULTS, log

# Input folders
METADATA = RESULTS / "python_recovered"
CARVING = RESULTS / "photorec_carved"

# Hybrid output folder
HYBRID = RESULTS / "hybrid_recovered"

# Supported file types
SUPPORTED = {".jpg", ".jpeg", ".png", ".pdf"}

log("STEP 8: Hybrid recovery")

# Check that both recovery methods have been run
if not METADATA.is_dir() or not CARVING.is_dir():
    raise SystemExit("Run metadata recovery and carving first.")

# Prevent mixing results from different runs
HYBRID.mkdir(exist_ok=False)

# Store unique file hashes
seen = {}

# Store recovery information
records = []

# Process metadata first, then carving
for method, folder in [
    ("Metadata", METADATA),
    ("Carving", CARVING)
]:
    for file in sorted(folder.rglob("*")):

        if not file.is_file():
            continue

        if file.suffix.lower() not in SUPPORTED:
            continue

        # Calculate SHA-256
        with open(file, "rb") as f:
            sha = hashlib.file_digest(f, "sha256").hexdigest()

        # Check for duplicates
        if sha in seen:
            log(f"Duplicate: {file.name}")
            status = "Duplicate"
            destination = seen[sha]

        else:
            destination = HYBRID / file.name

            # Prevent files with identical names
            # but different contents from overwriting
            counter = 1

            while destination.exists():
                destination = HYBRID / (
                    f"{file.stem}_{counter}{file.suffix}"
                )
                counter += 1

            # Save unique recovered file
            shutil.copy2(file, destination)

            seen[sha] = destination
            status = "Saved"

            log(f"Saved: {destination.name} | {method}")

        records.append({
            "Source": method,
            "Original_output": str(file),
            "Hybrid_file": destination.name,
            "SHA256": sha,
            "Status": status
        })

# Save hybrid recovery report
with open(RESULTS / "hybrid_report.csv", "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=[
        "Source", "Original_output",
        "Hybrid_file", "SHA256", "Status"
    ])
    writer.writeheader()
    writer.writerows(records)

log(f"Total unique files: {len(seen)}")
log("Hybrid recovery completed.")
