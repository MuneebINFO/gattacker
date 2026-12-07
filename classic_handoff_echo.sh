#!/bin/bash
set -e
cd /home/rduck/muneeb/gattacker
sudo pkill -9 -f 'node advertise.js' 2>/dev/null || true
sudo pkill -9 -f classic-watch-agent.py 2>/dev/null || true
sudo pkill -9 -f btmon 2>/dev/null || true
sudo pkill -9 -f bluetoothd 2>/dev/null || true
sleep 0.3
sudo hciconfig hci0 up
cd helpers/bdaddr
sudo ./bdaddr -i hci0 F8:5B:6E:C2:AE:A9
cd /home/rduck/muneeb/gattacker
sudo hciconfig hci0 reset
sleep 0.5
sudo hciconfig hci0 lp RSWITCH
sudo rm -f /tmp/bluetoothd_debug.log /tmp/btmon_stdout.log /tmp/script_stdout.log
sudo rm -f classic_rfcomm_capture.log
sudo touch /tmp/bluetoothd_debug.log /tmp/btmon_stdout.log /tmp/script_stdout.log
sudo chmod 666 /tmp/bluetoothd_debug.log /tmp/btmon_stdout.log /tmp/script_stdout.log

for i in 1 2 3 4 5; do
  sudo setsid /tmp/inner_bt_test.sh < /dev/null > /dev/null 2>&1 &
  sleep 1
  if pgrep -x bluetoothd > /dev/null; then
    echo "bluetoothd alive after attempt $i"
    break
  fi
  sleep 0.5
done

sudo setsid /tmp/inner_btmon.sh < /dev/null > /dev/null 2>&1 &
sleep 0.3

for i in 1 2 3 4 5; do
  sudo setsid /tmp/inner_agent.sh < /dev/null > /dev/null 2>&1 &
  sleep 1
  if pgrep -f classic-watch-agent.py > /dev/null; then
    echo "agent alive after attempt $i"
    break
  fi
  sleep 0.5
done

echo HANDOFF_DONE
ps aux | grep -E 'bluetoothd|btmon|classic-watch-agent' | grep -v grep
