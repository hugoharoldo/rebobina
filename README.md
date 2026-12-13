# Rebobina

**English** · [Português](README.pt-BR.md)

A small audio and video player for Linux that can **play backwards** and go from
**0.1x to 10x** speed. Built with Python, GTK 3 and libmpv.

The interface is in Portuguese. Translations are welcome.

![Rebobina playing a video with the playlist open](docs/video.png)
![Rebobina playing audio](docs/audio.png)

## Features

**Playback**
- Audio and video, using every format your libmpv build supports
- Play / pause, seek bar with elapsed and total time, previous / next
- Speed from 0.1x to 10x on a logarithmic slider (1x in the middle), keeping the pitch,
  with a `1x` button to reset
- Reverse playback: audio and video run backwards, with pause, speed and seeking
  still working. Every click on the button resets the speed to 1x
- Volume slider and mute

**Playlist**
- Show or hide a side panel with the current track highlighted; click a row to play it
- Opening one file lists every audio and video file of its folder, in natural order
- Opening or dropping several files lists only those

**Window**
- Open with the button, drag and drop, or a double click in the file manager
- Single instance: opening another file reuses the window
- Fullscreen; the cursor hides after 2 s
- Album art (embedded, or a `cover.jpg` in the folder)
- The file chooser reopens in the folder of the last audio file
- Dark theme, compact layout on narrow windows

## Keyboard shortcuts

| Key | Action |
|---|---|
| Space | play / pause |
| ← → | back / forward 5 s |
| ↑ ↓ | volume |
| `[` `]` | speed |
| Backspace | speed 1x |
| M | mute |
| R | reverse direction |
| N / P | next / previous |
| L | show / hide playlist |
| F or double click | fullscreen |
| Esc | leave fullscreen |
| Ctrl+O / Ctrl+Q | open / quit |

## Install

Tested on Linux Mint 22.3 (XFCE, X11). It should work on Ubuntu 24.04 and other
Debian-based systems, but that has not been tested; reports are welcome.

```sh
sudo apt install git python3-gi gir1.2-gtk-3.0 python3-mpv
git clone https://github.com/hugoharoldo/rebobina.git
cd rebobina
./install.sh
```

`install.sh` installs for your user only (no `sudo`) and **makes Rebobina the default
application for MP4 and for audio files** (MP3, M4A, AAC, FLAC, OGG, Opus, WAV, WMA, AIFF).
Other video formats keep their current application.

To try it without installing: `python3 rebobina.py file.mp4`

To update: `git pull && ./install.sh`

To remove it and restore your previous default applications: `./uninstall.sh`

## Known limitations

- Reverse playback of video is demanding. 720p kept up on the test machine (4 cores);
  1080p fell slightly behind, and 1080p with sparse keyframes (one every 8 s) stutters badly.
- The video is embedded through an X11 window. On Wayland it asks for XWayland, which
  has not been tested.
- Machines without GPU acceleration have not been tested.

## Contributing

Bug reports, ideas and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md)
and the [open issues](https://github.com/hugoharoldo/rebobina/issues).

## License

Copyright © 2026 Hugo Haroldo

Rebobina is free software: you can redistribute it and/or modify it under the terms of
the GNU General Public License, version 3 or (at your option) any later version.
It comes with no warranty. See [LICENSE](LICENSE).

### Dependencies

They are installed from your distribution and are not included in this repository.

| Component | License |
|---|---|
| [python-mpv](https://github.com/jaseg/python-mpv) | GPL-2.0-or-later or LGPL-2.1-or-later |
| [mpv / libmpv](https://mpv.io) | GPL-2.0-or-later (LGPL-2.1-or-later in some builds) |
| [GTK 3](https://www.gtk.org) | LGPL-2.0-or-later |
| [PyGObject](https://pygobject.gnome.org) | LGPL-2.1-or-later |

Icons come from your system theme. Codecs come from your system's FFmpeg.
