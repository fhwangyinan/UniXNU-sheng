#!/usr/bin/env python3
"""Integrate the board's Android one-shot action into its trusted UniXNU menu."""
from pathlib import Path
import shutil
import sys

source = Path(__file__).resolve().parent
core = Path(sys.argv[1]).resolve()
lib = core / 'package/UniXNUPkg/Library/UniXNULib'
shutil.copyfile(source / 'BootResetCore.h', lib / 'ShengBootResetCore.h')
shutil.copyfile(source / 'ShengAndroidAction.h', lib / 'ShengAndroidAction.h')

def replace(file, old, new):
    path = lib / file
    text = path.read_text()
    if text.count(old) != 1:
        raise SystemExit(f'Unexpected source layout: {file}')
    path.write_text(text.replace(old, new))

replace('Internal.h', '  UniXNUActionTools\n} UNIXNU_ACTION;', '  UniXNUActionTools,\n  UniXNUActionAndroidSheng\n} UNIXNU_ACTION;')
replace('Config.c', '    } else if (AsciiStrCmp (Action, "tools") == 0) {', '    } else if (AsciiStrCmp (Action, "android-sheng") == 0) {\n      Entry->Action = UniXNUActionAndroidSheng;\n    } else if (AsciiStrCmp (Action, "tools") == 0) {')
replace('Boot.c', '#include <Protocol/UniXNULoader.h>', '#include <Protocol/UniXNULoader.h>\n#include "ShengAndroidAction.h"')
replace('Boot.c', '    case UniXNUActionReset:', '    case UniXNUActionAndroidSheng:\n      UniXNULog ("action: boot HyperOS on sheng");\n      return RunShengAndroid ();\n    case UniXNUActionReset:')
