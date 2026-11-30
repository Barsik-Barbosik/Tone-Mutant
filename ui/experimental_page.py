"""Accessible research workspace: captured evidence, bounded reads and opt-in editors."""
import json
from datetime import datetime, timezone
from pathlib import Path

from PySide6.QtCore import Qt, Slot, QTimer
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QLabel,
    QTableWidget, QTableWidgetItem, QAbstractItemView, QPushButton, QTextBrowser,
    QCheckBox, QGridLayout, QComboBox, QFileDialog, QMessageBox)

from constants import constants
from ui.gui_helper import GuiHelper
from ui.i18n import tr
from utils.utils import resource_path

DOCUMENTED_ADVANCED = {42, 44, 80}


class ExperimentalPage(QWidget):
    def __init__(self, parent):
        super().__init__(parent)
        self.core = parent.core
        self.pending = None
        self.observations = {}
        layout = QVBoxLayout(self)
        intro = QLabel(tr("CT-X800 research: a read response does not confirm a parameter's function or range."))
        intro.setWordWrap(True)
        layout.addWidget(intro)
        self.tabs = QTabWidget()
        self.tabs.setAccessibleName(tr('Experimental research sections'))
        layout.addWidget(self.tabs)
        self._create_observations()
        self._create_editors()
        self._create_questions()
        self.core.raw_parameter_signal.connect(self.receive_parameter)
        self.timeout_timer = QTimer(self)
        self.timeout_timer.setSingleShot(True)
        self.timeout_timer.timeout.connect(self._read_timeout)

    def _create_observations(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        self.table = QTableWidget(126, 5)
        self.table.setAccessibleName(tr('Parameters to investigate and recorded readings'))
        self.table.setAccessibleDescription(tr('Read-only table. Use the arrow keys to choose a parameter and Tab to read its current value.'))
        self.table.setHorizontalHeaderLabels([tr('Parameter'), tr('Block'), tr('Hex data'), tr('Source and status'), tr('Interpretation')])
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.horizontalHeader().setStretchLastSection(True)
        for column, width in enumerate((100, 65, 185, 185)):
            self.table.setColumnWidth(column, width)
        self.row_for = {}
        path = Path(resource_path("captures/ctx800-survey-20261019.json"))
        capture = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"requests": []}
        entries = {entry["parameter"]: entry for entry in capture["requests"]}
        known = {p.param_number: tr(p.name) for p in self.core.tone.main_parameter_list + self.core.tone.advanced_parameter_list if p.block0 == 0}
        for row, parameter in enumerate(list(range(123)) + [200, 201, 202]):
            self.row_for[(parameter, 0)] = row
            entry = entries.get(parameter, {})
            reply = entry.get("reply")
            values = reply["data"] if reply else None
            self.observations[(parameter, 0)] = {"parameter": parameter, "block": 0, "data": values,
                                                "origin": "captura inicial del 19/10/2026" if entry else "sin consultar"}
            cells = [str(parameter), "0", self._hex(values),
                     tr('Initial capture') if reply else tr('No response in capture') if entry else tr('Not queried'),
                     known.get(parameter, tr('Function or scale not yet identified'))]
            for column, text in enumerate(cells):
                self.table.setItem(row, column, QTableWidgetItem(text))
        self.table.setCurrentCell(0, 0)
        layout.addWidget(self.table)
        buttons = QHBoxLayout()
        self.read_button = QPushButton(tr('Read selected'))
        self.read_button.setAccessibleDescription(tr("Reads the selected parameter's current value. This request does not write values."))
        self.read_button.clicked.connect(self.read_selected)
        save = QPushButton(tr('Save snapshot…'))
        save.clicked.connect(self.save_snapshot)
        compare = QPushButton(tr('Compare with snapshot…'))
        compare.clicked.connect(self.compare_snapshot)
        for button in (self.read_button, save, compare):
            buttons.addWidget(button)
        layout.addLayout(buttons)
        self.result = QTextBrowser()
        self.result.setAccessibleName(tr('Experimental read or comparison result'))
        self.result.setMaximumHeight(130)
        self.result.setPlainText(tr('Initial readings are from the October 19, 2026 session. Read a parameter to update it. You can change a setting on the keyboard and compare snapshots.'))
        layout.addWidget(self.result)
        self.tabs.addTab(page, tr('Readings and snapshots'))

    @staticmethod
    def _hex(values):
        return " ".join("{:02X}".format(value) for value in values) if values is not None else tr('No data')

    def _announce(self, text):
        self.result.setPlainText(text)
        self.core.show_status_msg(text, 6000)

    def read_selected(self):
        row = self.table.currentRow()
        if row < 0 or self.pending is not None:
            return
        parameter, block = int(self.table.item(row, 0).text()), int(self.table.item(row, 1).text())
        self.pending = (parameter, block)
        self.read_button.setEnabled(False)
        self._announce(tr('Reading parameter {} in block {}…').format(parameter, block))
        self.timeout_timer.start(1500)
        # The finite list uses the same addresses as the original TON reader.
        length_field = 15 if parameter in (0, 84) else 13 if parameter == 87 else 0
        self.core.request_custom_parameter(parameter, block, 3, 3, 0, length_field)

    @Slot(int, int, object)
    def receive_parameter(self, parameter, block, values):
        if (parameter, block) != self.pending:
            return
        self.timeout_timer.stop()
        row = self.row_for[(parameter, block)]
        old = self.observations[(parameter, block)]["data"]
        self.observations[(parameter, block)] = {"parameter": parameter, "block": block, "data": list(values),
                                                "origin": datetime.now(timezone.utc).isoformat()}
        self.table.item(row, 2).setText(self._hex(values))
        self.table.item(row, 3).setText(tr('Current reading'))
        self.pending = None
        self.read_button.setEnabled(True)
        self._announce(tr('Parameter {}: {}. {}').format(parameter, self._hex(values),
                       tr('Changed since the previous reading.') if old != list(values) else tr('Unchanged since the previous reading.')))

    def _read_timeout(self):
        if self.pending:
            parameter, block = self.pending
            self.table.item(self.row_for[self.pending], 3).setText(tr('No response within 1.5 seconds'))
            self.pending = None
            self.read_button.setEnabled(True)
            self._announce(tr('Parameter {} did not respond in time. This does not confirm it is unavailable.').format(parameter))

    def snapshot(self):
        return {"format": "ToneMutant experimental v1", "model": self.core.tone.synthesizer_model,
                "values": list(self.observations.values())}

    def save_snapshot(self):
        filename, _ = QFileDialog.getSaveFileName(self, tr('Save experimental snapshot'), "instantanea.json", tr('JSON files (*.json)'))
        if filename:
            try:
                Path(filename).write_text(json.dumps(self.snapshot(), ensure_ascii=False, indent=2), encoding="utf-8")
                self._announce(tr('Snapshot saved.'))
            except OSError as error:
                QMessageBox.warning(self, tr('Could not save'), str(error))

    def compare_snapshot(self):
        filename, _ = QFileDialog.getOpenFileName(self, tr('Compare with experimental snapshot'), "", tr('JSON files (*.json)'))
        if filename:
            try:
                data = json.loads(Path(filename).read_text(encoding="utf-8"))
                if data.get("format") != "ToneMutant experimental v1":
                    raise ValueError(tr('The file is not a Tone Mutant experimental snapshot.'))
                differences = []
                for old in data["values"]:
                    key = (old["parameter"], old["block"])
                    current = self.observations.get(key)
                    if current and current["data"] != old["data"]:
                        differences.append(tr('Parameter {}, block {}: {} → {}').format(*key, self._hex(old["data"]), self._hex(current["data"])))
                self._announce("\n".join(differences) if differences else tr('No differences from the selected snapshot.'))
            except (OSError, ValueError, KeyError, TypeError) as error:
                QMessageBox.warning(self, tr('Could not compare'), str(error))

    def _create_editors(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        self.enable_editing = QCheckBox(tr('Enable editing of controls under investigation'))
        self.enable_editing.setAccessibleDescription(tr('Enables inherited parameters whose function or scale has not been verified on the CT-X800. Unidentified addresses remain read-only.'))
        layout.addWidget(self.enable_editing)
        self.editors = QWidget()
        self.editor_grid = QGridLayout(self.editors)
        layout.addWidget(self.editors)
        self.editors.setEnabled(False)
        self.enable_editing.toggled.connect(self.editors.setEnabled)
        self.refresh_editors()
        effects = QHBoxLayout()
        label = QLabel(tr('Experimental effect:'))
        self.effect_combo = QComboBox()
        self.effect_combo.setAccessibleName(tr('Experimental DSP effect'))
        for module in constants.ALL_DSP_MODULES:
            if "(hidden)" in module.name:
                self.effect_combo.addItem(tr(module.name), module.id)
        label.setBuddy(self.effect_combo)
        self.layer_combo = QComboBox()
        self.layer_combo.setAccessibleName(tr('DSP slot for the experimental effect'))
        for index in range(4):
            self.layer_combo.addItem("DSP {}".format(index + 1), index)
        self.apply_effect = QPushButton(tr('Apply experimental effect'))
        self.apply_effect.setEnabled(False)
        self.enable_editing.toggled.connect(self.apply_effect.setEnabled)
        self.apply_effect.clicked.connect(self._apply_effect)
        for widget in (label, self.effect_combo, self.layer_combo, self.apply_effect):
            effects.addWidget(widget)
        layout.addLayout(effects)
        layout.addStretch()
        self.tabs.addTab(page, tr('Controls under investigation'))

    def refresh_editors(self):
        GuiHelper.clear_layout(self.editor_grid)
        parameters = [p for p in self.core.tone.advanced_parameter_list if p.param_number not in DOCUMENTED_ADVANCED]
        GuiHelper.fill_qgrid_with_params(self.editor_grid, parameters, constants.RIGHT_SIDE_ADVANCED_PARAMS,
                                        self._change_parameter)

    def _change_parameter(self, parameter):
        if self.enable_editing.isChecked():
            self.core.send_parameter_change_sysex(parameter)

    def _apply_effect(self):
        if self.enable_editing.isChecked():
            self.core.update_dsp_module_from_list(self.layer_combo.currentData(), self.effect_combo.currentData())

    def _create_questions(self):
        questions = QTextBrowser()
        questions.setAccessibleName(tr('Open CT-X800 research questions'))
        questions.setHtml(tr('<h2>Research questions</h2>\n        <p><b>Unidentified addresses.</b> What changes when one keyboard setting is changed manually? Compare readings before and after. A response does not confirm an audible function.</p>\n        <p><b>Parameters 100, 101 and 106.</b> These return five bytes. Their meaning, scale and writable status are unconfirmed.</p>\n        <p><b>Attack and release.</b> The conversion table comes from the original project and needs comparison with known manual CT-X800 settings.</p>\n        <p><b>DSP slots.</b> Four slots respond, but this does not demonstrate that the CT-X800 processes four effects at once.</p>\n        <p><b>Hidden inherited effects.</b> Multiple chorus, piano body and hollow body need listening and range verification.</p>\n        <p><b>Wave tables, A/B timbres and events.</b> Reading values does not establish that changes apply in real time.</p>\n        <p><b>Addresses 200–202.</b> These did not respond in the initial capture. They may require another category, memory, block or context.</p>\n        <p><b>Section rules.</b> Unidentified addresses are read-only. Inherited controls require explicit editing enablement. Experimental snapshots cannot be loaded as tones.</p>'))
        self.tabs.addTab(questions, tr('Open questions'))
