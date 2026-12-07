#!/bin/bash
set -e
cd ~/muneeb/gattacker
sudo pkill -9 -f 'node advertise.js' 2>/dev/null || true
sudo pkill -9 -f classic-watch-agent.py 2>/dev/null || true
sudo pkill -9 -f btmon 2>/dev/null || true
sleep 0.3
sudo hciconfig hci0 up
cd helpers/bdaddr
sudo ./bdaddr -i hci0 F8:5B:6E:C2:AE:A8
cd ~/muneeb/gattacker
sudo hciconfig hci0 reset
sleep 0.5
sudo hciconfig hci0 lp RSWITCH
truncate -s 0 /tmp/bluetoothd_debug.log /tmp/btmon_stdout.log /tmp/script_stdout.log classic_rfcomm_capture.log 2>/dev/null || true
sudo chmod 666 /tmp/bluetoothd_debug.log /tmp/btmon_stdout.log /tmp/script_stdout.log 2>/dev/null || true
sudo setsid bash -c 'exec /usr/libexec/bluetooth/bluetoothd -n -d > /tmp/bluetoothd_debug.log 2>&1' < /dev/null > /dev/null 2>&1 &
sleep 1
sudo setsid bash -c 'exec btmon > /tmp/btmon_stdout.log 2>&1' < /dev/null > /dev/null 2>&1 &
sleep 0.3
setsid bash -c 'exec env CLONE_NODE_ID=f1eb387e python3 classic-watch-agent.py >> /tmp/script_stdout.log 2>&1' < /dev/null > /dev/null 2>&1 &
sleep 0.5
echo HANDOFF_DONE
ps aux | grep -E 'bluetoothd|btmon|classic-watch-agent' | grep -v grep
