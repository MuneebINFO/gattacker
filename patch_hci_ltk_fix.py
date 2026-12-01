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
    r"""    } else if (subEventType === EVT_LE_META_EVENT) {
      var leMetaEventType = data.readUInt8(3);
      var leMetaEventStatus = data.readUInt8(4);
      var leMetaEventData = data.slice(5);

      debug('\t\tLE meta event type = ' + leMetaEventType);
      debug('\t\tLE meta event status = ' + leMetaEventStatus);
      debug('\t\tLE meta event data = ' + leMetaEventData.toString('hex'));

      this.processLeMetaEvent(leMetaEventType, leMetaEventStatus, leMetaEventData);
    }""",
    r"""    } else if (subEventType === EVT_LE_META_EVENT) {
      var leMetaEventType = data.readUInt8(3);
      var leMetaEventStatus, leMetaEventData;

      if (leMetaEventType === LE_META_LTK_REQUEST) {
        // LE Long Term Key Request (subevent 0x05) has NO status byte,
        // unlike most other LE Meta subevents (e.g. Connection Complete).
        // Treating it like the others shifts every field by one byte, so
        // the "handle" read downstream ends up as garbage -- confirmed
        // empirically 2026-11-24 (handle came out as 0 instead of 64).
        leMetaEventStatus = 0;
        leMetaEventData = data.slice(4);
      } else {
        leMetaEventStatus = data.readUInt8(4);
        leMetaEventData = data.slice(5);
      }

      debug('\t\tLE meta event type = ' + leMetaEventType);
      debug('\t\tLE meta event status = ' + leMetaEventStatus);
      debug('\t\tLE meta event data = ' + leMetaEventData.toString('hex'));

      this.processLeMetaEvent(leMetaEventType, leMetaEventStatus, leMetaEventData);
    }""",
    "fix LE Long Term Key Request parsing (no status byte)",
)

do(
    """Hci.prototype.processLeLtkRequest = function(data) {
  var handle = data.readUInt16LE(0);

  debug('LE LTK request - handle = ' + handle);

  var ltkHex = process.env.WATCH_LTK_HEX;
  if (ltkHex && ltkHex.length === 32) {
    this.leLtkReqReply(handle, new Buffer(ltkHex, 'hex'));
  } else {
    debug('no LTK configured (WATCH_LTK_HEX) -- sending negative reply');
    this.leLtkNegReply(handle);
  }
};""",
    """Hci.prototype.processLeLtkRequest = function(data) {
  var handle = data.readUInt16LE(0);
  var rand = data.slice(2, 10);
  var ediv = data.slice(10, 12);

  debug('LE LTK request - handle = ' + handle + ' rand=' + rand.toString('hex') + ' ediv=' + ediv.toString('hex'));

  // Let bindings.js decide: it can check the just-negotiated STK from the
  // live Smp instance (mgmt.addLongTermKey() is a dead end under
  // HCI_CHANNEL_USER -- confirmed empirically, Status: Invalid Index).
  this.emit('leLtkRequest', handle, rand, ediv);
};""",
    "emit leLtkRequest instead of deciding locally",
)

with open(PATH, "w", encoding="utf-8") as f:
    f.write(src)

print("\nAll patches applied successfully to", PATH)
