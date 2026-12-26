"""Check an offline Wi-Fi overlay without reading or printing EFS contents."""
import stat
import sys
from pathlib import Path

PARTS = ("fsc.img", "fsg.img", "modemst1.img", "modemst2.img")


def check(root):
    directory = root / "private/var/local/fw/rmtfs"
    for name in PARTS:
        info = (directory / name).lstat()
        if not stat.S_ISREG(info.st_mode) or not info.st_size:
            raise ValueError(f"Missing data or invalid file type for {name}")
        if stat.S_IMODE(info.st_mode) != 0o600:
            raise ValueError(f"Expected private permissions (0600) for {name}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: check_rmtfs.py PRIVATE_OVERLAY_ROOT")
    check(Path(sys.argv[1]))
    print("Four private rmtfs files present. Contents and hardware unverified.")
