"""List the private raw recordings using the project's pinned environment."""

from pathlib import Path
import subprocess
import sys


def main(args):
    if args in (["--help"], ["-h"]):
        print("python bsp.py [load]  -  validate raw recordings and report channel coverage")
        return 0
    if args not in ([], ["load"]):
        sys.exit("Use python bsp.py to list recordings. See README.md for the redesign stages.")
    root = Path(__file__).resolve().parent
    python = root / ".venv" / "Scripts" / "python.exe"
    if not python.is_file():
        sys.exit("Follow the first-time setup in README.md to create the project environment.")
    return subprocess.call([str(python), "-m", "src.data_loader"], cwd=root)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
