#!/usr/bin/env python3
"""Entry point. `./kelime` (a symlink to this file) and `python3 -m kelime`
both run it. The code lives in the `kelimedefteri` package: a folder named
`kelime` cannot sit next to the `kelime` script."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))

from kelimedefteri.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
