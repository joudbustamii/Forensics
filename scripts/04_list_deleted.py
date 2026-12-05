from config import find_deleted, load_ground_truth, log

log("STEP 4: List deleted files")

found = find_deleted()
log(f"Deleted files found: {len(found)}")
for inode, _, _, name in found:
    log(f"  {name} | inode {inode}")

# Compare with what 01 deleted. G2 files should be missing here: their
# MFT records were reused, so the file system no longer knows about them.
names = [name for _, _, _, name in found]
for row in load_ground_truth():
    status = "FOUND" if row["file"] in names else "NOT found"
    log(f"{row['group']:<16} {row['file']}: {status}")
