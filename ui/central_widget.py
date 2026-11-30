from ui.i18n import tr, parameter_help, module_help
import json
import random

from PySide6.QtCore import Qt, Slot, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QWidget, QGridLayout, QTabWidget, QHBoxLayout, QTextBrowser, QPushButton, QListWidgetItem

from constants import constants
from constants.enums import TabName, ParameterType
from ui.dsp_page import DspPage
from ui.gui_helper import GuiHelper
from ui.experimental_page import ExperimentalPage, DOCUMENTED_ADVANCED
from ui.instrument_list_widget import InstrumentListWidget
from utils.object_encoder import ObjectEncoder
from utils.syntax_highlighters.json_highlighter import JsonHighlighter
from utils.utils import resource_path, get_all_instruments


class CentralWidget(QWidget):
    update_help_text_panel_signal = Signal()
    redraw_main_params_panel_signal = Signal()
    redraw_advanced_params_panel_signal = Signal()

    def __init__(self, parent, *args, **kwargs):
        super().__init__(parent, *args, **kwargs)
        self.core = parent.core

        self.dsp_page_1 = DspPage(self, 0)
        self.dsp_page_2 = DspPage(self, 1)
        self.dsp_page_3 = DspPage(self, 2)
        self.dsp_page_4 = DspPage(self, 3)
        self.current_dsp_page: DspPage = None

        main_layout = QGridLayout(self)
        self.setLayout(main_layout)

        self.instrument_list = InstrumentListWidget(self)
        self.instrument_list.setAccessibleName(tr("Parent tone"))

        self.qgrid_layout = QGridLayout()
        self.advanced_qgrid_layout = QGridLayout()
        self.tab_widget = QTabWidget(self)
        self.tab_widget.setMinimumHeight(500)
        self.tab_widget.addTab(self.create_main_params_page(), tr(TabName.MAIN_PARAMETERS.value))
        self.tab_widget.addTab(self.dsp_page_1, GuiHelper.get_white_icon(), tr(TabName.DSP_1.value))
        self.tab_widget.addTab(self.dsp_page_2, GuiHelper.get_white_icon(), tr(TabName.DSP_2.value))
        self.tab_widget.addTab(self.dsp_page_3, GuiHelper.get_white_icon(), tr(TabName.DSP_3.value))
        self.tab_widget.addTab(self.dsp_page_4, GuiHelper.get_white_icon(), tr(TabName.DSP_4.value))
        self.tab_widget.addTab(self.create_advanced_params_page(), tr(TabName.ADVANCED_PARAMETERS.value))
        if parent.expert_mode_enabled:
            self.tab_widget.addTab(self.create_json_view_page(), tr(TabName.JSON.value))
        self.experimental_page = ExperimentalPage(self)
        if parent.expert_mode_enabled:
            self.tab_widget.addTab(self.experimental_page, tr("Experimental"))
        else:
            # A child omitted from a layout would otherwise appear over the tab bar.
            self.experimental_page.hide()
        tab_names = [TabName.MAIN_PARAMETERS, TabName.DSP_1, TabName.DSP_2, TabName.DSP_3,
                     TabName.DSP_4, TabName.ADVANCED_PARAMETERS, TabName.JSON, TabName.EXPERIMENTAL]
        for index, name in enumerate(tab_names[:self.tab_widget.count()]):
            self.tab_widget.tabBar().setTabData(index, name.value)
        self.tab_widget.currentChanged.connect(self.on_tab_changed)

        main_layout.addWidget(self.tab_widget, 0, 0, 2, 1)

        self.update_help_text_panel_signal.connect(self.update_help_text_panel)
        self.redraw_main_params_panel_signal.connect(self.redraw_main_params_panel)
        self.redraw_advanced_params_panel_signal.connect(self.redraw_advanced_params_panel)

    def create_main_params_page(self) -> QWidget:
        self.qgrid_layout.setColumnStretch(0, 1)
        self.qgrid_layout.setColumnStretch(1, 2)
        self.qgrid_layout.setColumnStretch(2, 1)
        self.qgrid_layout.setColumnStretch(3, 2)
        main_params_page = QWidget(self)
        hbox_layout = QHBoxLayout()
        main_params_page.setLayout(hbox_layout)

        self.instrument_list.setFixedWidth(180)
        self.populate_instrument_list()
        self.instrument_list.connect_signal(self.instrument_list.itemSelectionChanged,
                                            lambda: self.on_instrument_list_changed())
        hbox_layout.addWidget(self.instrument_list)  # left side

        GuiHelper.fill_qgrid_with_params(self.qgrid_layout,
                                         self.core.tone.main_parameter_list,
                                         constants.RIGHT_SIDE_MAIN_PARAMS,
                                         self.set_synth_parameter)

        hbox_layout.addLayout(self.qgrid_layout)  # right side
        return main_params_page

    def populate_instrument_list(self):
        self.instrument_list.clear()

        for idx, instrument in enumerate(get_all_instruments()):
            item = QListWidgetItem()
            item.setText(tr("{:03}".format(instrument.id) + "  -  " + instrument.name))
            item.setData(Qt.UserRole, instrument.id)
            self.instrument_list.insertItem(idx, item)

    def create_advanced_params_page(self) -> QWidget:
        self.advanced_qgrid_layout.setColumnStretch(0, 4)
        self.advanced_qgrid_layout.setColumnStretch(1, 1)
        self.advanced_qgrid_layout.setColumnStretch(2, 2)
        self.advanced_qgrid_layout.setColumnStretch(3, 1)
        self.advanced_qgrid_layout.setColumnStretch(4, 2)
        advanced_params_page = QWidget(self)
        hbox_layout = QHBoxLayout()
        advanced_params_page.setLayout(hbox_layout)

        GuiHelper.fill_qgrid_with_params(self.advanced_qgrid_layout,
                                         [p for p in self.core.tone.advanced_parameter_list if p.param_number in DOCUMENTED_ADVANCED],
                                         constants.RIGHT_SIDE_ADVANCED_PARAMS,
                                         self.set_synth_parameter)

        hbox_layout.addLayout(self.advanced_qgrid_layout)  # right side
        return advanced_params_page

    @Slot()
    def redraw_main_params_panel(self):
        GuiHelper.clear_layout(self.qgrid_layout)
        right_side_items_count = GuiHelper.fill_qgrid_with_params(self.qgrid_layout,
                                                                  self.core.tone.main_parameter_list,
                                                                  constants.RIGHT_SIDE_MAIN_PARAMS,
                                                                  self.set_synth_parameter)

        largest_items_count = max(right_side_items_count,
                                  len(self.core.tone.main_parameter_list) - right_side_items_count)

        random_button = QPushButton(tr(" Randomize Parameters"), self)
        random_button.setIcon(QIcon(resource_path("resources/random_star.png")))
        random_button.setObjectName("random-button")
        random_button.clicked.connect(self.on_random_button_pressed)
        button_row = largest_items_count + 1
        self.qgrid_layout.addWidget(random_button, button_row, 0, 1, 4)

    @Slot()
    def redraw_advanced_params_panel(self):
        GuiHelper.clear_layout(self.advanced_qgrid_layout)
        GuiHelper.fill_qgrid_with_params(self.advanced_qgrid_layout,
                                         [p for p in self.core.tone.advanced_parameter_list if p.param_number in DOCUMENTED_ADVANCED],
                                         constants.RIGHT_SIDE_ADVANCED_PARAMS,
                                         self.set_synth_parameter)

        self.experimental_page.refresh_editors()

    def on_random_button_pressed(self):
        for main_param in self.core.tone.main_parameter_list:
            if main_param.name != "Volume":  # skip volume
                if main_param.type == ParameterType.COMBO:
                    main_param.value = random.randint(0, len(main_param.choices) - 1)
                if main_param.type in [ParameterType.KNOB, ParameterType.KNOB_X2, ParameterType.SPECIAL_ATK_REL_KNOB]:
                    if main_param.name == "Release Time":
                        main_param.value = random.randint(0, 123)  # not maximum (infinite)
                    else:
                        main_param.value = random.randint(main_param.choices[0], main_param.choices[1])
                self.core.send_parameter_change_sysex(main_param)
        self.redraw_main_params_panel()
        msg = "It may be necessary to adjust the volume level and octave shift after setting random values."
        self.core.show_status_msg(msg, 3000)
        self.core.log("[INFO] " + msg)

    def get_current_tab_name(self):
        return TabName(self.tab_widget.tabBar().tabData(self.tab_widget.currentIndex()))

    def on_tab_changed(self, _):
        self.current_dsp_page = None
        current_tab_name = self.get_current_tab_name()

        if current_tab_name == TabName.MAIN_PARAMETERS:
            self.core.show_status_msg("Ready", 3000)
        elif current_tab_name in [TabName.DSP_1, TabName.DSP_2, TabName.DSP_3, TabName.DSP_4]:
            self.core.show_status_msg("Parameters for " + current_tab_name.value + " module", 3000)
            if current_tab_name == TabName.DSP_1:
                self.current_dsp_page = self.dsp_page_1
            elif current_tab_name == TabName.DSP_2:
                self.current_dsp_page = self.dsp_page_2
            elif current_tab_name == TabName.DSP_3:
                self.current_dsp_page = self.dsp_page_3
            elif current_tab_name == TabName.DSP_4:
                self.current_dsp_page = self.dsp_page_4
            self.current_dsp_page.redraw_dsp_params_panel_signal.emit()
        elif current_tab_name == TabName.ADVANCED_PARAMETERS:
            self.core.show_status_msg("Advanced parameters for editing tone", 3000)
        elif current_tab_name == TabName.JSON:
            self.core.show_status_msg("Tone information in JSON-format", 3000)
            self.json_view_tab_textbox.setPlainText(self.get_json())
        elif current_tab_name == TabName.EXPERIMENTAL:
            self.core.show_status_msg(tr('Experimental research: read values, save snapshots and review open questions.'), 6000)

        self.update_help_text_panel()

    def get_json(self):
        return json.dumps(self.core.tone, cls=ObjectEncoder, indent=4)

    def on_instrument_list_changed(self):
        if self.instrument_list.currentItem() is None:
            return
        instrument_id: int = self.instrument_list.currentItem().data(Qt.UserRole)
        self.core.change_instrument_by_id_from_list(instrument_id)

    def create_json_view_page(self) -> QWidget:
        self.json_view_tab_textbox = QTextBrowser()
        self.json_view_tab_textbox.setAccessibleName(tr("Tone JSON"))
        JsonHighlighter(self.json_view_tab_textbox.document())
        json_view_page = QWidget(self)
        hbox_layout = QHBoxLayout()
        hbox_layout.addWidget(self.json_view_tab_textbox)
        json_view_page.setLayout(hbox_layout)
        return json_view_page

    @Slot()
    def update_help_text_panel(self):
        name = self.get_current_tab_name()
        parameters = []
        if name == TabName.MAIN_PARAMETERS:
            text = tr('<h2>Main parameters</h2><p>Settings for the current tone. Use Tab to navigate the controls.</p>')
            parameters = self.core.tone.main_parameter_list
        elif name == TabName.ADVANCED_PARAMETERS:
            text = tr('<h2>Advanced parameters</h2><p>The output route sends the signal directly or through the DSP effect. Controls awaiting verification are under Experimental.</p>')
            parameters = [p for p in self.core.tone.advanced_parameter_list if p.param_number in DOCUMENTED_ADVANCED]
        elif name == TabName.JSON:
            text = tr('<h2>Tone in JSON format</h2><p>Read-only tone data. Internal identifiers are retained for compatibility with existing files.</p>')
        elif name == TabName.EXPERIMENTAL:
            text = tr('<h2>Experimental research</h2><p>Open Readings and snapshots, Controls under investigation, or Open questions. Press F8 to read the latest result.</p>')
        elif self.current_dsp_page is not None and self.current_dsp_page.dsp_module is not None:
            module = self.current_dsp_page.dsp_module
            text = "<h2>" + tr(module.name) + "</h2><p>" + module_help(module) + "</p>"
            parameters = module.dsp_parameter_list
        else:
            text = tr('<p>No DSP effect is selected.</p>')
        from html import escape
        for parameter in parameters:
            text += "<p><b>" + escape(tr(parameter.name)) + "</b><br/>" + escape(parameter_help(parameter)) + "</p>"
        self.core.main_window.show_help_text(text)

    # Send message to update synth's main parameter
    def set_synth_parameter(self, parameter):
        self.core.send_parameter_change_sysex(parameter)
