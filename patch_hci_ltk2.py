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
    "var OCF_LE_SET_ADVERTISE_ENABLE = 0x000a;\nvar OCF_LE_LTK_NEG_REPLY = 0x001B;\nvar OCF_LE_SET_RANDOM_ADDRESS = 0x0005;",
    "var OCF_LE_SET_ADVERTISE_ENABLE = 0x000a;\nvar OCF_LE_LTK_NEG_REPLY = 0x001B;\nvar OCF_LE_LTK_REPLY = 0x001A;\nvar OCF_LE_SET_RANDOM_ADDRESS = 0x0005;",
    "OCF_LE_LTK_REPLY constant",
)

do(
    "var LE_SET_ADVERTISE_ENABLE_CMD = OCF_LE_SET_ADVERTISE_ENABLE | OGF_LE_CTL << 10;\nvar LE_LTK_NEG_REPLY_CMD = OCF_LE_LTK_NEG_REPLY | OGF_LE_CTL << 10;",
    "var LE_SET_ADVERTISE_ENABLE_CMD = OCF_LE_SET_ADVERTISE_ENABLE | OGF_LE_CTL << 10;\nvar LE_LTK_NEG_REPLY_CMD = OCF_LE_LTK_NEG_REPLY | OGF_LE_CTL << 10;\nvar LE_LTK_REPLY_CMD = OCF_LE_LTK_REPLY | OGF_LE_CTL << 10;\nvar LE_META_LTK_REQUEST = 0x05;",
    "derived CMD + subevent constants",
)

do(
    "Hci.prototype.writeAclDataPkt = function(handle, cid, data) {",
    """Hci.prototype.leLtkReqReply = function(handle, ltk) {
  var cmd = new Buffer(22);

  cmd.writeUInt8(HCI_COMMAND_PKT, 0);
  cmd.writeUInt16LE(LE_LTK_REPLY_CMD, 1);
  cmd.writeUInt8(0x12, 3);
  cmd.writeUInt16LE(handle, 4);
  ltk.copy(cmd, 6);

  debug('le ltk reply - writing: ' + cmd.toString('hex'));
  this._socket.write(cmd);
};

Hci.prototype.leLtkNegReply = function(handle) {
  var cmd = new Buffer(6);

  cmd.writeUInt8(HCI_COMMAND_PKT, 0);
  cmd.writeUInt16LE(LE_LTK_NEG_REPLY_CMD, 1);
  cmd.writeUInt8(0x02, 3);
  cmd.writeUInt16LE(handle, 4);

  debug('le ltk neg reply - writing: ' + cmd.toString('hex'));
  this._socket.write(cmd);
};

Hci.prototype.processLeLtkRequest = function(data) {
  var handle = data.readUInt16LE(0);

  debug('le ltk request - handle = ' + handle);

  var ltkHex = process.env.WATCH_LTK_HEX;
  if (ltkHex && ltkHex.length === 32) {
    this.leLtkReqReply(handle, new Buffer(ltkHex, 'hex'));
  } else {
    debug('no LTK configured (WATCH_LTK_HEX) -- sending negative reply');
    this.leLtkNegReply(handle);
  }
};

Hci.prototype.writeAclDataPkt = function(handle, cid, data) {""",
    "leLtkReqReply / leLtkNegReply / processLeLtkRequest methods",
)

do(
    "Hci.prototype.processLeMetaEvent = function(eventType, status, data) {\n  if (eventType === EVT_LE_CONN_COMPLETE) {\n    this.processLeConnComplete(status, data);\n  } else if (eventType === EVT_LE_CONN_UPDATE_COMPLETE) {\n    this.processLeConnUpdateComplete(status, data);\n  }\n};",
    "Hci.prototype.processLeMetaEvent = function(eventType, status, data) {\n  if (eventType === EVT_LE_CONN_COMPLETE) {\n    this.processLeConnComplete(status, data);\n  } else if (eventType === EVT_LE_CONN_UPDATE_COMPLETE) {\n    this.processLeConnUpdateComplete(status, data);\n  } else if (eventType === LE_META_LTK_REQUEST) {\n    this.processLeLtkRequest(data);\n  }\n};",
    "processLeMetaEvent dispatch for LTK request",
)

with open(PATH, "w", encoding="utf-8") as f:
    f.write(src)

print("\nAll patches applied successfully to", PATH)
