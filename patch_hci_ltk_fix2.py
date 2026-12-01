#!/usr/bin/env python3
PATH = "lib/bleno/lib/hci-socket/hci.js"

with open(PATH, "r", encoding="utf-8") as f:
    src = f.read()

def do(old, new, label):
    global src
    n = src.count(old)
    if n != 1:
        raise SystemExit("FAILED [" + label + "]: found " + str(n) + " occurrence(s), expected exactly 1 -- aborting, nothing written")
    src = src.replace(old, new, 1)
    print("patched:", label)

do(
    "Hci.prototype.processLeLtkRequest = function(data) {\n  var handle = data.readUInt16LE(0);\n\n  debug('le ltk request - handle = ' + handle);\n\n  var ltkHex = process.env.WATCH_LTK_HEX;\n  if (ltkHex && ltkHex.length === 32) {\n    this.leLtkReqReply(handle, new Buffer(ltkHex, 'hex'));\n  } else {\n    debug('no LTK configured (WATCH_LTK_HEX) -- sending negative reply');\n    this.leLtkNegReply(handle);\n  }\n};",
    "Hci.prototype.processLeLtkRequest = function(data) {\n  var handle = data.readUInt16LE(0);\n  var rand = data.slice(2, 10);\n  var ediv = data.slice(10, 12);\n\n  debug('le ltk request - handle = ' + handle + ' rand=' + rand.toString('hex') + ' ediv=' + ediv.toString('hex'));\n\n  this.emit('leLtkRequest', handle, rand, ediv);\n};",
    "emit leLtkRequest instead of deciding locally",
)

with open(PATH, "w", encoding="utf-8") as f:
    f.write(src)

print("\nAll patches applied successfully to", PATH)
