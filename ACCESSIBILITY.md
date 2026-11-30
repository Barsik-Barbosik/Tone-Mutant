# Accessibility and experimental features

Tone Mutant starts in English. The **Language / Idioma** control in Settings offers English and Español; the
selection is saved in `config.cfg` and takes effect after restarting the application.

## Keyboard navigation

| Key | Action |
| --- | --- |
| Tab / Shift+Tab | Move to the next / previous control |
| Arrow keys | Change the selection, tab, or value |
| Type a number and press Enter | Confirm a numeric parameter |
| F6 / Shift+F6 | Move between mixer, editor, and help/log areas |
| F8 | Focus and select the latest status message |
| Escape in the status area | Return focus to the previous control |
| Escape in auxiliary forms | Close the form |
| Ctrl+, | Open Settings |
| F5 | Read parameters from the keyboard |
| Ctrl+S / Ctrl+O | Save / open a JSON tone |
| Ctrl+Shift+S | Export TON (experimental on CT-X800) |
| Alt | Access menus |
| F2 or Enter in the memory table | Rename the selected tone on models with user memory |

Numeric fields have accessible names, descriptions, and ranges. Tab stops on the numeric field
associated with each dial to avoid duplicate stops. Values are confirmed with Enter or when leaving
the field. Controls use native Qt widgets. Status messages are available with F8 or in the log;
the application does not provide a separate speech synthesizer or NVDA-specific announcements.

## Experimental features

Enable Expert Mode in Settings and restart to show the read-only JSON inspection and Experimental tabs. Opening and saving JSON tone files remains available in either mode. The Experimental tab contains read-only address queries and snapshots, controls under investigation,
and open questions. Initial readings come from an earlier capture, not necessarily the current
keyboard state; each row identifies its source. A timed-out query leaves the previous reading in place.
Unknown addresses cannot be written. Experimental parameter editing and hidden DSP effects require
explicit activation. CT-X800 TON export is also experimental.

Snapshots can be saved and compared after changing one setting on the instrument. A response to a
read does not establish a parameter's meaning, writable range, or audible effect. See the historical
[CT-X800 report](docs/CTX800_RESULTS.md) and captures in `captures/` for details.

## Verification and limits

Automated tests cover accessible Qt properties, translations, model limits, MIDI protocol and file
formats, experimental queries, and snapshots. They run without a physical keyboard. The startup
self-test uses simulated MIDI devices; neither it nor automated property checks establish screen-reader
usability or physical MIDI behavior. Complete auditory testing with NVDA, physical disconnect and
reconnect, and experimental sound changes still need validation.

Run the tests on Windows from the repository root after installing the desktop requirements:

```powershell
$env:QT_QPA_PLATFORM = 'offscreen'
uv run python -m unittest discover -s tests -v
uv run python main.py --self-test startup.json
```

See [README.md](README.md) for installation and portable build commands.
