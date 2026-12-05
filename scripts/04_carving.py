import subprocess
from config import IMAGE, RESULTS, log

log("STEP 4: File carving with PhotoRec")

OUT = RESULTS / "photorec_carved"
OUT.mkdir(exist_ok=True)

# Carve only JPG, PNG and PDF files from the whole image
settings = "partition_none,fileopt,everything,disable,jpg,enable,png,enable,pdf,enable,wholespace,search"
subprocess.run(["photorec", "/d", f"{OUT}/", "/cmd", str(IMAGE), settings], check=True)

log(f"Carved files saved in {OUT}")