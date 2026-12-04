from tests.qt_helpers import synchronize_tone_with_synth
from ui.i18n import tr
"""Native Qt regression checks. MIDI services are replaced; no hardware is used."""
import os
import configparser
import tempfile
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QWidget, QSpinBox, QComboBox, QLineEdit, QAbstractItemView, QTableWidgetItem

from constants import constants
from constants.enums import ParameterType
from models.parameter import Parameter
from ui.gui_helper import GuiHelper
from ui.main_window import MainWindow
from ui.settings_window import SettingsWindow
from ui.upload_tone_window import UploadToneWindow
from ui.rename_tone_window import RenameToneWindow
from ui.delete_tone_window import DeleteToneWindow
from ui.request_parameter_window import RequestParameterWindow
from ui.user_tone_manager_window import UserToneManagerWindow
from ui.drag_and_drop_table import DragAndDropTable


class AccessibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.patches = [patch("core.MidiService"), patch("core.TyrantMidiService"),
                       patch("ui.gui_helper.GuiHelper.is_expert_mode_enabled", return_value=False),
                       patch("core.Core.synchronize_tone_with_synth", new=synchronize_tone_with_synth)]
        for item in cls.patches:
            item.start()
        cls.window = MainWindow()
        cls.window.show()
        cls.app.processEvents()

    @classmethod
    def tearDownClass(cls):
        cls.window.close()
        for item in reversed(cls.patches):
            item.stop()

    def test_all_parameter_variants_expose_names_descriptions_and_bounds(self):
        params = list(self.window.core.tone.main_parameter_list)
        params += self.window.core.tone.advanced_parameter_list
        for module in constants.ALL_DSP_MODULES:
            params += module.dsp_parameter_list + [module.bypass]
        self.assertGreater(len(params), 100)
        for parameter in params:
            with self.subTest(parameter=parameter.name):
                if parameter.type == ParameterType.COMBO:
                    control = GuiHelper.create_combo_input(parameter, Mock())
                    self.assertEqual(control.count(), len(parameter.choices))
                    self.assertEqual(control.accessibleName(), tr(parameter.name))
                    control.deleteLater()
                else:
                    layout = GuiHelper.create_knob_input(parameter, Mock())
                    spin, dial = layout.itemAt(0).widget(), layout.itemAt(1).widget()
                    self.assertEqual(spin.accessibleName(), tr(parameter.name))
                    self.assertTrue(spin.accessibleDescription())
                    self.assertEqual((spin.minimum(), spin.maximum()), tuple(parameter.choices))
                    self.assertEqual(dial.focusPolicy(), Qt.NoFocus)
                    spin.deleteLater()
                    dial.deleteLater()

    def test_typed_number_commits_once_on_enter(self):
        parameter = Parameter(1, "Test volume", "Volume", ParameterType.KNOB, [0, 127])
        callback = Mock()
        host = QWidget()
        layout = GuiHelper.create_knob_input(parameter, callback)
        host.setLayout(layout)
        host.show()
        spin = layout.itemAt(0).widget()
        spin.setFocus()
        spin.selectAll()
        QTest.keyClicks(spin, "42")
        callback.assert_not_called()
        QTest.keyClick(spin, Qt.Key_Return)
        callback.assert_called_once_with(parameter)
        self.assertEqual(parameter.value, 42)
        self.assertEqual(layout.itemAt(1).widget().value(), 42)
        host.close()

    def test_dial_and_spin_updates_send_one_change_each(self):
        parameter = Parameter(1, "Test", "", ParameterType.KNOB, [0, 127])
        callback = Mock()
        layout = GuiHelper.create_knob_input(parameter, callback)
        spin, dial = layout.itemAt(0).widget(), layout.itemAt(1).widget()
        spin.setValue(30)
        self.assertEqual(callback.call_count, 1)
        dial.setValue(40)
        self.assertEqual(callback.call_count, 2)
        self.assertEqual(spin.value(), 40)

    def test_duplicate_combo_choices_preserve_selected_index(self):
        parameter = Parameter(1, "Choice", "", ParameterType.COMBO, ["Same", "Same"])
        callback = Mock()
        combo = GuiHelper.create_combo_input(parameter, callback)
        combo.setCurrentIndex(1)
        self.assertEqual(parameter.value, 1)
        callback.assert_called_once()

    def test_single_choice_combo_can_be_created(self):
        parameter = Parameter(1, "Choice", "", ParameterType.COMBO, ["Only"])
        self.assertEqual(GuiHelper.create_combo_input(parameter, Mock()).count(), 1)

    def test_all_dialog_inputs_have_explicit_names(self):
        windows = []
        with patch("ui.settings_window.rtmidi2.MidiIn") as midi_in, \
             patch("ui.settings_window.rtmidi2.MidiOut") as midi_out:
            midi_in.return_value.ports = []
            midi_out.return_value.ports = []
            for constructor in (SettingsWindow, UploadToneWindow, RenameToneWindow,
                                DeleteToneWindow, RequestParameterWindow):
                dialog = constructor(self.window)
                windows.append(dialog)
                for control in dialog.findChildren(QWidget):
                    if isinstance(control, (QLineEdit, QComboBox)):
                        self.assertTrue(control.accessibleName(), constructor.__name__)
                self.assertIn("Esc", [action.shortcut().toString() for action in dialog.actions()])
        for dialog in windows:
            dialog.close()

    def test_parameter_request_rejects_out_of_range_before_midi(self):
        dialog = RequestParameterWindow(self.window)
        dialog.number_input.setText("256")
        with patch.object(dialog.core, "request_custom_parameter") as request, \
             patch("ui.request_parameter_window.QMessageBox.warning") as warning:
            dialog.on_submit()
            request.assert_not_called()
            warning.assert_called_once()
        dialog.close()

    def test_sysex_two_byte_values_stay_within_seven_bits(self):
        from utils.utils import int_to_lsb_msb
        self.assertEqual(int_to_lsb_msb(0), "00 00")
        self.assertEqual(int_to_lsb_msb(16383), "7F 7F")
        for invalid in (-1, 16384, 32267):
            with self.assertRaises(ValueError):
                int_to_lsb_msb(invalid)

    def test_mixer_layer_handlers_use_their_own_choices(self):
        mixer = self.window.top_widget
        for combo, handler, layer in [(mixer.tone_combo_lower1, mixer.on_lower1_selected, 2),
                                      (mixer.tone_combo_lower2, mixer.on_lower2_selected, 3)]:
            combo.setItemData(0, 123 + layer, Qt.UserRole)
            with patch.object(mixer.core, "send_instrument_change_sysex") as send:
                handler(0)
                send.assert_called_once_with(layer, 123 + layer)

    def test_received_mixer_values_do_not_echo_midi(self):
        mixer = self.window.top_widget
        with patch.object(mixer.core, "send_performance_param_change_sysex") as send:
            mixer.redraw_volume_knob(0, 76)
            mixer.redraw_pan_knob(0, -20)
            send.assert_not_called()
        for layout, value in [(mixer.volume_knob_layout_upper1, 76), (mixer.pan_knob_layout_upper1, -20)]:
            self.assertEqual(layout.itemAt(0).widget().value(), value)
            self.assertEqual(layout.itemAt(1).widget().value(), value)

    def test_received_tone_selection_and_refresh_do_not_echo_midi(self):
        mixer = self.window.top_widget
        with patch.object(mixer.core, "send_instrument_change_sysex") as send:
            mixer.select_item_by_id(2, mixer.tone_combo_lower1.itemData(1))
            mixer.populate_all_tone_combos()
            send.assert_not_called()

    def test_status_survives_timeout_and_focus_returns(self):
        window = self.window
        window.activateWindow()
        window.top_widget.tone_name_input.setFocus()
        self.app.processEvents()
        window.status_bar.showMessage("Test complete")
        window.status_bar.clearMessage()
        self.assertEqual(window.status_history.text(), "Test complete")
        window._focus_status()
        self.assertTrue(window.status_history.hasFocus())
        window._leave_status()
        self.assertTrue(window.top_widget.tone_name_input.hasFocus())

    def test_status_and_errors_preserve_theme_and_remain_readable(self):
        window = self.window
        window.core.show_status_msg("Ready", 0)
        self.assertEqual(window.status_bar.styleSheet(), "")
        self.assertEqual(window.status_history.text(), tr("Ready"))
        window.core.show_error_msg("Example error")
        self.assertEqual(window.status_bar.styleSheet(), "")
        self.assertEqual(window.status_history.text(), "Error: Example error")
        window.status_bar.clearMessage()

    def test_action_menu_survives_settings_reload(self):
        self.window.reload_menu_bar()
        menus = [action.menu() for action in self.window.menu_bar.actions()]
        menu = next(menu for menu in menus if menu and menu.title() == tr("&Actions"))
        self.assertEqual([action.text() for action in menu.actions()], [tr(x) for x in ["Refresh", "Generate Tone", "Random Name"]])

    def test_settings_has_accessible_language_choices(self):
        dialog = SettingsWindow(self.window)
        combo = dialog.language_combo
        self.assertEqual(combo.accessibleName(), tr("Language"))
        self.assertEqual([combo.itemData(i) for i in range(combo.count())], ["en", "es", "fa"])
        self.assertNotIn(tr("&Language"), [action.text() for action in self.window.menu_bar.actions()])
        dialog.close()

    def test_settings_action_is_in_file_menu_and_opens_dialog(self):
        file_menu = next(action.menu() for action in self.window.menu_bar.actions()
                         if action.text() == tr("&File"))
        action = next(action for action in file_menu.actions() if action.text() == tr("&Settings"))
        self.assertNotIn(tr("&Settings"), [item.text() for item in self.window.menu_bar.actions()])
        self.assertEqual(action.shortcut().toString(), "Ctrl+,")
        action.trigger()
        self.assertTrue(self.window.settings_window.isVisible())
        self.window.settings_window.close()

    def test_settings_toolbar_button_precedes_refresh_and_opens_dialog(self):
        from PySide6.QtWidgets import QToolBar
        toolbar = self.window.findChild(QToolBar, "toolbar")
        actions = toolbar.actions()
        self.assertEqual([action.text() for action in actions[:2]], [tr("Settings"), tr("Refresh")])
        button = toolbar.widgetForAction(actions[0])
        self.assertTrue(button.isEnabled())
        for action in (actions[0], actions[1], next(action for action in actions if action.text() == tr("Generate Tone"))):
            control = toolbar.widgetForAction(action)
            self.assertEqual(control.text(), "\u2002" + action.text())
            self.assertEqual(control.accessibleName(), action.text())
        button.click()
        self.assertTrue(self.window.settings_window.isVisible())
        self.window.settings_window.close()

    def test_random_controls_explain_their_behavior(self):
        button = self.window.top_widget.random_name_button
        action = button.defaultAction()
        self.assertIs(button.parentWidget(), self.window.top_widget.frame_layout_upper1.parentWidget())
        self.assertIn(action, self.window.actions_menu.actions())
        self.assertIn("does not change", action.toolTip())
        self.assertEqual(button.accessibleDescription(), action.toolTip())
        from PySide6.QtWidgets import QToolBar
        toolbar = self.window.findChild(QToolBar, "toolbar")
        self.assertNotIn(action, toolbar.actions())
        button.click()
        from core import RANDOM_TONE_NAMES
        name = self.window.top_widget.tone_name_input.text()
        self.assertIn(name[:-2], RANDOM_TONE_NAMES)
        self.assertTrue(name[-2:].isdigit())
        self.assertTrue(all(item.isascii() and item.isalpha() and len(item) <= 6
                            for item in RANDOM_TONE_NAMES))
        self.assertEqual(len(set(RANDOM_TONE_NAMES)), len(RANDOM_TONE_NAMES))
        self.assertTrue(name.isascii() and name.isalnum())
        self.assertLessEqual(len(name), 8)
        self.assertEqual(button.toolButtonStyle(), Qt.ToolButtonIconOnly)
        self.assertEqual(button.accessibleName(), tr("Random Name"))
        checkbox = self.window.change_parent_tone_checkbox
        self.assertIn("Generate Tone", checkbox.toolTip())
        self.assertIn("alone does not change", checkbox.toolTip())
        self.assertEqual(checkbox.accessibleDescription(), checkbox.toolTip())

    def test_mixer_fields_align_and_random_button_is_adjacent_in_both_directions(self):
        window = self.window
        mixer = window.top_widget
        window.resize(1280, 800)
        for direction in (Qt.LeftToRight, Qt.RightToLeft):
            window.setLayoutDirection(direction)
            self.app.processEvents()
            fields = (
                (mixer.tone_name_input, mixer.volume_knob_layout_upper1, mixer.pan_knob_layout_upper1),
                (mixer.tone_combo_upper2, mixer.volume_knob_layout_upper2, mixer.pan_knob_layout_upper2),
                (mixer.tone_combo_lower1, mixer.volume_knob_layout_lower1, mixer.pan_knob_layout_lower1),
                (mixer.tone_combo_lower2, mixer.volume_knob_layout_lower2, mixer.pan_knob_layout_lower2),
            )
            for tone, volume_layout, pan_layout in fields:
                volume, pan = volume_layout.itemAt(0).widget(), pan_layout.itemAt(0).widget()
                self.assertEqual(volume.width(), pan.width())
                self.assertEqual(volume.mapToGlobal(volume.rect().topLeft()).x(),
                                 pan.mapToGlobal(pan.rect().topLeft()).x())
                tone_left = tone.mapToGlobal(tone.rect().topLeft()).x()
                volume_left = volume.mapToGlobal(volume.rect().topLeft()).x()
                if tone is mixer.tone_name_input:
                    self.assertEqual(tone.width(), volume.width())
                    self.assertEqual(tone_left, volume_left)
                else:
                    knob = volume_layout.itemAt(1).widget()
                    knob_left = knob.mapToGlobal(knob.rect().topLeft()).x()
                    self.assertEqual(tone_left, min(volume_left, knob_left))
                    self.assertEqual(tone_left + tone.width(),
                                     max(volume_left + volume.width(), knob_left + knob.width()))
                    from PySide6.QtWidgets import QStyle, QStyleOptionComboBox
                    option = QStyleOptionComboBox()
                    tone.initStyleOption(option)
                    editable = tone.style().subControlRect(QStyle.CC_ComboBox, option,
                                                          QStyle.SC_ComboBoxEditField, tone)
                    self.assertGreaterEqual(editable.width(), tone.fontMetrics().horizontalAdvance("002 - GrandPno"))
            name = mixer.tone_name_input.geometry()
            button = mixer.random_name_button.geometry()
            gap = button.left() - name.right() - 1 if direction == Qt.LeftToRight else name.left() - button.right() - 1
            self.assertGreaterEqual(gap, 0)
            self.assertLessEqual(gap, 6)
        window.setLayoutDirection(Qt.LeftToRight)

    def test_settings_persists_language_and_expert_mode_for_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "config.cfg")
            with patch.object(constants, "CONFIG_FILENAME", path):
                dialog = SettingsWindow(self.window)
                dialog.language_combo.setCurrentIndex(dialog.language_combo.findData("es"))
                dialog.expert_mode_combo.setCurrentIndex(dialog.expert_mode_combo.findData("ON"))
                with patch.object(dialog, "_show_restart_required_message") as restart:
                    dialog._apply_settings()
                    restart.assert_called_once()
                config = configparser.ConfigParser()
                config.read(path, encoding="utf-8")
                self.assertEqual(config.get("Interface", "Language"), "es")
                self.assertTrue(config.getboolean("Expert", "is_expert_mode_enabled"))
                self.assertEqual(self.window.central_widget.tab_widget.indexOf(
                    self.window.central_widget.experimental_page), -1)
                with patch("ui.gui_helper.GuiHelper.is_expert_mode_enabled",
                           side_effect=self.patches[2].temp_original):
                    restarted = MainWindow()
                self.assertGreaterEqual(restarted.central_widget.tab_widget.indexOf(
                    restarted.central_widget.experimental_page), 0)
                self.assertIn("&Experimental", [action.text() for action in restarted.menu_bar.actions()])
                self.assertIn("JSON", [restarted.central_widget.tab_widget.tabText(i)
                                       for i in range(restarted.central_widget.tab_widget.count())])
                restarted.close()
                config.set("Expert", "is_expert_mode_enabled", "false")
                with open(path, "w", encoding="utf-8") as output:
                    config.write(output)
                with patch("ui.gui_helper.GuiHelper.is_expert_mode_enabled",
                           side_effect=self.patches[2].temp_original):
                    restarted = MainWindow()
                self.assertEqual(restarted.central_widget.tab_widget.indexOf(
                    restarted.central_widget.experimental_page), -1)
                self.assertNotIn("&Experimental", [action.text() for action in restarted.menu_bar.actions()])
                self.assertNotIn("JSON", [restarted.central_widget.tab_widget.tabText(i)
                                          for i in range(restarted.central_widget.tab_widget.count())])
                restarted.close()

    def test_knob_numeric_field_has_room_for_largest_value(self):
        from PySide6.QtWidgets import QStyle, QStyleOptionSpinBox
        parameter = Parameter(1, "Test", "", ParameterType.KNOB, [0, 9999])
        layout = GuiHelper.create_knob_input(parameter, lambda _: None)
        spin = layout.itemAt(0).widget()
        spin.resize(spin.minimumWidth(), spin.sizeHint().height())
        option = QStyleOptionSpinBox()
        spin.initStyleOption(option)
        editor = spin.style().subControlRect(QStyle.CC_SpinBox, option, QStyle.SC_SpinBoxEditField, spin)
        self.assertGreaterEqual(editor.width(), spin.fontMetrics().horizontalAdvance("9999"))

    def test_experimental_tab_is_hidden_without_expert_mode(self):
        with patch("ui.gui_helper.GuiHelper.is_expert_mode_enabled", return_value=False):
            window = MainWindow()
        window.resize(1280, 800)
        window.show()
        self.app.processEvents()
        self.assertEqual(window.central_widget.tab_widget.indexOf(window.central_widget.experimental_page), -1)
        self.assertFalse(window.central_widget.experimental_page.isVisible())
        self.assertNotIn("&Experimental", [action.text() for action in window.menu_bar.actions()])
        self.assertNotIn("JSON", [window.central_widget.tab_widget.tabText(i)
                                  for i in range(window.central_widget.tab_widget.count())])
        file_menu = next(action.menu() for action in window.menu_bar.actions()
                         if action.text() == tr("&File"))
        self.assertIn(tr("Open Tone (JSON)"), [action.text() for action in file_menu.actions()])
        self.assertIn(tr("Save Tone (JSON)"), [action.text() for action in file_menu.actions()])
        tabs = window.central_widget.tab_widget
        tab_bar = tabs.tabBar()
        point = tab_bar.tabRect(1).center()
        self.assertIs(self.app.widgetAt(tab_bar.mapToGlobal(point)), tab_bar)
        QTest.mouseClick(tab_bar, Qt.LeftButton, pos=point)
        self.assertEqual(tabs.currentIndex(), 1)
        window.close()

    def test_ctx800_disables_user_memory_and_uses_its_tone_list(self):
        from utils.utils import get_all_instruments
        cfg = configparser.ConfigParser()
        cfg.read_dict({"Synthesizer": {"Model": constants.CTX_700_800}})
        try:
            with patch("configparser.ConfigParser", return_value=cfg):
                self.window.reload_menu_bar()
                self.assertFalse(GuiHelper.has_user_memory())
                self.assertIs(get_all_instruments(), constants.ALL_INSTRUMENTS_700_800)
                tools = next(action.menu() for action in self.window.menu_bar.actions()
                             if action.text() == tr("&Synthesizer Tools"))
                memory_actions = [action for action in tools.actions() if action.text() in tuple(tr(x) for x in (
                    "User Tone Manager", "Save Tone to Synthesizer's Memory", "Rename Tone", "Delete Tone"))]
                self.assertEqual(len(memory_actions), 4)
                self.assertTrue(all(not action.isEnabled() for action in memory_actions))
        finally:
            self.window.reload_menu_bar()

    def test_f6_shortcuts_move_between_regions(self):
        window = self.window
        window.activateWindow()
        window.top_widget.tone_name_input.setFocus()
        self.app.processEvents()
        QTest.keyClick(window.top_widget.tone_name_input, Qt.Key_F6)
        self.assertTrue(window.central_widget.tab_widget.tabBar().hasFocus())
        QTest.keyClick(window.central_widget.tab_widget.tabBar(), Qt.Key_F6)
        self.assertTrue(window.right_tab_widget.tabBar().hasFocus())
        QTest.keyClick(window.right_tab_widget.tabBar(), Qt.Key_F6, Qt.ShiftModifier)
        self.assertTrue(window.central_widget.tab_widget.tabBar().hasFocus())

    def test_parameter_focus_survives_panel_redraw(self):
        panel = self.window.central_widget
        panel.tab_widget.setCurrentIndex(0)
        self.window.activateWindow()
        original = next(widget for widget in GuiHelper.layout_widgets(panel.qgrid_layout)
                        if isinstance(widget, QSpinBox) and widget.accessibleName() == tr("Volume"))
        original.setFocus()
        self.app.processEvents()
        panel.redraw_main_params_panel()
        self.app.processEvents()
        focused = self.app.focusWidget()
        self.assertIsInstance(focused, QSpinBox)
        self.assertEqual(focused.accessibleName(), tr("Volume"))
        self.assertIsNot(focused, original)

    def test_dsp_state_has_text_accessible_to_screen_readers(self):
        module = constants.ALL_DSP_MODULES[0]
        self.window.core.update_tone_dsp_module_and_refresh_gui(0, module.id)
        name = self.window.central_widget.tab_widget.tabBar().accessibleTabName(1)
        self.assertIn(tr(module.name), name)

    def test_table_enter_opens_native_name_editor(self):
        table = DragAndDropTable()
        table.addItem("Tone")
        table.setCurrentCell(0, 0)
        table.show()
        QTest.keyClick(table, Qt.Key_Return)
        self.assertEqual(table.state(), QAbstractItemView.EditingState)
        table.close()

    def test_upload_allows_keyboard_destination_and_cancel(self):
        manager = UserToneManagerWindow(self.window)
        manager.file_table_widget.setRowCount(1)
        manager.file_table_widget.setItem(0, 0, QTableWidgetItem("test.ton"))
        manager.file_table_widget.setCurrentCell(0, 0)
        with patch("ui.user_tone_manager_window.QInputDialog.getInt", return_value=(805, True)), \
             patch.object(manager, "on_load_tone_file") as upload:
            manager.on_move_from_pc()
            upload.assert_called_once_with("test.ton", 4)
        with patch("ui.user_tone_manager_window.QInputDialog.getInt", return_value=(805, False)), \
             patch.object(manager, "on_load_tone_file") as upload:
            manager.on_move_from_pc()
            upload.assert_not_called()
        manager.close()


if __name__ == "__main__":
    unittest.main()
