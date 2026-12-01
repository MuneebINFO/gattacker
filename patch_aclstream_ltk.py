#!/usr/bin/env python3
PATH = "lib/bleno/lib/hci-socket/acl-stream.js"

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
    "AclStream.prototype.pushLtkNegReply = function() {\n  this.emit('ltkNegReply');\n};",
    """AclStream.prototype.pushLtkNegReply = function() {
  this.emit('ltkNegReply');
};

AclStream.prototype.getLtk = function(rand, ediv) {
  // Our Smp only ever negotiates with diversifier=0000 / random=00...00
  // (see smp.js handlePairingRandom), matching the all-zero rand/ediv a
  // fresh legacy pairing's LTK Request always carries.
  if (this._smp._stk && rand.toString('hex') === '0000000000000000' && ediv.toString('hex') === '0000') {
    return this._smp._stk;
  }
  return null;
};""",
    "add getLtk() reading the negotiated STK from Smp",
)

with open(PATH, "w", encoding="utf-8") as f:
    f.write(src)

print("\nAll patches applied successfully to", PATH)
