#!/bin/bash
read -r nombre pkg url < apks.txt
curl -fsSL -o app.apk "$url" && adb install -r app.apk && python3 usa.py "$pkg"
