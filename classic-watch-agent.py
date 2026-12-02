#!/usr/bin/env python3
import dbus
import dbus.service
import dbus.mainloop.glib
from gi.repository import GLib
import socket
import os
import threading
import time

AGENT_PATH = "/test/agent"
ADAPTER_PATH = "/org/bluez/hci0"
WEAR_TRANSPORT_UUID = "0000ae00-ebae-4526-9511-8357c35d7be2"
SECOND_CHANNEL_UUID = "5e8945b0-9525-11e3-a5e2-0800200c9a66"
LOGFILE = "/home/rduck/muneeb/gattacker/classic_rfcomm_capture.log"
HANDSHAKE_RESPONSE_HEX = "0000006c0a4a3a480a086638356236656332121c47616c6178792057617463683420436c617373696320283256505a29189582a6efc79e8491112003281530003a0a3738353032343035373758256001121a66383562365f574154434834434c41535349433256505a41453818012001"

def log(msg):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with open(LOGFILE, "a") as f:
        f.write(line + "\n")

class AutoAcceptAgent(dbus.service.Object):
    @dbus.service.method("org.bluez.Agent1", in_signature="", out_signature="")
    def Release(self):
        log("Agent Release")

    @dbus.service.method("org.bluez.Agent1", in_signature="os", out_signature="")
    def AuthorizeService(self, device, uuid):
        log(f"AuthorizeService {device} {uuid}")
        return

    @dbus.service.method("org.bluez.Agent1", in_signature="o", out_signature="s")
    def RequestPinCode(self, device):
        log(f"RequestPinCode {device}")
        return "0000"

    @dbus.service.method("org.bluez.Agent1", in_signature="o", out_signature="u")
    def RequestPasskey(self, device):
        log(f"RequestPasskey {device}")
        return dbus.UInt32(0)

    @dbus.service.method("org.bluez.Agent1", in_signature="ouq", out_signature="")
    def DisplayPasskey(self, device, passkey, entered):
        log(f"DisplayPasskey {device} {passkey:06d} entered={entered}")

    @dbus.service.method("org.bluez.Agent1", in_signature="os", out_signature="")
    def DisplayPinCode(self, device, pincode):
        log(f"DisplayPinCode {device} {pincode}")

    @dbus.service.method("org.bluez.Agent1", in_signature="ou", out_signature="")
    def RequestConfirmation(self, device, passkey):
        log(f"RequestConfirmation {device} passkey={passkey:06d} -> auto-accept")
        return

    @dbus.service.method("org.bluez.Agent1", in_signature="o", out_signature="")
    def RequestAuthorization(self, device):
        log(f"RequestAuthorization {device} -> auto-accept")
        return

    @dbus.service.method("org.bluez.Agent1", in_signature="", out_signature="")
    def Cancel(self):
        log("Agent Cancel")


class RFCOMMProfile(dbus.service.Object):
    def __init__(self, bus, path, name):
        super().__init__(bus, path)
        self.name = name

    @dbus.service.method("org.bluez.Profile1", in_signature="", out_signature="")
    def Release(self):
        log(f"[{self.name}] Profile Release")

    @dbus.service.method("org.bluez.Profile1", in_signature="", out_signature="")
    def Cancel(self):
        log(f"[{self.name}] Profile Cancel")

    @dbus.service.method("org.bluez.Profile1", in_signature="oha{sv}", out_signature="")
    def NewConnection(self, device, fd, fd_properties):
        log(f"[{self.name}] NewConnection from {device}, fd_properties={dict(fd_properties)}")
        raw_fd = fd.take()
        sock = socket.fromfd(raw_fd, socket.AF_UNIX, socket.SOCK_STREAM)
        sock.setblocking(True)
        os.close(raw_fd)
        t = threading.Thread(target=self._handle, args=(sock, device), daemon=True)
        t.start()

    def _handle(self, sock, device):
        log(f"[{self.name}] RFCOMM channel open with {device}, logging all bytes to {LOGFILE}")
        try:
            while True:
                data = sock.recv(4096)
                if not data:
                    log(f"[{self.name}] RFCOMM channel closed by {device}")
                    break
                log(f"[{self.name}] RECV ({len(data)} bytes) hex: {data.hex()}")
                if self.name == "SecondChannel":
                    response = bytes.fromhex(HANDSHAKE_RESPONSE_HEX)
                    sock.sendall(response)
                    log(f"[{self.name}] SENT ({len(response)} bytes) hex: {response.hex()}")
        except Exception as e:
            log(f"[{self.name}] RFCOMM error: {e}")

    @dbus.service.method("org.bluez.Profile1", in_signature="o", out_signature="")
    def RequestDisconnection(self, device):
        log(f"[{self.name}] RequestDisconnection {device}")


dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
bus = dbus.SystemBus()

agent = AutoAcceptAgent(bus, AGENT_PATH)
wear_transport_profile = RFCOMMProfile(bus, "/test/profile_weartransport", "WearTransport")
second_channel_profile = RFCOMMProfile(bus, "/test/profile_second", "SecondChannel")

props = dbus.Interface(bus.get_object("org.bluez", ADAPTER_PATH), "org.freedesktop.DBus.Properties")
props.Set("org.bluez.Adapter1", "Alias", "Galaxy Watch4 Classic (2VPZ)")
props.Set("org.bluez.Adapter1", "Discoverable", True)
props.Set("org.bluez.Adapter1", "Pairable", True)
props.Set("org.bluez.Adapter1", "DiscoverableTimeout", dbus.UInt32(0))

agent_manager = dbus.Interface(bus.get_object("org.bluez", "/org/bluez"), "org.bluez.AgentManager1")
agent_manager.RegisterAgent(AGENT_PATH, "NoInputNoOutput")
agent_manager.RequestDefaultAgent(AGENT_PATH)

profile_manager = dbus.Interface(bus.get_object("org.bluez", "/org/bluez"), "org.bluez.ProfileManager1")

wear_transport_opts = {
    "Name": "WearTransport",
    "Role": "server",
    "RequireAuthentication": dbus.Boolean(False),
    "RequireAuthorization": dbus.Boolean(False),
    "AutoConnect": dbus.Boolean(False),
    "Channel": dbus.UInt16(22),
}
profile_manager.RegisterProfile("/test/profile_weartransport", WEAR_TRANSPORT_UUID, wear_transport_opts)

second_channel_opts = {
    "Name": "SecondChannel",
    "Role": "server",
    "RequireAuthentication": dbus.Boolean(False),
    "RequireAuthorization": dbus.Boolean(False),
    "AutoConnect": dbus.Boolean(False),
    "Channel": dbus.UInt16(23),
}
profile_manager.RegisterProfile("/test/profile_second", SECOND_CHANNEL_UUID, second_channel_opts)

log("Agent + WearTransport + SecondChannel RFCOMM profiles registered. Discoverable as 'Galaxy Watch4 Classic (2VPZ)'. Waiting...")
GLib.MainLoop().run()
