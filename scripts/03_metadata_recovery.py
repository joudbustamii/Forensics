import hashlib
import pytsk3
from config import IMAGE, MANIFEST, RESULTS, find_deleted, log

log("STEP 3: Metadata recovery with PyTSK3")

OUT = RESULTS / "python_recovered"
OUT.mkdir(exist_ok=True)
fs = pytsk3.FS_Info(pytsk3.Img_Info(str(IMAGE)), offset=64 * 512)

# Hashes of the original files
original = {}
for line in MANIFEST.read_text().splitlines():
    hash_value, name = line.split(maxsplit=1)
    original[name.lstrip("*").strip()] = hash_value

for inode, attr_type, attr_id, name in find_deleted():
    file = fs.open_meta(inode=inode)
    data = b""
    for attr in file:
        if attr.info.type == attr_type and attr.info.id == attr_id:
            data = file.read_random(0, attr.info.size, attr_type, attr_id)

    (OUT / name).write_bytes(data)
    sha = hashlib.sha256(data).hexdigest()
    if name not in original:
        status = "not in manifest"
    elif sha == original[name]:
        status = "EXACT MATCH"
    else:
        status = "DIFFERENT (damaged or overwritten)"
    log(f"{name} | inode {inode} | {len(data)} bytes | {status}")