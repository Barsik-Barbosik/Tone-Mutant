# Maintenance notes

Tone Mutant uses PySide6 for the interface and rtmidi2 for MIDI. The main modules are `ui` (Qt
controls), `services` (MIDI and protocol), `models` and `constants` (parameters), `tests`
(hardware-free tests), and `tools` (capture and packaging).

See [README.md](README.md) for installation, testing, and Windows portable build commands, and
[ACCESIBILIDAD.md](ACCESIBILIDAD.md) for keyboard navigation and verification limits.

Experimental writes remain disabled by default. Historical CT-X800 readings must be distinguished
from current queries. Automated tests and simulated startup checks do not verify physical MIDI,
screen-reader behavior, or audible changes. Preserve format compatibility and third-party notices.
Do not include local environments, signing keys, private configuration, or generated packages in Git.
