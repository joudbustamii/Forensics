import hashlib
from config import IMAGE, FTK_MD5, RESULTS, log

log("STEP 1: Verify the image")

if not IMAGE.is_file():
    log(f"ERROR: image not found: {IMAGE}")
    raise SystemExit(1)

md5 = hashlib.md5()
sha256 = hashlib.sha256()
size = IMAGE.stat().st_size
done = 0

with open(IMAGE, "rb") as f:
    while chunk := f.read(16 * 1024 * 1024):
        md5.update(chunk)
        sha256.update(chunk)
        done += len(chunk)
        print(f"  {done * 100 // size}% read", end="\r")

md5_hex = md5.hexdigest()
sha256_hex = sha256.hexdigest()

log(f"Image: {IMAGE} ({size} bytes)")
log(f"MD5:    {md5_hex}")
log(f"SHA256: {sha256_hex}")

if md5_hex == FTK_MD5:
    log("RESULT: MD5 matches FTK Imager. Image is intact.")
else:
    log("RESULT: MD5 does NOT match FTK Imager. Do not use this image.")

(RESULTS / "image_sha256.txt").write_text(f"{sha256_hex}  {IMAGE.name}\n")