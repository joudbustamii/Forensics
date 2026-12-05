# BASELINE 2: carving-only recovery.
# PhotoRec scans the WHOLE image for file signatures and ignores the file
# system completely, as a carver working alone would. It cannot rebuild
# fragmented files and cannot find files without a signature (e.g. .txt).
import subprocess
from config import IMAGE, RESULTS, log

log("STEP 6: File carving with PhotoRec")

OUT = RESULTS / "photorec_carved"
OUT.mkdir(exist_ok=True)

# Carve only JPG, PNG and PDF files from the whole image
settings = "partition_none,fileopt,everything,disable,jpg,enable,png,enable,pdf,enable,wholespace,search"
subprocess.run(["photorec", "/d", f"{OUT}/", "/cmd", str(IMAGE), settings], check=True)

log(f"Carved files saved in {OUT}")
