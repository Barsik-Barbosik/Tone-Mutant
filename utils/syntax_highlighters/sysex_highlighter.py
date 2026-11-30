from PySide6.QtCore import Qt, QRegularExpression
from PySide6.QtGui import QColor, QPalette, QTextCharFormat, QSyntaxHighlighter
from PySide6.QtWidgets import QApplication


class SysexHighlighter(QSyntaxHighlighter):
    HEX_COLORS = {
        # sysex first byte F0 is red
        1: {'foreground': Qt.gray, 'background': Qt.white},  # casio & model
        2: {'foreground': Qt.gray, 'background': Qt.white},  # casio & model
        3: {'foreground': Qt.gray, 'background': Qt.white},  # casio & model
        4: {'foreground': Qt.gray, 'background': Qt.white},  # casio & model
        5: {'foreground': Qt.red, 'background': Qt.white},  # action
        6: {'foreground': Qt.darkGreen, 'background': Qt.white},  # category
        7: {'foreground': Qt.magenta, 'background': Qt.white},  # memory area id
        8: {'foreground': Qt.darkGreen, 'background': Qt.white},  # parameter set
        9: {'foreground': Qt.darkGreen, 'background': Qt.white},  # parameter set
        10: {'foreground': Qt.gray, 'background': Qt.white},  # block 3
        11: {'foreground': Qt.gray, 'background': Qt.white},  # block 3
        12: {'foreground': Qt.gray, 'background': Qt.white},  # block 2
        13: {'foreground': Qt.gray, 'background': Qt.white},  # block 2
        14: {'foreground': Qt.gray, 'background': Qt.white},  # block 1
        15: {'foreground': Qt.gray, 'background': Qt.white},  # block 1
        16: {'foreground': Qt.magenta, 'background': Qt.white},  # block 0
        17: {'foreground': Qt.magenta, 'background': Qt.white},  # block 0
        18: {'foreground': Qt.blue, 'background': Qt.white},  # param number
        19: {'foreground': Qt.blue, 'background': Qt.white},  # param number
        20: {'foreground': Qt.gray, 'background': Qt.white},  # data index number
        21: {'foreground': Qt.gray, 'background': Qt.white},  # data index number
        22: {'foreground': Qt.blue, 'background': Qt.white},  # size
        23: {'foreground': Qt.blue, 'background': Qt.white}  # size
        # request/response data symbols are black
        # sysex last byte F7 is red
    }

    def __init__(self, parent=None):
        super().__init__(parent)

    def _create_word_formats(self):
        """Create and return a list of word index and QTextCharFormat pairs."""
        return [
            (word_index, self._create_text_format(styles))
            for word_index, styles in self.HEX_COLORS.items()
        ]

    @staticmethod
    def _create_text_format(styles):
        """Create a QTextCharFormat object with given styles."""
        text_format = QTextCharFormat()
        dark = QApplication.palette().color(QPalette.Base).lightness() < 128
        colors = {
            Qt.gray: ("#555555", "#c5c5c5"),
            Qt.red: ("#a00000", "#ffb4b4"),
            Qt.darkGreen: ("#006020", "#9bddaa"),
            Qt.magenta: ("#820082", "#f0b0f0"),
            Qt.blue: ("#003f9e", "#b2ccff"),
        }
        text_format.setForeground(QColor(colors[styles['foreground']][dark]))
        return text_format

    def highlightBlock(self, text):
        """Apply syntax highlighting to a block of text."""
        if text.lstrip("\u2066").startswith("[ERROR]"):
            dark = QApplication.palette().color(QPalette.Base).lightness() < 128
            self._highlight_prefixed_line(text, QColor("#ffb4b4" if dark else "#a00000"))
        elif QRegularExpression(r"^F0(?:\s+[0-9A-Fa-f]{2})*\s*$").match(text).hasMatch():
            self._highlight_word_styles(text)
            dark = QApplication.palette().color(QPalette.Base).lightness() < 128
            self._highlight_keywords(text, r'F0|F7', QColor("#ffb4b4" if dark else "#a00000"))

    def _highlight_word_styles(self, text):
        """Highlight words based on predefined styles."""
        space_positions = self._find_space_positions(text)
        for word_index, word_format in self._create_word_formats():
            if word_index < len(space_positions):
                start_pos = space_positions[word_index] + 1 if space_positions[word_index] > 0 else 0
                char_count = (
                    space_positions[word_index + 1] - start_pos
                    if word_index + 1 < len(space_positions)
                    else len(text) - start_pos
                )
                self.setFormat(start_pos, char_count, word_format)

    def _highlight_keywords(self, text, pattern, color):
        """Highlight keywords matching the given pattern."""
        expression = QRegularExpression(pattern)
        keyword_format = QTextCharFormat()
        keyword_format.setForeground(color)

        matches = expression.globalMatch(text)
        while matches.hasNext():
            match = matches.next()
            self.setFormat(match.capturedStart(), match.capturedLength(), keyword_format)

    def _highlight_prefixed_line(self, text, color):
        """Highlight an error using a color suitable for the current palette."""
        line_format = QTextCharFormat()
        line_format.setForeground(color)
        self.setFormat(0, len(text), line_format)

    @staticmethod
    def _find_space_positions(text):
        """Find and return the positions of spaces in the text."""
        positions = [0]
        index = -1
        while True:
            try:
                index = text.index(" ", index + 1)
                if index > 0 and text[index - 1] == " ":
                    continue
                positions.append(index)
            except ValueError:
                break
        return positions
