#!/usr/bin/env python3
"""Apply a metadata-only AKS credential interface probe to the pinned component."""
import argparse
import hashlib
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("core", type=Path)
args = parser.parse_args()
source = args.core / "drivers/AppleKeyStoreState/NativeKeyStoreEvents.cpp"
# The exact component revision used in the installed image. Fail closed on ABI drift.
raw = source.read_bytes().replace(b"\r\n", b"\n")
assert hashlib.sha256(raw).hexdigest() == "507e8f70d16226f1494445b76b2b91cd7c2faed980bd6dcd0a7b40ec294557eb"
text = raw.decode("utf-8")
needle = 'extern "C" void native_aks_opened(void);'
declaration = """extern "C" void native_aks_call_shape(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
                                       uint32_t) __attribute__((weak_import));
"""
assert text.count(needle) == 1
text = text.replace(needle, declaration + needle)
needle = "        IOReturn rc = kAksUnsupported;"
trace = """        // Record only the ABI shape of unsupported credential/reference-key operations
        // before dispatch. No buffer is dereferenced, and result semantics are unchanged.
        if (args && &native_aks_call_shape) {
            switch (selector) {
            case 42: case 43: case 49: case 74: case 76: case 78: case 84: case 142:
                native_aks_call_shape(selector, args->scalarInputCount, args->scalarOutputCount,
                                      args->structureInputSize, args->structureOutputSize,
                                      (args->structureInputDescriptor ? 1u : 0u) |
                                      (args->structureOutputDescriptor ? 2u : 0u));
                break;
            default: break;
            }
        }
"""
assert text.count(needle) == 1
source.write_bytes(text.replace(needle, trace + needle).encode("utf-8"))
print("Pinned AKS credential ABI probe applied")
