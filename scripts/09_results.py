# Scores the three methods against the ground truth written by 01.
# Each method is judged only by the files it actually produced: a test file
# counts as recovered when an output file has exactly its SHA-256.
import hashlib
import pandas as pd
from config import RESULTS, MANIFEST, load_ground_truth, log

# Output folder of each method
METHODS = {
    "Metadata": RESULTS / "python_recovered",   # 05 (baseline)
    "Carving": RESULTS / "photorec_carved",     # 06 (baseline)
    "Hybrid": RESULTS / "hybrid_recovered",     # 08_hybrid_recovery.py
}


def hash_folder(folder):
    """Return {file name: sha256} for every file in a folder (recursively)."""
    hashes = {}
    for file in folder.rglob("*"):
        if file.is_file():
            with open(file, "rb") as f:
                hashes[file.name] = hashlib.file_digest(f, "sha256").hexdigest()
    return hashes


log("STEP 9: Results table")

ground_truth = load_ground_truth()

# Hashes of real files (any original + every test file). An output whose hash
# is not here is junk: a false positive or a broken/partial recovery.
known = {line.split()[0] for line in MANIFEST.read_text().splitlines() if line.strip()}
known |= {row["sha256"] for row in ground_truth}

detail, summary = [], []
for method, folder in METHODS.items():
    if not folder.is_dir():
        log(f"WARNING: {folder} not found, {method} counted as empty")
    outputs = hash_folder(folder) if folder.is_dir() else {}

    names_by_hash = {}
    for name, sha in outputs.items():
        names_by_hash.setdefault(sha, set()).add(name)

    recovered = named = 0
    for row in ground_truth:
        got = row["sha256"] in names_by_hash                     # exact content back?
        has_name = got and row["file"] in names_by_hash[row["sha256"]]  # with original name?
        recovered += got
        named += has_name
        detail.append({"Method": method, "Group": row["group"],
                       "File": row["file"], "Recovered": got})

    junk = sum(sha not in known for sha in outputs.values())
    summary.append({
        "Method": method,
        "Recall": f"{recovered}/{len(ground_truth)}",        # coverage
        "Named": f"{named}/{len(ground_truth)}",             # kept original filename
        "Outputs": len(outputs),
        "Junk": junk,
        "Precision": round((len(outputs) - junk) / max(len(outputs), 1), 2),
    })

# One row per test file, one column per method: the main evidence table
table = (pd.DataFrame(detail)
         .pivot_table(index=["Group", "File"], columns="Method",
                      values="Recovered", aggfunc="first")[list(METHODS)])
summary = pd.DataFrame(summary)

log("\n" + table.to_string())
log("\n" + summary.to_string(index=False))
table.to_csv(RESULTS / "results_by_group.csv")
summary.to_csv(RESULTS / "summary.csv", index=False)
