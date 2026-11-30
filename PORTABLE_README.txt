TONE MUTANT — WINDOWS X64 PORTABLE

Extract the entire ZIP into a writable folder and open ToneMutant.exe.
Keep the _internal folder next to the executable. Python is not required to run it.

The interface defaults to English. Choose English, Español or فارسی in Settings;
restart the application to apply the saved setting.

FIRST USE
1. Connect and turn on the keyboard over USB MIDI.
2. Open Settings from the toolbar, File menu or with Ctrl+, and choose the synthesizer model and MIDI ports.
3. Confirm and press F5 to synchronize. Settings are saved in config.cfg.
4. Use Ctrl+S and Ctrl+O to save and open JSON tone files.

KEYBOARD ACCESS
Tab / Shift+Tab: move between controls. Arrow keys: change values or selections.
Enter: confirm a number. F6 / Shift+F6: move between major areas.
F8: focus the latest status message. Escape returns to the previous control.
Alt: access menus. See fuentes/ACCESSIBILITY.md for the full shortcut list.

EXPERIMENTAL FEATURES
Enable Expert Mode in Settings and restart to show the Experimental tab, which contains
readings, snapshots, and controls under investigation.
The read-only JSON inspection tab also requires Expert Mode; JSON file open and save do not.
Initial readings are historical captures, not necessarily the current instrument state.
Experimental editing is disabled until explicitly enabled; unidentified addresses are read-only.
CT-X800 TON export remains experimental.

INCLUDED FILES
config.cfg: local model and MIDI port settings.
fuentes: source code, tests, and documentation.
licencias and LICENSE.md: component licenses and notices.

Automated checks and the packaged startup self-test use simulated MIDI devices. They do
not validate physical MIDI communication or screen-reader use. See fuentes/README.md
for current build instructions and fuentes/ACCESSIBILITY.md for verification limits.
