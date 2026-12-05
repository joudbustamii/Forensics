#!/bin/bash
# Creates a 64 MB NTFS practice disk image and mounts it
set -e
IMG=~/forensics/images/practice.img
MNT=~/mnt/practice
dd if=/dev/zero of="$IMG" bs=1M count=64
mkfs.ntfs -F -Q -L PRACTICE "$IMG"
mkdir -p "$MNT"
sudo ntfs-3g -o uid=$(id -u),gid=$(id -g) "$IMG" "$MNT"
ls -la "$MNT"
