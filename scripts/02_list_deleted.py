from config import find_deleted, DELETED_LIST, log

log("STEP 2: List deleted files")

found = find_deleted()
log(f"Deleted files found: {len(found)}")
for inode, _, _, name in found:
    log(f"  {name} | inode {inode}")

names = [name for _, _, _, name in found]
for wanted in DELETED_LIST.read_text().splitlines():
    if wanted.strip():
        log(f"{wanted}: {'FOUND' if wanted.strip() in names else 'NOT found'}")