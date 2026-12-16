# XR Remote

Simple graphical remote controller, similar to X AIR Edit, for the Behringer
XR16 and XR18 digital mixers.

## Requirements

- Python 3.10 or newer, including Tkinter
- `python-osc`

## Installation and run

```sh
pip install -r requirements.txt
python xr16_xr18_remote.py
```

## Use

- Double-left-click a channel name at the top (CH01-CH18) to open a window
  with the other channel parameters.
- Double-left-click a channel number at the bottom to change the channel name.
- Right-click a channel number at the bottom to change its colour.

The last mixer IP address is stored in `xr_remote_config.json` next to the
script. That file and `xr_remote.log` are local runtime files and are ignored
by Git.

## Tests

```sh
python -m unittest discover -s tests -v
```

<img width="1342" height="672" alt="XR Remote screenshot" src="https://github.com/user-attachments/assets/50220876-86f9-4fd9-8c68-750cedc490b2" />
