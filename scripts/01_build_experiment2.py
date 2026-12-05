# Builds the obstacle disk on a freshly wiped USB and writes the ground truth.
#
# Each group of files gets a different obstacle, so each recovery method is
# expected to fail on a different group:
#
#   Group            Obstacle                                   Metadata  Carving
#   G1_control       plain delete                               works     works
#   G2_mft_reused    MFT records taken over by new tiny files   fails     works
#   G3_fragmented    two files written interleaved (16 KB)      works     fails
#   G4_no_signature  .txt file, no header for a carver to find  works     fails
#   G5_wiped         content overwritten in place, then deleted fails     fails
#
# Before running: wipe the USB (format X: /FS:NTFS /A:4096 /P:1) and set
#   export USB_LETTER=E:     (the TEST drive, never the project drive)
import csv
import hashlib
import os
import subprocess
from config import DATASET, GROUND_TRUTH, log

USB_LETTER = os.environ.get("USB_LETTER", "E:")
USB = "/mnt/usb"
CHUNK = 16 * 1024   # size of each interleaved write for G3

# group: (files, metadata expected to work, carving expected to work)
# Rotate the files between groups in each new trial.
GROUPS = {
    "G1_control":      (["feistel_network.pdf", "hill_cipher_slide.jpg"], True, True),
    "G2_mft_reused":   (["aes_worksheet.pdf", "black_cat.png"], False, True),
    "G3_fragmented":   (["psut_campus.png", "vernam_cipher.pdf"], True, False),
    "G4_no_signature": (["case_notes.txt"], True, False),
    "G5_wiped":        (["hill_cipher_worksheet.pdf"], False, False),
}
# Files that stay on the disk (not deleted), like a normal used drive.
# None of them may also appear in GROUPS, or carving could "recover" a test
# file by finding this intact copy.
DECOYS = ["train_freight_sunset.jpg", "caesar_cipher_notes.pdf", "encryption_diagram.png"]


def sync(f):
    """Force the data to the USB now, so the write order is the disk order."""
    f.flush()
    os.fsync(f.fileno())


def path(name):
    return f"{USB}/{name}"


def write_file(name, data):
    with open(path(name), "wb") as f:
        f.write(data)
        sync(f)


log(f"STEP 1: Build the obstacle disk on {USB_LETTER}")

# Load every source file from the clean dataset folder (never from the USB).
all_names = DECOYS + [n for files, _, _ in GROUPS.values() for n in files]
assert len(all_names) == len(set(all_names)), "a file is used twice, each must exist once"
src = {n: (DATASET / n).read_bytes() for n in all_names if n != "case_notes.txt"}
# G4: plain text, large enough (~14 KB) to be stored in clusters, not inside the MFT record
src["case_notes.txt"] = ("Case 2026-12 interview notes, suspect timeline\n" * 300).encode()

subprocess.run(["sudo", "mkdir", "-p", USB])
subprocess.run(["sudo", "mount", "-t", "drvfs", USB_LETTER, USB], check=True)

# 1. Write all files. The two G3 files are written 16 KB at a time, taking
#    turns, so NTFS gives them alternating clusters (fragmentation).
g3_a, g3_b = GROUPS["G3_fragmented"][0]
for name in all_names:
    if name not in (g3_a, g3_b):
        write_file(name, src[name])
with open(path(g3_a), "wb") as fa, open(path(g3_b), "wb") as fb:
    for i in range(0, max(len(src[g3_a]), len(src[g3_b])), CHUNK):
        fa.write(src[g3_a][i:i + CHUNK])
        sync(fa)
        fb.write(src[g3_b][i:i + CHUNK])
        sync(fb)
log("All files written (G3 interleaved)")

# 2. G2: delete first, then create many tiny files. NTFS gives new files the
#    lowest free MFT record, so the notes take over G2's records. The notes are
#    so small they are stored inside the record itself, so G2's data clusters
#    stay untouched and carving can still find them.
for name in GROUPS["G2_mft_reused"][0]:
    os.remove(path(name))
    log(f"G2_mft_reused deleted: {name}")
for i in range(40):
    with open(path(f"note_{i:02}.txt"), "w") as f:
        f.write(f"small note {i}")
log("40 tiny notes created to take over the freed MFT records")

# 3. G5: overwrite the content with random bytes in place (NTFS reuses the
#    same clusters), so the data is gone but the record still points to it.
for name in GROUPS["G5_wiped"][0]:
    with open(path(name), "r+b") as f:
        f.write(os.urandom(len(src[name])))
        sync(f)
    log(f"G5_wiped content overwritten: {name}")

# 4. Delete the remaining groups AFTER the notes exist, so their MFT records
#    are not reused and metadata recovery stays possible.
for group in ("G1_control", "G3_fragmented", "G4_no_signature", "G5_wiped"):
    for name in GROUPS[group][0]:
        os.remove(path(name))
        log(f"{group} deleted: {name}")

# 5. Ground truth: what was deleted, its original hash and expected outcome.
with open(GROUND_TRUTH, "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["file", "sha256", "group", "expect_metadata", "expect_carving"])
    for group, (names, meta_ok, carve_ok) in GROUPS.items():
        for name in names:
            writer.writerow([name, hashlib.sha256(src[name]).hexdigest(), group, meta_ok, carve_ok])
log(f"Ground truth saved: {GROUND_TRUTH}")

os.sync()
subprocess.run(["sudo", "umount", USB], check=True)
log("Done. USB unmounted. Eject it in Windows, then image it with FTK Imager.")
