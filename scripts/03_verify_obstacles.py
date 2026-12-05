# Checks on the disk image that every obstacle from 01 really happened.
# If any line says FAILED, discard this trial: the results would not test
# what the experiment claims to test.
import hashlib
import pytsk3
from config import IMAGE, PART_OFFSET, find_deleted, load_ground_truth, log

log("STEP 3: Verify the obstacles on the image")

fs = pytsk3.FS_Info(pytsk3.Img_Info(str(IMAGE)), offset=PART_OFFSET * 512)
deleted = {name: (inode, t, i) for inode, t, i, name in find_deleted()}


def data_runs(inode, attr_type, attr_id):
    """Cluster runs (start, length) of a file's data. More than one = fragmented."""
    for attr in fs.open_meta(inode=inode):
        if attr.info.type == attr_type and attr.info.id == attr_id:
            return [(run.addr, run.len) for run in attr if run.len]
    return []


def read_data(inode, attr_type, attr_id):
    file = fs.open_meta(inode=inode)
    for attr in file:
        if attr.info.type == attr_type and attr.info.id == attr_id:
            return file.read_random(0, attr.info.size, attr_type, attr_id)
    return b""


failed = 0
for row in load_ground_truth():
    name, group = row["file"], row["group"]

    if group == "G2_mft_reused":
        # The record must be gone (reused), so metadata can no longer see the file
        ok = name not in deleted
        detail = "record reused" if ok else "record still present"
    elif name not in deleted:
        # All other groups need their deleted record to still exist
        ok, detail = False, "deleted record missing"
    elif group == "G3_fragmented":
        runs = len(data_runs(*deleted[name]))
        ok, detail = runs > 1, f"{runs} fragments"
    elif group == "G5_wiped":
        # The record survives but its content must no longer match the original
        sha = hashlib.sha256(read_data(*deleted[name])).hexdigest()
        ok, detail = sha != row["sha256"], "content overwritten" if sha != row["sha256"] else "content intact"
    else:
        ok, detail = True, "deleted record present"

    failed += not ok
    log(f"{group:<16} {name}: {detail} -> {'OK' if ok else 'FAILED'}")

log("All obstacles confirmed." if not failed else f"{failed} obstacle(s) FAILED: rebuild this trial.")
