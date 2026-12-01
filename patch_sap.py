import re

path = 'advertise.js'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

orig = content

# 1. require + shared instance, right after the existing requires (anchor: utils require)
anchor = "var utils = require('./lib/utils')"
assert anchor in content, "anchor for require not found"
inject_require = anchor + "\nvar SapSim = require('./sap-sim').SapSim;\nvar sapSim = new SapSim(console.log);\nvar SAP_SIM_UUID = '2fb6a5aa12194129bc97dd4df70613cd';\n"
content = content.replace(anchor, inject_require, 1)

# 2. onWriteRequest: inject special-case at top of the function body
old_write = """          onWriteRequest: function(data, offset, withoutResponse, callback) {
                    var peripheralId = this.peripheralId;
                    var serviceUuid = this.serviceUuid;
                    var uuid = this.uuid;

                    console.log('>> Write:  '.blue + getServiceNames(serviceUuid,uuid) + ' : '+ data.toString('hex').blue.inverse + ' (' + utils.hex2a(data.toString('hex'))+')');"""
new_write = """          onWriteRequest: function(data, offset, withoutResponse, callback) {
                    var peripheralId = this.peripheralId;
                    var serviceUuid = this.serviceUuid;
                    var uuid = this.uuid;

                    if (uuid === SAP_SIM_UUID) {
                      return sapSim.onWriteRequest(data, offset, withoutResponse, callback);
                    }

                    console.log('>> Write:  '.blue + getServiceNames(serviceUuid,uuid) + ' : '+ data.toString('hex').blue.inverse + ' (' + utils.hex2a(data.toString('hex'))+')');"""
assert old_write in content, "onWriteRequest pattern not found"
content = content.replace(old_write, new_write, 1)

# 3. onSubscribe: inject special-case at top of the function body
old_sub = """          onSubscribe: function(maxValueSize, updateValueCallback) { // optional notify/indicate subscribe handler, function(maxValueSize, updateValueCallback) { ...}
                    var peripheralId = this.peripheralId;
                    var serviceUuid = this.serviceUuid;
                    var uuid = this.uuid;


                    if (servicesLookup[serviceUuid]) {"""
new_sub = """          onSubscribe: function(maxValueSize, updateValueCallback) { // optional notify/indicate subscribe handler, function(maxValueSize, updateValueCallback) { ...}
                    var peripheralId = this.peripheralId;
                    var serviceUuid = this.serviceUuid;
                    var uuid = this.uuid;

                    if (uuid === SAP_SIM_UUID) {
                      return sapSim.onSubscribe(updateValueCallback);
                    }

                    if (servicesLookup[serviceUuid]) {"""
assert old_sub in content, "onSubscribe pattern not found"
content = content.replace(old_sub, new_sub, 1)

assert content != orig
with open(path, 'w', encoding='utf-8') as f:
    f.write(content)

print("patched OK")
