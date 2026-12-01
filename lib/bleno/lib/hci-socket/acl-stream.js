var debug = require('debug')('acl-att-stream');

var events = require('events');
var util = require('util');

var crypto = require('./crypto');
var Smp = require('./smp');

var AclStream = function(hci, handle, localAddressType, localAddress, remoteAddressType, remoteAddress) {
  this._hci = hci;
  this._handle = handle;
  this.encypted = false;

  this._smp = new Smp(this, localAddressType, localAddress, remoteAddressType, remoteAddress);
};

util.inherits(AclStream, events.EventEmitter);


AclStream.prototype.write = function(cid, data) {
  this._hci.writeAclDataPkt(this._handle, cid, data);
};

AclStream.prototype.push = function(cid, data) {
  if (data) {
    this.emit('data', cid, data);
  } else {
    this.emit('end');
  }
};

AclStream.prototype.pushEncrypt = function(encrypt) {
  this.encrypted = encrypt ? true : false;

  this.emit('encryptChange', this.encrypted);
};

AclStream.prototype.pushLtkNegReply = function() {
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
};

module.exports = AclStream;
