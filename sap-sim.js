'use strict';
// Simulated Samsung "SAP"-ish TLV/JSON protocol responder for characteristic 2fb6a5aa-...
// Reverse-engineered from the decompiled com.samsung.android.app.watchmanager APK
// (BLEDataManager / WatchDataManager / CryptoManager / SAKVerifier classes).
//
// TLV frame: [type:1][length:4 big-endian][payload:length]
// type 0 = EC public key (DER SPKI)
// type 1 = gzip-compressed Java-serialized certificate chain
// type 2 = JSON command
//
// Goal: get past PairingProblemChecker.Problem.WATCH_RESET_NEEDED by answering
// msg_status_request with flags that say "everything is fine" -- this does not
// require the certificate chain to actually validate (verification failure is
// handled gracefully upstream and only disables transport encryption; it does not
// by itself produce the WATCH_RESET_NEEDED dialog).

const crypto = require('crypto');
const zlib = require('zlib');
const fs = require('fs');
const { spawn } = require('child_process');

function tlv(type, payload) {
  const header = Buffer.alloc(5);
  header.writeUInt8(type & 0xff, 0);
  header.writeUInt32BE(payload.length, 1);
  return Buffer.concat([header, payload]);
}

function jsonMsg(msgId, data) {
  return Buffer.from(JSON.stringify({ msgId: msgId, sender: 'watch', data: data }), 'utf8');
}

// Real EC P-256 public key, DER SubjectPublicKeyInfo (~91 bytes) -- must parse
// correctly on the phone side (setRemotePublicKey has no visible try/catch).
function makeFakePublicKeyDER() {
  const { publicKey } = crypto.generateKeyPairSync('ec', { namedCurve: 'prime256v1' });
  return publicKey.export({ type: 'spki', format: 'der' });
}

// Gzip of non-certificate bytes. GZIPInputStream will decompress fine; the
// subsequent Java deserialization will fail with an IOException subtype,
// which SAKVerifier.verifyCertificate() catches and turns into `false`.
function makeFakeCompressedCertChain() {
  return zlib.gzipSync(Buffer.from([0, 0, 0, 0, 0, 0, 0, 0]));
}

class SapSim {
  constructor(log, onClassicHandoff) {
    this.log = log || function () {};
    this.onClassicHandoff = onClassicHandoff || function () {};
    this.rxType = null;
    this.rxLen = 0;
    this.rxBuf = Buffer.alloc(0);
    this.updateValueCallback = null;
    this.sentFeatureExchange = false;
    this.sendQueue = [];
    this.sending = false;
  }

  onSubscribe(updateValueCallback) {
    this.log('>> SAP-SIM subscribe, pushing fake pubkey + cert chain');
    this.updateValueCallback = updateValueCallback;
    const pubkey = makeFakePublicKeyDER();
    const certChain = makeFakeCompressedCertChain();
    this._notify(tlv(0, pubkey));
    this._notify(tlv(1, certChain));
    // Proactively kick the feature-exchange step too, in case the phone
    // doesn't gate it strictly behind the verification-result message.
    const self = this;
    setTimeout(function () { self._sendFeatureExchange(); }, 1200);
  }

  onWriteRequest(data, offset, withoutResponse, callback) {
    this.log('>> SAP-SIM write (' + data.length + ' bytes): ' + data.toString('hex'));
    this.rxBuf = Buffer.concat([this.rxBuf, data]);
    this._tryParse();
    if (callback) callback(0); // RESULT_SUCCESS
  }

  _tryParse() {
    while (true) {
      if (this.rxType === null) {
        if (this.rxBuf.length < 5) return;
        this.rxType = this.rxBuf.readUInt8(0);
        this.rxLen = this.rxBuf.readUInt32BE(1);
        this.rxBuf = this.rxBuf.slice(5);
        this.log('>> SAP-SIM frame start: type=' + this.rxType + ' len=' + this.rxLen);
      }
      if (this.rxBuf.length < this.rxLen) return;
      const payload = this.rxBuf.slice(0, this.rxLen);
      this.rxBuf = this.rxBuf.slice(this.rxLen);
      const type = this.rxType;
      this.rxType = null;
      this.rxLen = 0;
      this._handleFrame(type, payload);
    }
  }

  _handleFrame(type, payload) {
    if (type === 2) {
      let obj;
      try {
        obj = JSON.parse(payload.toString('utf8'));
      } catch (e) {
        this.log('>> SAP-SIM JSON parse error: ' + e);
        return;
      }
      this.log('>> SAP-SIM JSON msg: ' + JSON.stringify(obj));
      this._handleJson(obj);
    } else if (type === 1) {
      this.log('>> SAP-SIM received cert chain from phone (' + payload.length + ' bytes), ignoring content');
      if (!this.sentFeatureExchange) this._sendFeatureExchange();
    } else {
      this.log('>> SAP-SIM received frame type ' + type + ', ignoring');
    }
  }

