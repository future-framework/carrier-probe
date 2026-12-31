#!/bin/bash
# SuperCI for Mac as published, its icon hidden and pressed, and opened twice.
set -u
mkdir -p shots
say() { echo; echo "=== $*"; }
shot() { screencapture -x "shots/$1.png" 2>&1 | head -2; }
swiftc -O -o look look.swift 2>&1 | grep -i 'error' ; sw_vers | tr '\n' ' '; echo
./look trust; csrutil status; whoami
curl -q -sSL --fail -o app.zip https://github.com/supercorp-ai/superci/releases/download/v0.33.1/SuperCI-mac.zip && ditto -xk app.zip app && rm -rf /Applications/SuperCI.app && mv app/SuperCI.app /Applications/
xattr -dr com.apple.quarantine /Applications/SuperCI.app
say "opened the first time"; open /Applications/SuperCI.app; sleep 5; ./look windows --all; shot 1-opened
say "opened again, as from Finder or Spotlight"; open /Applications/SuperCI.app; sleep 3; ./look windows; shot 2-opened-again
say "its icon pressed, shown"; ./look press; sleep 2; ./look windows; shot 3-pressed-shown
./look press; sleep 1
say "its icon switched off in macOS's own list"; ./look switch off; sleep 3; ./look windows --all; ./look press; sleep 2; ./look windows; shot 4-pressed-switched-off
./look switch on; sleep 1
osascript -e 'quit app "SuperCI"'; sleep 2; pkill -x SuperCI; sleep 1
say "its icon switched off before it starts"; ./look switch off; sleep 1; open /Applications/SuperCI.app; sleep 4; ./look windows --all; ./look press; sleep 2; ./look windows; shot 5-off-from-the-start
./look switch on; pkill -x SuperCI; sleep 1
say "its icon hidden from the start (AppKit's own visibility)"; defaults write dev.superci.mac "NSStatusItem Visible Item-0" -bool false
open --env SUPERCI_APP_OPEN=menu /Applications/SuperCI.app; sleep 4; ./look windows --all; shot 6-not-visible
pkill -x SuperCI; defaults delete dev.superci.mac "NSStatusItem Visible Item-0"; sleep 1
say "pushed off the screen by another app's wide item"; open /Applications/SuperCI.app; sleep 3; ./look wide 14 & sleep 4; ./look windows --all; ./look press; sleep 2; ./look windows; shot 7-pushed-off
wait; pkill -x SuperCI
ls -la shots
exit 0
