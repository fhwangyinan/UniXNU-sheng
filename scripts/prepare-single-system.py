#!/usr/bin/env python3
"""Configure full-size userdata storage for the 1 TB sheng tablet."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
layout = root / "drivers/ShengUfs/RootLayout.h"
assert 'static const char wanted[] = "userdata";' in layout.read_text()
board = root / "board.toml"
source = board.read_text()
assert source.count('"last_lba" = 64007162') == 1
assert source.count('"data_gib" = 210') == 1
source = source.replace('"last_lba" = 64007162', '"last_lba" = 257745914')
source = source.replace('"data_gib" = 210', '"data_gib" = 940')
board.write_text(source)
