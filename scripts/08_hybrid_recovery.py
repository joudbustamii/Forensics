# HYBRID recovery: metadata and carving working together, not just side by side.
#
#   1. Metadata first: read every deleted MFT entry (gives name + data, and
#      handles fragmented files because it follows the runlist).
#   2. Metadata-guided carving: PhotoRec carves only FREE space, which the
#      file system bitmap tells it about, so allocated files are not re-carved.
#   3. Validate every candidate by its internal structure (PNG checksums,
#      JPEG/PDF parse). No ground-truth hashes are used: a real examiner
#      would not have them.
#   4. Combine:
#        - metadata copy valid                  -> keep it (with its name)
#        - metadata copy broken, carved copy at
#          the same start sector is valid       -> keep carved, give it the name
#        - valid carved file with no record     -> keep it (record was lost)
#        - anything invalid                     -> dropped (junk)
import csv
import hashlib
import io
import re
import subprocess
import zlib
from pathlib import Path

import pytsk3
from PIL import Image
from pypdf import PdfReader
from config import IMAGE, PART_OFFSET, RESULTS, SECTORS_PER_CLUSTER, find_deleted, log

CARVED = RESULTS / "photorec_freespace"   # free-space carving output
HYBRID = RESULTS / "hybrid_recovered"     # final hybrid output
MAX_SIZE = 50 * 1024 ** 2                 # larger carved files are runaway carves

# PhotoRec's number for the NTFS partition (check once: run `photorec $IMAGE`).
PHOTOREC_PARTITION = "1"
# PhotoRec names files f<sector>. Check once with a G1 file: if its first
# cluster * 8 + 64 equals that number keep True; if cluster * 8 equals it, set False.
CARVED_NAMES_FROM_DISK_START = True


# --- Validators: "is this file intact?" judged from the bytes alone ----------
def valid_png(data):
    """Every PNG chunk carries a CRC; one foreign cluster inside breaks it."""
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        return False
    i = 8
    while i + 12 <= len(data):
        length = int.from_bytes(data[i:i + 4], "big")
        body = data[i + 4:i + 8 + length]              # chunk type + chunk data
        crc = data[i + 8 + length:i + 12 + length]
        if len(crc) < 4 or zlib.crc32(body) != int.from_bytes(crc, "big"):
            return False
        if body[:4] == b"IEND":
            return True
        i += 12 + length
    return False


def valid_jpg(data):
    """Start/end markers present and the image decodes fully."""
    if not (data.startswith(b"\xff\xd8") and data.endswith(b"\xff\xd9")):
        return False
    try:
        Image.open(io.BytesIO(data)).load()
        return True
    except Exception:
        return False


def valid_pdf(data):
    """Header, end marker, and every page can be parsed."""
    if not data.startswith(b"%PDF") or b"%%EOF" not in data[-2048:]:
        return False
    try:
        for page in PdfReader(io.BytesIO(data), strict=True).pages:
            page.extract_text()
        return True
    except Exception:
        return False


def valid_txt(data):
    """Readable UTF-8 text with no binary bytes."""
    try:
        return b"\x00" not in data and bool(data.decode("utf-8"))
    except UnicodeDecodeError:
        return False


VALIDATORS = {".png": valid_png, ".jpg": valid_jpg, ".jpeg": valid_jpg,
              ".pdf": valid_pdf, ".txt": valid_txt}


def is_valid(name, data):
    check = VALIDATORS.get(Path(name).suffix.lower())
    return bool(data) and check is not None and check(data)


log("STEP 8: Hybrid recovery")

# --- 1. Metadata pass: data, name and start sector of each deleted file ------
fs = pytsk3.FS_Info(pytsk3.Img_Info(str(IMAGE)), offset=PART_OFFSET * 512)
metadata = []   # (name, data, start sector)
for inode, attr_type, attr_id, name in find_deleted():
    file = fs.open_meta(inode=inode)
    for attr in file:
        if attr.info.type == attr_type and attr.info.id == attr_id:
            clusters = [run.addr for run in attr if run.len]
            start = None
            if clusters:   # small files stored inside the record have no clusters
                start = clusters[0] * SECTORS_PER_CLUSTER
                if CARVED_NAMES_FROM_DISK_START:
                    start += PART_OFFSET
            data = file.read_random(0, attr.info.size, attr_type, attr_id)
            metadata.append((name, data, start))
log(f"Metadata entries read: {len(metadata)}")

# --- 2. Carve free space only (reuses an earlier run if present) -------------
if not CARVED.exists():
    CARVED.mkdir()
    options = (f"{PHOTOREC_PARTITION},fileopt,everything,disable,"
               "jpg,enable,png,enable,pdf,enable,freespace,search")
    subprocess.run(["photorec", "/d", f"{CARVED}/", "/cmd", str(IMAGE), options], check=True)

carved = {}   # start sector -> carved file
for file in CARVED.rglob("f*"):           # "t*" files are embedded thumbnails: skipped
    match = re.match(r"f(\d+)", file.stem)
    if file.is_file() and match and file.stat().st_size <= MAX_SIZE:
        carved[int(match[1])] = file
log(f"Carved candidates (free space): {len(carved)}")

# --- 3. Combine, keeping only validated, unique files ------------------------
HYBRID.mkdir(exist_ok=False)   # fails on purpose if a previous run is still there
seen, report, used_sectors = set(), [], set()


def save(name, data, how):
    """Save one recovered file, skipping duplicates (same SHA-256)."""
    sha = hashlib.sha256(data).hexdigest()
    if sha in seen:
        return
    seen.add(sha)
    dest, k = HYBRID / name, 1
    while dest.exists():   # same name, different content: keep both
        dest = HYBRID / f"{Path(name).stem}_{k}{Path(name).suffix}"
        k += 1
    dest.write_bytes(data)
    report.append({"File": dest.name, "How": how, "SHA256": sha})
    log(f"Saved {dest.name} <- {how}")


# 3a. Every deleted record: metadata copy first, carved copy as fallback
for name, data, start in metadata:
    used_sectors.add(start)
    if is_valid(name, data):
        save(name, data, "metadata")
    elif start in carved and is_valid(carved[start].name, carved[start].read_bytes()):
        save(name, carved[start].read_bytes(), "carving, named via metadata")
    else:
        log(f"{name}: no valid copy from either method")

# 3b. Carved files no record points to: their MFT record was lost/reused
for start, file in sorted(carved.items()):
    if start in used_sectors:
        continue
    data = file.read_bytes()
    if is_valid(file.name, data):
        save(file.name, data, "carving only (record lost)")
    else:
        log(f"Dropped {file.name}: failed validation")

with open(RESULTS / "hybrid_report.csv", "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=["File", "How", "SHA256"])
    writer.writeheader()
    writer.writerows(report)

log(f"Hybrid recovery completed: {len(seen)} validated files in {HYBRID}")
