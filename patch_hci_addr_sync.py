#!/usr/bin/env python3
PATH = "lib/bleno/lib/hci-socket/hci.js"

with open(PATH, "r", encoding="utf-8") as f:
    src = f.read()

def do(old, new, label):
    global src
    n = src.count(old)
    if n != 1:
        raise SystemExit(f"FAILED [{label}]: found {n} occurrence(s), expected exactly 1 -- aborting, nothing written")
    src = src.replace(old, new, 1)
    print("patched:", label)

do(
    "  // F8:5B:6E:C2:AE:A8, on-the-wire byte order (reversed vs. human notation)\n  (new Buffer('a8aec26e5bf8', 'hex')).copy(cmd, 4);\n\n  debug('set random address - writing: ' + cmd.toString('hex'));",
    "  // F8:5B:6E:C2:AE:A8, on-the-wire byte order (reversed vs. human notation)\n  (new Buffer('a8aec26e5bf8', 'hex')).copy(cmd, 4);\n\n  // keep hci.address/addressType in sync: bindings.js's onLeConnComplete reads\n  // these directly to build the local address passed into Smp/crypto.c1() for\n  // SMP pairing confirm computation. Without this, SMP always used the Pi's\n  // original public hardware address instead of the spoofed identity, causing\n  // a guaranteed Pairing Confirm mismatch (confirmed 2026-11-24).\n  this.addressType = 'random';\n  this.address = 'f8:5b:6e:c2:ae:a8';\n\n  debug('set random address - writing: ' + cmd.toString('hex'));",
    "sync hci.address/addressType after setRandomAddress",
)

with open(PATH, "w", encoding="utf-8") as f:
    f.write(src)

print("\nAll patches applied successfully to", PATH)