  _handleJson(obj) {
    switch (obj.msgId) {
      case 'msg_verification_success':
        this.log('>> SAP-SIM got verification result: ' + JSON.stringify(obj.data));
        if (!this.sentFeatureExchange) this._sendFeatureExchange();
        break;
      case 'msg_status_request':
        this.log('>> SAP-SIM got status_request -> answering "everything fine"');
        this._sendStatusResponse();
        break;
      case 'msg_feature_exchange':
        this.log('>> SAP-SIM got feature_exchange from phone');
        break;
      case 'msg_account_info':
        this.log('>> SAP-SIM got account_info from phone: ' + JSON.stringify(obj.data));
        this._sendAccountVerify(obj.data && obj.data.account_type);
        break;
      case 'msg_mode_change_request':
        this.log('>> SAP-SIM got mode_change_request from phone: ' + JSON.stringify(obj.data));
        this._sendModeChangeResponse(obj.data && obj.data.category, obj.data && obj.data.address);
        break;
      default:
        this.log('>> SAP-SIM unhandled msgId: ' + obj.msgId);
    }
  }

  _sendModeChangeResponse(category, address) {
    const data = {
      result: true,
      category: category,
      address: category === 2 ? 'F8:5B:6E:C2:AE:A8' : address
    };
    this.log('>> SAP-SIM sending msg_mode_change_response ' + JSON.stringify(data));
    this._notify(tlv(2, jsonMsg('msg_mode_change_response', data)));
    if (category === 2) {
      this.log('>> SAP-SIM stopping BLE advertising, handing off to Classic');
      this.onClassicHandoff();
    }
  }

  _sendAccountVerify(accountType) {
    const data = {
      status: 2, // AccountMode.VERIFIED
      account_type: accountType || 'com.osp.app.signin',
      stored_address: '74:F4:41:F7:F4:92',
      address: 'F8:5B:6E:C2:AE:A8'
    };
    this.log('>> SAP-SIM sending msg_account_verify ' + JSON.stringify(data));
    this._notify(tlv(2, jsonMsg('msg_account_verify', data)));
  }

  _sendFeatureExchange() {
    this.sentFeatureExchange = true;
    this.log('>> SAP-SIM sending msg_feature_exchange {new_phone:true}');
    this._notify(tlv(2, jsonMsg('msg_feature_exchange', { new_phone: true })));
  }

  _sendStatusResponse() {
    const data = {
      os_version: 16,
      lock_activation: false,
      new_phone_activation: true,
      account_login: true,
      is_china: false,
      is_kids_mode: false,
      support_bond_loss_recovery: true
    };
    this.log('>> SAP-SIM sending msg_status_response ' + JSON.stringify(data));
    this._notify(tlv(2, jsonMsg('msg_status_response', data)));
  }

  _notify(buf) {
    if (!this.updateValueCallback) {
      this.log('>> SAP-SIM cannot notify, no subscriber');
      return;
    }
    this.log('>> SAP-SIM queue notify total (' + buf.length + ' bytes): ' + buf.toString('hex'));
    this.sendQueue.push(buf);
    this._pumpQueue();
  }

  _pumpQueue() {
    if (this.sending) return;
    const buf = this.sendQueue.shift();
    if (!buf) return;
    this.sending = true;
    // BLE notifications are limited to ATT_MTU-3 bytes; a single large buffer
    // can be silently truncated at the radio layer. Chunk conservatively and
    // let the phone-side parser() (which explicitly supports partial/remaining
    // data) reassemble, same as it would with the real watch's small MTU.
    // One full TLV message is fully drained before the next one starts, so
    // chunks from different messages never interleave on the wire.
    const CHUNK = 20;
    let offset = 0;
    const self = this;
    function sendNext() {
      if (offset >= buf.length) {
        self.sending = false;
        self._pumpQueue();
        return;
      }
      const end = Math.min(offset + CHUNK, buf.length);
      const chunk = buf.slice(offset, end);
      self.log('>> SAP-SIM notify chunk [' + offset + ':' + end + '/' + buf.length + ']: ' + chunk.toString('hex'));
      self.updateValueCallback(chunk);
      offset = end;
      setTimeout(sendNext, 40);
    }
    sendNext();
  }
}

module.exports = { SapSim: SapSim };
