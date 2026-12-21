#!/usr/bin/env python3
"""Select the independent partition before building the sheng dual-system image."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
layout = root / "drivers/ShengUfs/RootLayout.h"
source = layout.read_text()
original = 'static const char wanted[] = "userdata";'
assert source.count(original) == 1, "Unexpected ShengUfs partition selector"
layout.write_text(source.replace(original, 'static const char wanted[] = "unixnu";'))

board = root / "board.toml"
source = board.read_text()
original = '"last_lba" = 64007162'
assert source.count(original) == 1, "Unexpected root partition capacity"
# Only capacity is used by the root image builder; actual GPT coordinates
# are determined on the tablet and separately verified before flashing.
first_lba = 3094592
capacity = 700 * 2**30 // 4096
source = source.replace(original, f'"last_lba" = {first_lba + capacity - 1}')
original = '"data_gib" = 210'
assert source.count(original) == 1, "Unexpected macOS Data seed size"
board.write_text(source.replace(original, '"data_gib" = 670'))
