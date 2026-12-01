#!/usr/bin/env python3
PATH = "lib/bleno/lib/hci-socket/smp.js"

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
    "  this.write(this._pres);\n};",
    "  this.write(this._pres);\n\n  console.error('[smp-debug] iat='+this._iat.toString('hex')+' ia='+this._ia.toString('hex')+' rat='+this._rat.toString('hex')+' ra='+this._ra.toString('hex'));\n  console.error('[smp-debug] preq='+this._preq.toString('hex')+' pres='+this._pres.toString('hex'));\n};",
    "log addresses + preq/pres in handlePairingRequest",
)

do(
    "    crypto.c1(this._tk, this._r, this._pres, this._preq, this._iat, this._ia, this._rat, this._ra)\n  ]));\n};\n\nSmp.prototype.handlePairingRandom",
    "    crypto.c1(this._tk, this._r, this._pres, this._preq, this._iat, this._ia, this._rat, this._ra)\n  ]));\n\n  console.error('[smp-debug] received_pcnf='+this._pcnf.toString('hex')+' tk='+this._tk.toString('hex')+' our_r='+this._r.toString('hex'));\n};\n\nSmp.prototype.handlePairingRandom",
    "log tk/our_r/received confirm in handlePairingConfirm",
)

do(
    "  if (this._pcnf.toString('hex') === pcnf.toString('hex')) {",
    "  console.error('[smp-debug] phone_random='+r.toString('hex')+' recomputed_pcnf='+pcnf.toString('hex')+' received_pcnf='+this._pcnf.toString('hex')+' match='+(this._pcnf.toString('hex')===pcnf.toString('hex')));\n\n  if (this._pcnf.toString('hex') === pcnf.toString('hex')) {",
    "log comparison in handlePairingRandom",
)

with open(PATH, "w", encoding="utf-8") as f:
    f.write(src)

print("\nAll patches applied successfully to", PATH)
