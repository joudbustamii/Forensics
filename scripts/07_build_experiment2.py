import os
import subprocess
from config import log

USB = "/mnt/d"
log("STEP 7: Build Experiment 2 on the USB")
subprocess.run(["sudo", "mkdir", "-p", USB])
subprocess.run(["sudo", "mount", "-t", "drvfs", "D:", USB], check=True)

# Group 2: two files written at the same time, 16 KB at a time, so they get fragmented
a = open(f"{USB}/student-life-555x360.png", "rb").read()
b = open(f"{USB}/439978.jpg", "rb").read()
with open(f"{USB}/frag_A.png", "wb") as fa, open(f"{USB}/frag_B.jpg", "wb") as fb:
    for i in range(0, max(len(a), len(b)), 16384):
        fa.write(a[i:i + 16384])
        fa.flush()
        os.fsync(fa.fileno())
        fb.write(b[i:i + 16384])
        fb.flush()
        os.fsync(fb.fileno())

# Group 1: delete 4 files
for name in ["AES worksheet.pdf", "cat_PNG115401.png", "The Vernam Cipher.pdf", "dog-png-32.jpg"]:
    os.remove(f"{USB}/{name}")
    log(f"Deleted: {name}")

# Tiny files take over the deleted files' records
for i in range(40):
    with open(f"{USB}/note_{i:02}.txt", "w") as f:
        f.write(f"small note {i}")

# Delete the fragmented file last, so its record stays
os.remove(f"{USB}/frag_A.png")
log("Deleted: frag_A.png")

os.sync()
subprocess.run(["sudo", "umount", USB], check=True)
log("Done. USB unmounted. Safe to image it now.")