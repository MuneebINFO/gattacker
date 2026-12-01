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
    "  } else if (cmd === READ_BD_ADDR_CMD) {\n    this.addressType = 'public';\n    this.address = result.toString('hex').match(/.{1,2}/g).reverse().join(':');\n\n    debug('address = ' + this.address);\n\n    this.emit('addressChange', this.address);",
    "  } else if (cmd === READ_BD_ADDR_CMD) {\n    this.addressType = 'public';\n    this.address = result.toString('hex').match(/.{1,2}/g).reverse().join(':');\n\n    debug('address = ' + this.address);\n\n    this.emit('addressChange', this.address);\n\n    // readBdAddr() completes AFTER setRandomAddress() in the RESET_CMD chain\n    // (setEventMask, setLeEventMask, readLocalVersion[->setRandomAddress],\n    // writeLeHostSupported, readLeHostSupported, readBdAddr), so without this\n    // override the real hardware public address silently wins by the time any\n    // connection arrives. Confirmed empirically 2026-11-24: ra was observed as\n    // the Pi's own DC:A6:32:81:7D:BE instead of the spoofed F8:5B:6E:C2:AE:A8.\n    this.addressType = 'random';\n    this.address = 'f8:5b:6e:c2:ae:a8';",
    "override address again after READ_BD_ADDR_CMD clobbers it",
)

with open(PATH, "w", encoding="utf-8") as f:
    f.write(src)

print("\nAll patches applied successfully to", PATH)
