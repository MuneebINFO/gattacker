#!/usr/bin/env python3
PATH = "devices/7ba090c1d0e5.srv.json"

with open(PATH, "r", encoding="utf-8") as f:
    src = f.read()

old = '''"uuid": "2b3a",
                "name": null,
                "properties": [
                    "read"
                ],
                "value": "01",'''

new = '''"uuid": "2b3a",
                "name": null,
                "properties": [
                    "read"
                ],
                "value": "00",'''

n = src.count(old)
if n != 1:
    raise SystemExit("FAILED: found " + str(n) + " occurrence(s), expected exactly 1 -- aborting, nothing written")

src = src.replace(old, new, 1)

with open(PATH, "w", encoding="utf-8") as f:
    f.write(src)

print("patched: Server Supported Features 01 -> 00 (disable EATT bit)")
