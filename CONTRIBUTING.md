# Contributing to Rebobina

**English** · [Português](CONTRIBUTING.pt-BR.md)

Thanks for helping. Issues and pull requests can be written in English or Portuguese.

## Ways to help

- Report a bug, or confirm one on your system
- Test on another distribution, on Wayland or without GPU acceleration
- Pick an issue labelled `good first issue` or `help wanted`
- Questions and ideas go to [Discussions](https://github.com/hugoharoldo/rebobina/discussions)

## Development

```sh
sudo apt install python3-gi gir1.2-gtk-3.0 python3-mpv
python3 rebobina.py path/to/file.mp3
python3 -m unittest
```

Everything is in `rebobina.py`: helper functions at the top (tested in `test_rebobina.py`),
the window in `PlayerWindow`, the CSS in `STYLE`.

Things to keep in mind:
- The video is a native X11 child window, so GTK widgets cannot be drawn over it.
- GTK 3 CSS is not web CSS: layout is done in code.
- Controls do not take keyboard focus, so shortcuts keep working.
- UI text is in Portuguese.

## Pull requests

1. Fork and create a branch from `main`.
2. Keep each pull request to one change.
3. Add a test when the change has logic that can be tested without a window.
4. Run `python3 -m unittest` and try the change in the app.
5. Say what you tested and on which system.

By contributing you agree that your contribution is licensed under
[GPL-3.0-or-later](LICENSE). There is no contributor license agreement. Only submit code
you have the right to license that way.

## Behaviour

Be respectful and assume good faith. Harassment, personal attacks and publishing other
people's private information are not accepted; the maintainer may remove such content and
block whoever posts it. To report abuse privately, use GitHub's "Report content" option.
