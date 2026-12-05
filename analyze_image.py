import subprocess
import re
import hashlib
from pathlib import Path

# Settings
IMAGE = "/home/admin/forensics/images/practice.img"
OUTPUT = Path.home() / "forensics/results/python_recovered"
OUTPUT.mkdir(parents=True, exist_ok=True)

REPORT = OUTPUT / "recovery_report.txt"

# Check image
if not Path(IMAGE).is_file():
    print("ERROR: Image file not found:", IMAGE)
    raise SystemExit(1)

# Find deleted files
result = subprocess.run(
    ["fls", "-r", "-d", "-o", "64", IMAGE],
    capture_output=True,
    text=True
)

if result.returncode != 0:
    print("ERROR: Could not read disk image.")
    print(result.stderr)
    raise SystemExit(1)

files = []

for line in result.stdout.splitlines():
    match = re.search(r"(\d+-\d+-\d+):\s*(.+)$", line)

    if match and "*" in line:
        address, name = match.groups()

        if ":Zone.Identifier" not in name:
            files.append((address, name))

# Recover files and save results
with open(REPORT, "w") as report:
    report.write("ISS DIGITAL FORENSICS - RECOVERY REPORT\n\n")
    report.write(f"Image: {IMAGE}\n")
    report.write(f"Deleted files found: {len(files)}\n\n")

    for address, name in files:
        destination = OUTPUT / Path(name).name

        try:
            with open(destination, "wb") as recovered:
                subprocess.run(
                    ["icat", "-r", "-o", "64", IMAGE, address],
                    stdout=recovered,
                    stderr=subprocess.PIPE,
                    check=True
                )

            if destination.stat().st_size == 0:
                destination.unlink()
                raise ValueError("Recovered file is empty")

            sha256 = hashlib.sha256(destination.read_bytes()).hexdigest()

            message = (
                f"File: {name}\n"
                f"Status: Recovered\n"
                f"Size: {destination.stat().st_size} bytes\n"
                f"SHA-256: {sha256}\n\n"
            )

        except (subprocess.CalledProcessError, ValueError) as error:
            destination.unlink(missing_ok=True)

            message = f"File: {name}\nStatus: Failed - {error}\n\n"

        print(message)
        report.write(message)

print("Analysis completed.")
print("Recovered files:", OUTPUT)
print("Report saved:", REPORT)