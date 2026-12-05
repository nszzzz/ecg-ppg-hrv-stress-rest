"""Verify the local inventory and report coverage on the original CSV time grid."""

import csv
import hashlib
import json
from collections import Counter
from decimal import Decimal
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"


def report_coverage(path: Path) -> None:
    steps = Counter()
    blanks = Counter()
    last_observed = {}
    first = previous = None
    count = 0
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, delimiter=";", strict=True)
        columns = next(reader, [])
        if "Temps_s" not in columns or len(set(columns)) != len(columns):
            raise ValueError(f"{path.name}: missing time column or duplicate header")
        time_index = columns.index("Temps_s")
        for count, row in enumerate(reader, start=1):
            if len(row) != len(columns):
                raise ValueError(f"{path.name}: unexpected field count on row {count}")
            stamp = Decimal(row[time_index].replace(",", "."))
            if previous is None:
                first = stamp
            else:
                steps[stamp - previous] += 1
            previous = stamp
            for name, value in zip(columns, row):
                if value:
                    last_observed[name] = stamp
                else:
                    blanks[name] += 1
    if count == 0:
        raise ValueError(f"{path.name}: no data rows")
    print(f"{path.name}: SHA-256 verified | {count:,} rows | {first} to {previous} s")
    for step, occurrences in sorted(steps.items()):
        print(f"  Timestamp step {step} s on {occurrences:,} intervals")
    for name in columns:
        print(f"  {name:<26} {blanks[name]:>6,} blank | last value at "
              f"{last_observed.get(name, 'no timestamp')} s")


def main() -> None:
    manifest = json.loads((RAW / "provenance.json").read_text(encoding="utf-8-sig"))
    paths = [ROOT / entry["current"] for entry in manifest]
    if not paths or len(set(paths)) != len(paths) or set(paths) != set(RAW.glob("*.csv")):
        raise ValueError("CSV inventory differs from the local provenance record.")
    for path, entry in zip(paths, manifest):
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if path.stat().st_size != entry["bytes"] or digest != entry["sha256"]:
            raise ValueError(f"{path.name}: size or SHA-256 differs from provenance")
        report_coverage(path)


if __name__ == "__main__":
    main()
