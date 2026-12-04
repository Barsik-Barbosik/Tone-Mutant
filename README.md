# Tone Mutant
**Tone Mutant** is a tone editing tool designed for Casio CT-X series keyboards.

## Features
* Real-time control of tone parameters: Allows adjustment of parameters, including DSP effects, for the currently selected keyboard tone.
* Tone randomization: Ability to generate a random tone or randomize specific tone parameters.
* Save tone parameters as TON files: Compatible with the keyboard.
* Save and load tone parameters as JSON-formatted files: For CT-X700 and CT-X800 keyboards, which don't have user memory.
* Save tones directly to the synthesizer's internal memory.
* Rename tones stored in the synthesizer's memory: For better organization.
* Delete tones from the synthesizer's memory.
* Displays a log of incoming and outgoing MIDI messages: For monitoring and debugging.
* Option to send custom MIDI messages.
* Keyboard navigation and accessible labels; see [Accessibility](ACCESSIBILITY.md).
* English, Spanish and Persian interfaces, selectable in **Settings**. Restart to apply a change.
  See [translation instructions](docs/TRANSLATIONS.md) to add another language.
* Experimental CT-X700/800 readings and snapshots, available after enabling Expert Mode in Settings and restarting. Experimental editing is disabled by default.
* A read-only JSON inspection tab is available in Expert Mode. Opening and saving JSON tones works in either mode.

![Application screenshot](screenshot.png)

##### Supported synthesizer models:
```
CT-X5000
CT-X3000 (not tested yet)
CT-X8000IN (not tested yet)
CT-X9000IN (not tested yet)
CT-X700 (not tested yet)
CT-X800 (not tested yet)
```

## Installation and Usage
You can download existing executables from [here](https://github.com/Barsik-Barbosik/Tone-Mutant/releases). Older releases may not include the features described below.

1. Place the application in a writable directory (a configuration file will be created in the same folder).
2. Connect the synthesizer to your PC using a USB cable and turn the synthesizer on.
3. Run **Tone Mutant**.
4. Open **Settings** from the toolbar or File menu to configure the MIDI input and output ports.
5. Once set up, try turning the knobs on your synthesizer to control the parameters.

The **Synchronize Tone** button is used to synchronize data from the synthesizer to the computer. It's provided as a backup, because even though the program has auto-sync, it may fail to trigger if instruments are changed too frequently. Additionally, this button can be used to retrieve tone data if the synthesizer was powered on after **Tone Mutant** was already running.

The **Randomize Tone** button sets random main tone parameters and selects two random DSP modules with random parameters.

**Note:** The initial sound wave of a tone cannot be changed on the fly. For example, if you select a guitar sound, random parameters will be applied to that guitar sound. To achieve a piano-like sound, select any tone from the piano section first. When you save the modified tone as a JSON file, the name and number of the initial tone are saved as 'parent_tone'.

## Running the Application with Python
To run the application directly in Python, follow these steps:

### Dependencies
Make sure you have the following dependencies installed:

- **Python 3.14**
- **PySide6 Essentials 6.10.3** (Qt for Python)
- **rtmidi2 1.5.0** (a Python binding for the RtMidi C++ library)

Use [uv](https://docs.astral.sh/uv/) to create an environment and install the dependencies:
```powershell
uv venv
uv pip install -r requirements-desktop.txt
```
The `.python-version` file selects Python 3.14 when creating a new environment.

### Running the Application
1. Clone or download the source code.
2. Navigate to the project directory.
3. Run the application with Python:
```bash
uv run python main.py
```
4. The application should now be running, and you can proceed with the setup as described in the Installation and Usage section.

### Testing
Run the hardware-free test suite from the project directory in PowerShell:
```powershell
$env:QT_QPA_PLATFORM = 'offscreen'
uv run python -m unittest discover -s tests -v
```
The tests use simulated MIDI devices; physical MIDI and screen-reader behavior remain unverified.

### Building the Windows portable application
On Windows x64, install the build dependencies and run the portable build script:
```powershell
uv venv
uv pip install -r requirements-build.txt
uv run python tools/build_portable.py
```
The script produces `dist/ToneMutant-Windows-x64.zip` and its `.sha256` checksum file.

## Acknowledgments
I would like to thank GitHub user **michgz** for his project ["Tone Tyrant for Casio"](https://github.com/michgz/tonetyrant).
Initially, I only aimed to make the interface of his program a bit more user-friendly, but it eventually grew into a separate project. Additionally, a lot of information about various [MIDI parameters](https://github.com/michgz/ac7maker/tree/master/Documentation%20of%20Casio%20formats) in Casio synthesizers was obtained from the projects in his repository.

## License
This project is licensed under the LGPLv3 License - see the [LICENSE.md](LICENSE.md) file for details.

This project includes some code adapted from Tone Tyrant for Casio, which is licensed under the [MIT License](https://github.com/michgz/tonetyrant/blob/master/LICENSE).

This software uses PySide6. For licensing details, see [Qt for Python Licensing](https://wiki.qt.io/Qt_for_Python_Licensing) and the [Qt Licensing page](https://www.qt.io/licensing/).

This software uses [rtmidi2](https://github.com/gesellkammer/rtmidi2), distributed under the [MIT License](licenses/rtmidi2-MIT.txt).

The portable build uses PyInstaller, distributed under GPLv2 with a special exception for bundled applications; see its [license](https://pyinstaller.org/en/stable/license.html).

Button icons used in this software are licensed under a [Creative Commons Attribution 3.0 License](https://creativecommons.org/licenses/by/3.0/). Fugue Icons and Diagona Icons are property of [Yusuke Kamiyamane](https://p.yusukekamiyamane.com/). Some other icons are the property of [Aha-Soft](http://www.aha-soft.com/free-icons/).

**Company and product names used in this software may be registered trademarks of others.**
