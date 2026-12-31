# URFD-NG Announcements

Audio files and service scripts for playing announcements on URFD-NG reflectors.

Designed for headless Raspberry Pis that you manage remotely.

## Setup on a Raspberry Pi (headless)

```bash
# Install the websockets library (system package preferred on Debian/Raspberry Pi OS)
sudo apt update
sudo apt install -y python3-websockets

# Clone this repo
git clone https://github.com/NA9VY/urfd-announcements.git
cd urfd-announcements
```

## Configure the service in urfd.ini

```ini
[Private]
Enable = true
Channels = 2

[Service.announce]
Token = YOUR_TOKEN_HERE
Allow = announce
Callsign = ANNOUNCE
Name = ANNOUNCE
Links = false
```

Reload urfd after changing the config (`SIGHUP` or the setup script reload).

## Run the announcement service

```bash
export URFD_TOKEN=YOUR_TOKEN_HERE
python3 announce.py
```

Place `announcement.wav` (8000 Hz, mono, 16-bit PCM) in the same directory as the script.

## Audio format

WAV files must be:
- 8000 Hz sample rate
- Mono
- 16-bit PCM

Convert with:
```bash
ffmpeg -i input.mp3 -ar 8000 -ac 1 -sample_fmt s16 announcement.wav
```

## Notes

- The script currently plays the announcement when the module has been free for a while.
- Adjust `MODULE` and `MIN_GAP` inside `announce.py` as needed.
- Keep tokens out of the repository; use environment variables.
