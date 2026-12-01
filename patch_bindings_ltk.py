#!/usr/bin/env python3
PATH = "lib/bleno/lib/hci-socket/bindings.js"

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
    "  this._hci.on('leLtkNegReply', this.onLeLtkNegReply.bind(this));",
    "  this._hci.on('leLtkNegReply', this.onLeLtkNegReply.bind(this));\n  this._hci.on('leLtkRequest', this.onLeLtkRequest.bind(this));",
    "wire leLtkRequest listener",
)

do(
    "BlenoBindings.prototype.onLeLtkNegReply = function(handle) {\n  if (this._handle === handle && this._aclStream) {\n    this._aclStream.pushLtkNegReply();\n  }\n};",
    """BlenoBindings.prototype.onLeLtkNegReply = function(handle) {
  if (this._handle === handle && this._aclStream) {
    this._aclStream.pushLtkNegReply();
  }
};

BlenoBindings.prototype.onLeLtkRequest = function(handle, rand, ediv) {
  if (this._handle === handle && this._aclStream) {
    var ltk = this._aclStream.getLtk(rand, ediv);
    if (ltk) {
      debug('LE LTK request - replying with freshly negotiated STK');
      this._hci.leLtkReqReply(handle, ltk);
      return;
    }
  }
  this._hci.leLtkNegReply(handle);
};""",
    "add onLeLtkRequest handler",
)

with open(PATH, "w", encoding="utf-8") as f:
    f.write(src)

print("\nAll patches applied successfully to", PATH)
