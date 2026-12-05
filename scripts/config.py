import csv
import os
import re
import subprocess
from pathlib import Path
from datetime import datetime

BASE = Path.home() / "forensics" #join operator

# --- Experiment settings ------------------------------------------------------
# Every trial gets its own name, image and results folder so runs never mix.
# Set them before running any script, for example:
#   export EXP=exp_obstacles_t1
#   export IMAGE=/mnt/c/disk_images/exp_obstacles_t1.001
#   export FTK_MD5=<md5 shown by FTK Imager>
EXP = os.environ.get("EXP", "exp_obstacles_t1")
IMAGE = Path(os.environ.get("IMAGE", f"/mnt/c/disk_images/{EXP}.001"))
FTK_MD5 = os.environ.get("FTK_MD5", "")

# Disk layout. Check once per image with `mmls $IMAGE` and `fsstat -o 64 $IMAGE`.
PART_OFFSET = 64        # NTFS partition start, in 512-byte sectors
SECTORS_PER_CLUSTER = 8 # 4096-byte clusters (USB formatted with /A:4096)

# --- Paths --------------------------------------------------------------------
MANIFEST = BASE / "results" / "manifest.sha256"   # hashes of all original files (shared)
DATASET = BASE / "dataset"                        # clean source copies of the test files
RESULTS = BASE / "results" / EXP                  # this trial's outputs
RESULTS.mkdir(parents=True, exist_ok=True)
LOG_FILE = RESULTS / "investigation_log.txt"
GROUND_TRUTH = RESULTS / "ground_truth.csv"       # written by 07, read by 02/05/06/08


def log(message):
    """Print a message and save it in the log with a time stamp."""
    line = f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {message}"
    print(line)
    with open(LOG_FILE, "a") as f: #a is append
        f.write(line + "\n")


def load_ground_truth():
    """Rows of ground_truth.csv: file, sha256, group, expect_metadata, expect_carving."""
    if not GROUND_TRUTH.is_file():
        raise SystemExit(f"Ground truth not found: {GROUND_TRUTH} (run 07 first)")
    with open(GROUND_TRUTH, newline="") as f:
        return list(csv.DictReader(f))


def find_deleted():
    """List deleted files with the Sleuth Kit. Returns (inode, type, id, name).

    Entries whose MFT record was reused by another file are shown by fls as
    "(realloc)"; the regex does not match them, so they are skipped. That is
    exactly the case where metadata recovery is impossible.
    """
    out = subprocess.run(["fls", "-r", "-d", "-o", str(PART_OFFSET), str(IMAGE)],
                         capture_output=True, text=True).stdout
    files = []
    for line in out.splitlines():
        m = re.search(r"(\d+)-(\d+)-(\d+):\s*(.+)$", line)
        if m and ":" not in m[4]:  # skip Zone.Identifier streams
            files.append((int(m[1]), int(m[2]), int(m[3]), m[4]))
    return files
