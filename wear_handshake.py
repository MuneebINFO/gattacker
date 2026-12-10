"""Wear Data Layer handshake replies for the Watch4 clone (RFCOMM "WearableBt" channel).

Built from the real watch <-> phone captures of 2026-12-05 (S21 snoop log):
  1. phone -> watch : 1.7 identity (phone)
  2. watch -> phone : 1.7 identity of the WATCH itself (5=2, 11=36), repeating the
                      phone's field 7 (pair token) when the phone sent one
  3. phone -> watch : 1.8 sync table {1: 2^64-1, 2: [{node, seq}...], 3: 2}
  4. watch -> phone : 1.8 sync table with the watch's OWN node entry
Every message: top-level 2 = fresh random 27-char id, 3=1, 4=1 (5=3 for 1.8).
Wire format on the socket: 4-byte big-endian length + protobuf.
"""
import base64
import os
import time

CLONE_NODE_ID = os.environ.get("CLONE_NODE_ID", "ddb5fd87")  # node id the Fold8 knows for the real watch
CLONE_NAME = os.environ.get("CLONE_NAME", "Galaxy Watch4 Classic (2VPZ)")
CLONE_FIELD3 = int(os.environ.get("CLONE_FIELD3", "3487862964239313722"))  # watch's field 3 when a pair token exists
CLONE_SEQ = int(os.environ.get("CLONE_SEQ", "1"))
CLONE_BD_ADDR = os.environ.get("CLONE_BD_ADDR", "F8:5B:6E:C2:AE:A8")
BATTERY_LEVEL = int(os.environ.get("BATTERY_LEVEL", "93"))
UINT64_MAX = 2**64 - 1

WCS_PACKAGE = "com.samsung.android.wcs.extension"
WCS_CERT_SHA1 = "9ca5170f381919dfe0446fcdab18b19a143b3163"

LAST_PHONE_NODE = None  # set by reply_for() when a 1.7 identity is parsed
_rpc_counter = [214]


# ---------- protobuf encoding ----------
def _varint(n):
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def f_varint(field, value):
    return _varint(field << 3) + _varint(value)


def f_bytes(field, data):
    if isinstance(data, str):
        data = data.encode()
    return _varint(field << 3 | 2) + _varint(len(data)) + data


def random_msg_id():
    return base64.urlsafe_b64encode(os.urandom(20)).decode().rstrip("=")  # 27 chars


def frame(payload):
    return len(payload).to_bytes(4, "big") + payload


# ---------- protobuf decoding (just what we need) ----------
def _read_varint(b, i):
    r = s = 0
    while True:
        c = b[i]
        i += 1
        r |= (c & 0x7F) << s
        s += 7
        if not c & 0x80:
            return r, i


def parse_fields(b):
    """Return list of (field, wiretype, value) for one protobuf level; raises on bad input."""
    out, i = [], 0
    while i < len(b):
        key, i = _read_varint(b, i)
        f, wt = key >> 3, key & 7
        if wt == 0:
            v, i = _read_varint(b, i)
        elif wt == 2:
            n, i = _read_varint(b, i)
            v = b[i:i + n]
            i += n
        elif wt == 1:
            v, i = b[i:i + 8], i + 8
        elif wt == 5:
            v, i = b[i:i + 4], i + 4
        else:
            raise ValueError(f"wire type {wt}")
        out.append((f, wt, v))
    if i != len(b):
        raise ValueError("truncated")
    return out


def classify(payload):
    """Return (kind, inner_fields) where kind is the sub-field number of top-level field 1."""
    try:
        top = parse_fields(payload)
        body = next(v for f, wt, v in top if f == 1 and wt == 2)
        inner = parse_fields(body)
        kind, _, content = inner[0]
        return kind, parse_fields(content)
    except Exception:
        return None, None


# ---------- replies ----------
def identity_reply(phone_identity_fields, msg_id=None):
    token = next((v for f, wt, v in phone_identity_fields if f == 7 and wt == 2), None)
    ident = (f_bytes(1, CLONE_NODE_ID) + f_bytes(2, CLONE_NAME)
             + f_varint(3, 0)  # TEST 1: force android_id=0 (fresh-Hello style) per protocol analysis
             + f_varint(4, 3) + f_varint(5, 2) + f_varint(6, 0))
    if token:
        ident += f_bytes(7, token)
    ident += f_varint(11, 36)
    phone_f12 = next((v for f, wt, v in phone_identity_fields if f == 12 and wt == 0), None)
    if phone_f12 is not None:
        ident += f_varint(12, phone_f12)
    payload = (f_bytes(1, f_bytes(7, ident)) + f_bytes(2, msg_id or random_msg_id())
               + f_varint(3, 1) + f_varint(4, 1))
    return frame(payload)


