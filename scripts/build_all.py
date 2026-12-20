#!/usr/bin/env python3
"""Rebuild every generated file -- web/ and docs/curriculum.md -- from data/curated/ and essays/.

Order matters only in that the essay build is last: it is the one with a native
dependency, so the data views are already on disk if it bails.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STEPS = ["build_timeline.py", "build_readings.py", "build_lessons.py", "build_language.py",
         "build_curriculum.py", "build_essays.py"]


def main() -> int:
    for step in STEPS:
        print(f"{step}")
        result = subprocess.run([sys.executable, str(HERE / step)], cwd=HERE)
        if result.returncode:
            return result.returncode
    print("\nBuild complete. `make serve` to look at it.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
