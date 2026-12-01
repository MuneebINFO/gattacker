#!/bin/bash
sudo pkill -f "node advertise.js"
sudo systemctl stop bluetooth
sudo hciconfig hci0 down
sudo HCI_CHANNEL_USER=1 node advertise.js -a devices/7ba090c1d0e5_Galaxy-Watch4-Classic-2VPZ-.adv.json -s devices/7ba090c1d0e5.srv.json -S