def sync_reply(msg_id=None, node_id=None, seq=None):
    entry = f_bytes(1, node_id or CLONE_NODE_ID) + f_varint(2, CLONE_SEQ if seq is None else seq)
    table = f_varint(1, UINT64_MAX) + f_bytes(2, entry) + f_varint(3, 2)
    payload = (f_bytes(1, f_bytes(8, table)) + f_bytes(2, msg_id or random_msg_id())
               + f_varint(3, 1) + f_varint(4, 1) + f_varint(5, 3))
    return frame(payload)


def battery_dataitem(level=None, seq=None, node_id=None):
    """1.9 DataItem wear://<node>/batterystate/data/batterystate, byte-for-byte modeled on
    the real watch's message (galaxy-watch4/recon/captures/s21-real-watch-reconnect-2026-12-05/,
    msg 439). Inner struct fields 2,3,4,5,6,8,9 are opaque/unexplained in the capture analysis;
    reused verbatim since they were accepted as-is by the real phone. Field 1 = battery level %."""
    level = BATTERY_LEVEL if level is None else level
    node_id = node_id or CLONE_NODE_ID
    now_ms = int(time.time() * 1000)
    inner = (f_varint(1, level) + f_varint(2, 2) + f_varint(3, 0) + f_varint(4, 15)
             + f_varint(5, 5) + f_varint(6, 0) + f_varint(7, now_ms)
             + f_varint(8, UINT64_MAX) + f_varint(9, 9775788))
    item = (f_bytes(1, WCS_PACKAGE) + f_bytes(2, f"wear://{node_id}/batterystate/data/batterystate")
            + f_bytes(4, inner) + f_varint(5, seq if seq is not None else CLONE_SEQ)
            + f_varint(6, 0) + f_bytes(7, node_id) + f_bytes(9, WCS_CERT_SHA1) + f_varint(10, now_ms))
    payload = (f_bytes(1, f_bytes(9, item)) + f_bytes(2, random_msg_id())
               + f_varint(3, 1) + f_varint(4, 1) + f_varint(5, 3))
    return frame(payload)


def battery_rpc_response(phone_node, level=None, node_id=None):
    """1.10 RPC /w_stf stf_battery_rsp, sent spontaneously (no stf_battery_req seen in the
    real reconnect capture either) -- modeled on msg 980 of the same capture."""
    level = BATTERY_LEVEL if level is None else level
    node_id = node_id or CLONE_NODE_ID
    _rpc_counter[0] += 1
    json_payload = ('{"msg_id":"stf_battery_rsp","deviceId":"' + CLONE_BD_ADDR
                     + '","result":true,"data":"{\\"batteryLevel\\":' + str(level) + '}"}')
    rpc = (f_varint(1, _rpc_counter[0]) + f_bytes(2, WCS_PACKAGE) + f_bytes(3, WCS_CERT_SHA1)
           + f_bytes(4, phone_node) + f_varint(5, 0) + f_bytes(6, "/w_stf")
           + f_bytes(7, json_payload) + f_bytes(8, node_id) + f_varint(10, 2) + f_varint(13, 1))
    payload = (f_bytes(1, f_bytes(10, rpc)) + f_bytes(2, random_msg_id())
               + f_varint(3, 1) + f_varint(4, 1) + f_varint(5, 4))
    return frame(payload)


def reply_for(payload):
    """Given one complete incoming message (without length prefix), return (label, bytes|None)."""
    global LAST_PHONE_NODE
    kind, fields = classify(payload)
    if kind == 7:
        phone_node = next((v for f, wt, v in fields if f == 1 and wt == 2), None)
        if isinstance(phone_node, bytes):
            LAST_PHONE_NODE = phone_node.decode()
        return "IDENTITY(1.7)", identity_reply(fields)
    if kind == 8:
        return "SYNC(1.8)", sync_reply()
    return f"type 1.{kind}", None
