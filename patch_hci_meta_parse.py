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
    "    } else if (subEventType === EVT_LE_META_EVENT) {\n      var leMetaEventType = data.readUInt8(3);\n      var leMetaEventStatus = data.readUInt8(4);\n      var leMetaEventData = data.slice(5);\n\n      debug('\\t\\tLE meta event type = ' + leMetaEventType);\n      debug('\\t\\tLE meta event status = ' + leMetaEventStatus);\n      debug('\\t\\tLE meta event data = ' + leMetaEventData.toString('hex'));\n\n      this.processLeMetaEvent(leMetaEventType, leMetaEventStatus, leMetaEventData);\n    }",
    "    } else if (subEventType === EVT_LE_META_EVENT) {\n      var leMetaEventType = data.readUInt8(3);\n      var leMetaEventStatus, leMetaEventData;\n\n      if (leMetaEventType === LE_META_LTK_REQUEST) {\n        leMetaEventStatus = 0;\n        leMetaEventData = data.slice(4);\n      } else {\n        leMetaEventStatus = data.readUInt8(4);\n        leMetaEventData = data.slice(5);\n      }\n\n      debug('\\t\\tLE meta event type = ' + leMetaEventType);\n      debug('\\t\\tLE meta event status = ' + leMetaEventStatus);\n      debug('\\t\\tLE meta event data = ' + leMetaEventData.toString('hex'));\n\n      this.processLeMetaEvent(leMetaEventType, leMetaEventStatus, leMetaEventData);\n    }",
    "fix LE Long Term Key Request parsing (no status byte)",
)

with open(PATH, "w", encoding="utf-8") as f:
    f.write(src)

print("\nAll patches applied successfully to", PATH)
