UNTER DRUCK  /  KSS KASSANDRA  /  BLACKOUT

This card already has Raspberry Pi OS. Keep the existing boot files.
The game does not start automatically. No firmware is installed.

On the Pi, use a terminal as your normal user. Run

  sh /boot/firmware/unter-druck/from-card.sh

If this Pi mounts its boot volume at /boot instead, use

  sh /boot/unter-druck/from-card.sh

The script checks file hashes, copies the game into ~/unter-druck and
verifies it again. It stops if that folder already exists. The remaining
steps use sudo and an internet connection to install dependencies.
Append --copy-only to skip those steps and use the offline demo.

From the Pi desktop you can run the virtual panel without the Arduino.

  cd ~/unter-druck
  python3 app.py simulator

For the physical panel, see docs/INSTALL.md starting at "Check the audio".
The correct speaker output and the switch positions still need testing.
Leave automatic startup disabled until a physical round succeeds.
