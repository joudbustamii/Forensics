import re
import subprocess
from pathlib import Path
from datetime import datetime

BASE = Path.home() / "forensics"
IMAGE = Path("/mnt/c/disk_images/usb_image.001")
FTK_MD5 = "d79cacbd3aae4d73fa8e5006fe7e39bc"

MANIFEST = BASE / "results" / "manifest.sha256"
DELETED_LIST = BASE / "results" / "deleted_list.txt"
RESULTS = BASE / "results"
LOG_FILE = RESULTS / "investigation_log.txt"


def log(message):
    """Print a message and save it in the log with a time stamp."""
    line = f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {message}"
    print(line)
    with open(LOG_FILE, "a") as f:
        f.write(line + "\n")

def find_deleted():
    """List deleted files with the Sleuth Kit. Returns (inode, type, id, name)."""
    out = subprocess.run(["fls", "-r", "-d", "-o", "64", str(IMAGE)],
                         capture_output=True, text=True).stdout
    files = []
    for line in out.splitlines():
        m = re.search(r"(\d+)-(\d+)-(\d+):\s*(.+)$", line)
        if m and ":" not in m[4]:  # skip Zone.Identifier streams
            files.append((int(m[1]), int(m[2]), int(m[3]), m[4]))
    return files
