"""Exercise the real rtmidi2 API without opening a hardware port."""
import unittest
from collections import deque

import rtmidi2
from PySide6.QtCore import QReadWriteLock

from services.midi_service import MidiService
from services.tyrant_midi_service import TyrantMidiService


class RecordingCore:
    def __init__(self):
        self.errors = []

    def log(self, message):
        pass

    def show_error_msg(self, message):
        self.errors.append(message)


class RtMidi2Tests(unittest.TestCase):
    def test_sysex_send_uses_supported_message_type(self):
        service = object.__new__(MidiService)
        service.core = RecordingCore()
        service.lock = QReadWriteLock()
        service.active_sync_job_count = 0
        service.input_open = service.output_open = True
        service.midi_out = rtmidi2.MidiOut()
        # The actual output remains closed; RtMidi discards the message.
        service.send_sysex("F0 44 F7")
        self.assertEqual(service.core.errors, [])
        self.assertEqual(service.active_sync_job_count, 1)

    def test_callbacks_receive_message_and_timestamp_separately(self):
        service = object.__new__(MidiService)
        service.core = RecordingCore()
        service.lock = QReadWriteLock()
        service.active_sync_job_count = 0
        service.bank_select_msg_queue = deque()
        service.process_message([], 0.25)
        tyrant = TyrantMidiService()
        tyrant.process_message([0xF8], 0.25)


if __name__ == "__main__":
    unittest.main()
