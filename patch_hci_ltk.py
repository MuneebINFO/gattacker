#!/usr/bin/env python3
PATH = "node_modules/bleno/lib/hci-socket/hci.js"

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
    "const OCF_LE_SET_ADVERTISE_ENABLE = 0x000a;\nconst OCF_LE_LTK_NEG_REPLY = 0x001B;",
    "const OCF_LE_SET_ADVERTISE_ENABLE = 0x000a;\nconst OCF_LE_SET_RANDOM_ADDRESS = 0x0005;\nconst OCF_LE_LTK_NEG_REPLY = 0x001B;\nconst OCF_LE_LTK_REPLY = 0x001A;",
    "OCF constants",
)

do(
    "const LE_SET_ADVERTISE_ENABLE_CMD = OCF_LE_SET_ADVERTISE_ENABLE | OGF_LE_CTL << 10;\nconst LE_LTK_NEG_REPLY_CMD = OCF_LE_LTK_NEG_REPLY | OGF_LE_CTL << 10;",
    "const LE_SET_ADVERTISE_ENABLE_CMD = OCF_LE_SET_ADVERTISE_ENABLE | OGF_LE_CTL << 10;\nconst LE_SET_RANDOM_ADDRESS_CMD = OCF_LE_SET_RANDOM_ADDRESS | OGF_LE_CTL << 10;\nconst LE_LTK_NEG_REPLY_CMD = OCF_LE_LTK_NEG_REPLY | OGF_LE_CTL << 10;\nconst LE_LTK_REPLY_CMD = OCF_LE_LTK_REPLY | OGF_LE_CTL << 10;\nconst LE_META_LTK_REQUEST = 0x05;",
    "derived CMD constants",
)

do(
    "  setAdvertisingParameters() {",
    """  setRandomAddress(address) {
    const cmd = Buffer.alloc(10);
    cmd.writeUInt8(HCI_COMMAND_PKT, 0);
    cmd.writeUInt16LE(LE_SET_RANDOM_ADDRESS_CMD, 1);
    cmd.writeUInt8(0x06, 3);
    const bytes = address.split(':').map(b => parseInt(b, 16)).reverse();
    Buffer.from(bytes).copy(cmd, 4);
    debug('set random address - writing: ' + cmd.toString('hex'));
    this._socket.write(cmd);
  }

  setAdvertisingParameters() {""",
    "setRandomAddress() method",
)

do(
    "cmd.writeUInt8(0x00, 9); // own addr typ",
    "cmd.writeUInt8(0x01, 9); // own addr typ = random",
    "own address type public->random",
)

do(
    "      } else if (this._state !== 'poweredOn') {\n        this.setAdvertiseEnable(false);\n        this.setAdvertisingParameters();\n      }",
    "      } else if (this._state !== 'poweredOn') {\n        this.setAdvertiseEnable(false);\n        this.setRandomAddress('F8:5B:6E:C2:AE:A8');\n        this.setAdvertisingParameters();\n      }",
    "setRandomAddress call site",
)

do(
    "    } else if (eventType === EVT_LE_CONN_UPDATE_COMPLETE) {\n      this.processLeConnUpdateComplete(status, data);\n    }\n  }",
    "    } else if (eventType === EVT_LE_CONN_UPDATE_COMPLETE) {\n      this.processLeConnUpdateComplete(status, data);\n    } else if (eventType === LE_META_LTK_REQUEST) {\n      this.processLeLtkRequest(data);\n    }\n  }",
    "LE Meta Event dispatch for LTK request",
)

do(
    "    this.emit('leConnUpdateComplete', status, handle, interval, latency, supervisionTimeout);\n  }\n\n  onStateChange(state) {",
    """    this.emit('leConnUpdateComplete', status, handle, interval, latency, supervisionTimeout);
  }

  processLeLtkRequest(data) {
    const handle = data.readUInt16LE(0);
    debug('LE LTK request - handle = ' + handle);

    const ltkHex = process.env.WATCH_LTK_HEX;
    if (ltkHex && ltkHex.length === 32) {
      this.leLtkReqReply(handle, Buffer.from(ltkHex, 'hex'));
    } else {
      debug('no LTK configured (WATCH_LTK_HEX) -- sending negative reply');
      this.leLtkNegReply(handle);
    }
  }

  leLtkReqReply(handle, ltk) {
    const cmd = Buffer.alloc(22);
    cmd.writeUInt8(HCI_COMMAND_PKT, 0);
    cmd.writeUInt16LE(LE_LTK_REPLY_CMD, 1);
    cmd.writeUInt8(0x12, 3);
    cmd.writeUInt16LE(handle, 4);
    ltk.copy(cmd, 6);
    debug('LE LTK reply - writing: ' + cmd.toString('hex'));
    this._socket.write(cmd);
  }

  leLtkNegReply(handle) {
    const cmd = Buffer.alloc(6);
    cmd.writeUInt8(HCI_COMMAND_PKT, 0);
    cmd.writeUInt16LE(LE_LTK_NEG_REPLY_CMD, 1);
    cmd.writeUInt8(0x02, 3);
    cmd.writeUInt16LE(handle, 4);
    debug('LE LTK neg reply - writing: ' + cmd.toString('hex'));
    this._socket.write(cmd);
  }

  onStateChange(state) {""",
    "LTK request/reply methods",
)

with open(PATH, "w", encoding="utf-8") as f:
    f.write(src)

print("\nAll patches applied successfully to", PATH)
