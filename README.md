# Tone Mutant

Tone Mutant is a tone editor for Casio CT-X series keyboards. It uses Qt 6 and rtmidi2.
The interface starts in English. Use **Language** to select English or Español; restart the
application to apply the saved preference.

## Features

- Adjust tone parameters and DSP effects in real time, or randomize a tone or individual parameters.
- Save and load tones as JSON, export TON files, and manage tones in supported keyboard memory.
- View incoming and outgoing MIDI messages and send custom messages.
- Navigate controls by keyboard; see [Accessibility](ACCESIBILIDAD.md) for shortcuts and limitations.
- Inspect experimental CT-X700/800 readings and snapshots. Experimental editing is disabled by default.

![Application screenshot](screenshot.png)

The original supported model list includes CT-X5000, CT-X3000, CT-X8000IN, CT-X9000IN,
CT-X700 and CT-X800. Hardware behavior varies by model; experimental CT-X800 features and
the current MIDI binding have not been fully validated on a physical keyboard.

## Getting started

1. Connect and turn on the keyboard using a USB MIDI connection.
2. Start Tone Mutant from source or from a compatible portable build.
3. Open **File → Settings** (Ctrl+,) and select the synthesizer model and MIDI input and output ports.
4. Use **Synchronize Tone** (F5) to read the current tone.

The configuration is stored in `config.cfg`. Automatic synchronization may miss rapid instrument
changes, so use **Synchronize Tone** when needed. **Randomize Tone** changes the main parameters and
selects two DSP modules. The initial sound wave cannot be changed on the fly; select the desired base
tone on the keyboard first. JSON files retain the parent tone name and number.

## Run from source

The documented Windows x64 environment uses Python 3.12, PySide6 Essentials 6.10.3, and rtmidi2 1.5.0.
The `.python-version` file selects Python 3.12 when creating an environment with [uv](https://docs.astral.sh/uv/).
From the repository root:

```powershell
uv venv
uv pip install -r requirements-desktop.txt
uv run python main.py
```

If `.venv` already exists with a different Python version, recreate it with Python 3.12 before installing.
The original project's [releases](https://github.com/Barsik-Barbosik/Tone-Mutant/releases) may contain
older versions and do not necessarily include the features described here.

## Tests

Run the hardware-free suite from the repository root. In PowerShell:

```powershell
$env:QT_QPA_PLATFORM = 'offscreen'
uv run python -m unittest discover -s tests -v
```

The suite and startup self-test use simulated MIDI devices and do not validate physical communication
or screen-reader behavior. See [Accessibility](ACCESIBILIDAD.md) for keyboard navigation and the
[CT-X800 diagnostic report](docs/RESULTADOS_CTX800.md) for historical instrument readings.

## Build a Windows portable package

On Windows x64, install the build requirements in the environment and run the build script:

```powershell
uv venv
uv pip install -r requirements-build.txt
uv run python tools/build_portable.py
```

The script creates `dist/ToneMutant-ES-Windows-x64.zip` and `dist/SHA256.txt`, and runs a packaged
startup self-test with simulated MIDI devices. Extract the entire ZIP and keep `_internal` beside
`ToneMutant-ES.exe`. A build of the current revision has not been verified on physical MIDI hardware.

## Acknowledgments

Tone Mutant builds on [Tone Tyrant for Casio](https://github.com/michgz/tonetyrant) by michgz and
information on [Casio MIDI parameters](https://github.com/michgz/ac7maker/tree/master/Documentation%20of%20Casio%20formats).

## Licenses

Tone Mutant is licensed under the LGPLv3; see [LICENSE.md](LICENSE.md). Adapted Tone Tyrant code is
licensed under the [MIT License](https://github.com/michgz/tonetyrant/blob/master/LICENSE).
PySide6 and Qt have their own LGPL, GPL, and commercial licensing options; see
[Qt for Python licensing](https://wiki.qt.io/Qt_for_Python_Licensing) and [Qt licensing](https://www.qt.io/licensing/).
[rtmidi2](https://github.com/gesellkammer/rtmidi2) is MIT licensed; its notice is in
[licenses/rtmidi2-MIT.txt](licenses/rtmidi2-MIT.txt). PyInstaller is distributed under GPLv2 with a
special exception for bundled applications; see its [license](https://pyinstaller.org/en/stable/license.html).

Button icons are licensed under [Creative Commons Attribution 3.0](https://creativecommons.org/licenses/by/3.0/).
Fugue Icons and Diagona Icons are by [Yusuke Kamiyamane](https://p.yusukekamiyamane.com/); some other icons
are by [Aha-Soft](http://www.aha-soft.com/free-icons/). Company and product names may be trademarks of others.
