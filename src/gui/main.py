# Working Memory Trainer
# Copyright (C) 2026 Aria Jafari
# SPDX-License-Identifier: GPL-3.0-only

import sys
import ctypes
from html import escape
from pathlib import Path

from PySide6.QtCore import QThread, Signal, QTimer, Qt
from PySide6.QtGui import (
    QValidator,
    QFont,
    QFontDatabase,
    QPalette,
    QColor,
    QIcon,
)
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QLabel,
    QWidget,
    QVBoxLayout,
    QSpinBox,
    QPushButton,
    QStackedWidget,
    QLineEdit,
    QMessageBox,
    QAbstractSpinBox,
    QTextBrowser,
    QFileDialog,
)

from src.core.audio_player import play_words
from src.core.question_generator import generate_question
from src.core.speech_recorder import start_recording, stop_recording
from src.core.speech_transcriber import transcribe_audio, get_model
from src.core.evaluator import evaluate_response
from src.core.report_generator import generate_session_pdf
from src.core.paths import FONT_FOLDER, IMAGE_FOLDER


MAX_RECORDING_DURATION = 20


def to_persian_digits(value):
    return str(value).translate(
        str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
    )


def to_english_digits(value):
    return str(value).translate(
        str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")
    )


class PersianSpinBox(QSpinBox):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setKeyboardTracking(False)
        self.setGroupSeparatorShown(False)
        self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.setButtonSymbols(
            QAbstractSpinBox.ButtonSymbols.UpDownArrows
        )
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.lineEdit().setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )
        self.lineEdit().setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

    def textFromValue(self, value):
        return to_persian_digits(value)

    def valueFromText(self, text):
        try:
            return int(to_english_digits(text.strip()))
        except ValueError:
            return self.minimum()

    def validate(self, text, position):
        english_text = to_english_digits(text.strip())

        if not english_text:
            return QValidator.State.Intermediate, text, position

        if not english_text.isdigit():
            return QValidator.State.Invalid, text, position

        value = int(english_text)

        if self.minimum() <= value <= self.maximum():
            return QValidator.State.Acceptable, text, position

        if len(english_text) <= len(str(self.maximum())):
            return QValidator.State.Intermediate, text, position

        return QValidator.State.Invalid, text, position

    def fixup(self, text):
        try:
            value = int(to_english_digits(text.strip()))
        except ValueError:
            value = self.minimum()

        value = max(self.minimum(), min(self.maximum(), value))
        return to_persian_digits(value)


class AudioWorker(QThread):

    finished_playing = Signal()
    error_occurred = Signal(str)

    def __init__(self, words):
        super().__init__()
        self.words = words

    def run(self):
        try:
            play_words(self.words)
            self.finished_playing.emit()
        except Exception as error:
            self.error_occurred.emit(str(error))


class RecordingWorker(QThread):

    recording_started = Signal()
    recording_stopped = Signal(str)
    error_occurred = Signal(str)

    def __init__(self, action):
        super().__init__()
        self.action = action

    def run(self):
        try:
            if self.action == "start":
                start_recording(auto_stop=False)
                self.recording_started.emit()

            elif self.action == "stop":
                path = stop_recording()
                self.recording_stopped.emit(str(path))

        except Exception as error:
            self.error_occurred.emit(str(error))


class TranscriptionWorker(QThread):

    transcription_finished = Signal(dict)
    error_occurred = Signal(str)

    def __init__(self, audio_path):
        super().__init__()
        self.audio_path = audio_path

    def run(self):
        try:
            result = transcribe_audio(self.audio_path)
            self.transcription_finished.emit(result)
        except Exception as error:
            self.error_occurred.emit(str(error))


class ModelLoader(QThread):

    model_loaded = Signal()
    error_occurred = Signal(str)

    def run(self):
        try:
            get_model()
            self.model_loaded.emit()
        except Exception as error:
            self.error_occurred.emit(str(error))


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("تمرین حافظه فعال")
        self.setMinimumSize(700, 550)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        # Application and window icon
        icon_path = IMAGE_FOLDER / "working_brain.png"

        self.app_icon = QIcon(str(icon_path))
        self.setWindowIcon(self.app_icon)
        QApplication.setWindowIcon(self.app_icon)

        self.setStyleSheet("""
            QWidget {
                font-size: 14px;
            }

            QLabel {
                color: #222222;
                padding: 6px 14px;
            }

            QPushButton {
                padding: 10px;
                min-height: 30px;
            }

            QSpinBox {
                padding: 5px 8px;
                min-height: 36px;
            }

            QSpinBox::up-button {
                subcontrol-origin: border;
                subcontrol-position: top right;
                width: 28px;
                min-height: 18px;
            }

            QSpinBox::down-button {
                subcontrol-origin: border;
                subcontrol-position: bottom right;
                width: 28px;
                min-height: 18px;
            }

            QSpinBox::up-arrow,
            QSpinBox::down-arrow {
                width: 9px;
                height: 9px;
            }
        """)

        self.participant_name = ""
        self.num_words = 5
        self.num_rounds = 10
        self.current_round = 1

        self.selected_words = []
        self.expected_answer = []
        self.results = []

        self.audio_worker = None
        self.recording_worker = None
        self.transcription_worker = None

        self.is_recording = False
        self.is_stopping = False

        self.recording_timer = QTimer(self)
        self.recording_timer.setSingleShot(True)
        self.recording_timer.timeout.connect(
            self.request_stop_recording
        )

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        self.create_settings_screen()
        self.create_session_screen()
        self.create_summary_screen()

        self.stack.setCurrentWidget(self.settings_screen)

    # SETTINGS

    def create_settings_screen(self):

        self.settings_screen = QWidget()
        self.settings_screen.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        layout = QVBoxLayout(self.settings_screen)
        layout.setContentsMargins(50, 35, 50, 35)
        layout.setSpacing(15)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        title = QLabel("تمرین حافظه فعال")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        title.setStyleSheet("""
            font-size: 26px;
            font-weight: bold;
            padding: 10px 16px;
        """)

        subtitle = QLabel(
            "ابتدا به کلمات گوش دهید، آنها را به خاطر بسپارید "
            "و سپس به ترتیب معکوس بیان کنید."
        )
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        subtitle.setWordWrap(True)

        name_label = QLabel("نام شرکت‌کننده:")
        name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name_label.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("نام خود را وارد کنید")
        self.name_input.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.name_input.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )
        self.name_input.setMinimumHeight(40)

        name_palette = QPalette(self.name_input.palette())
        name_palette.setColor(
            QPalette.ColorRole.Text,
            QColor("#222222")
        )
        name_palette.setColor(
            QPalette.ColorRole.PlaceholderText,
            QColor("#777777")
        )
        self.name_input.setPalette(name_palette)

        words_label = QLabel("تعداد کلمات در هر مرحله:")
        words_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        words_label.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        self.words_input = PersianSpinBox()
        self.words_input.setRange(2, 9)
        self.words_input.setValue(5)

        rounds_label = QLabel("تعداد مراحل:")
        rounds_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        rounds_label.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        self.rounds_input = PersianSpinBox()
        self.rounds_input.setRange(1, 20)
        self.rounds_input.setValue(10)

        self.start_button = QPushButton("شروع تست")
        self.start_button.clicked.connect(self.start_session)

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(25)
        layout.addWidget(
            name_label,
            alignment=Qt.AlignmentFlag.AlignCenter
        )
        layout.addWidget(self.name_input)
        layout.addWidget(
            words_label,
            alignment=Qt.AlignmentFlag.AlignCenter
        )
        layout.addWidget(self.words_input)
        layout.addWidget(
            rounds_label,
            alignment=Qt.AlignmentFlag.AlignCenter
        )
        layout.addWidget(self.rounds_input)
        layout.addSpacing(20)
        layout.addWidget(self.start_button)
        layout.addStretch()

        self.stack.addWidget(self.settings_screen)

    # SESSION

    def create_session_screen(self):

        self.session_screen = QWidget()
        self.session_screen.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        layout = QVBoxLayout(self.session_screen)

        self.round_label = QLabel("مرحله ۱")
        self.round_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.round_label.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.round_label.setStyleSheet(
            "font-size: 24px; font-weight: bold;"
        )

        self.status_label = QLabel("آماده شروع")
        self.status_label.setWordWrap(True)
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        self.play_button = QPushButton("پخش کلمات")
        self.record_button = QPushButton("شروع ضبط")
        self.stop_button = QPushButton("توقف ضبط")

        self.record_button.setEnabled(False)
        self.stop_button.setEnabled(False)

        self.play_button.clicked.connect(self.handle_play_button)
        self.record_button.clicked.connect(self.start_recording)
        self.stop_button.clicked.connect(
            self.request_stop_recording
        )

        layout.addWidget(self.round_label)
        layout.addSpacing(20)
        layout.addWidget(self.status_label)
        layout.addSpacing(20)
        layout.addWidget(self.play_button)
        layout.addWidget(self.record_button)
        layout.addWidget(self.stop_button)
        layout.addStretch()

        self.stack.addWidget(self.session_screen)

    # SUMMARY

    def create_summary_screen(self):

        self.summary_screen = QWidget()
        self.summary_screen.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        layout = QVBoxLayout(self.summary_screen)
        layout.setContentsMargins(20, 15, 20, 15)
        layout.setSpacing(12)

        title = QLabel("خلاصه تست")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(
            "font-size: 26px; font-weight: bold; padding: 10px;"
        )

        self.results_box = QTextBrowser()
        self.results_box.setReadOnly(True)
        self.results_box.setOpenLinks(False)
        self.results_box.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        self.results_box.setStyleSheet("""
            QTextBrowser {
                border: 1px solid #cccccc;
                border-radius: 6px;
                padding: 12px;
                background-color: white;
                color: #222222;
                font-size: 14px;
            }
        """)

        self.pdf_label = QLabel()
        self.pdf_label.setWordWrap(True)
        self.pdf_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.pdf_label.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        save_pdf_button = QPushButton("ذخیره گزارش PDF")
        save_pdf_button.clicked.connect(self.save_pdf_report)

        new_session_button = QPushButton("تست جدید")
        new_session_button.clicked.connect(self.back_to_settings)

        layout.addWidget(title)
        layout.addWidget(self.results_box, 1)
        layout.addWidget(self.pdf_label)
        layout.addWidget(save_pdf_button)
        layout.addWidget(new_session_button)

        self.stack.addWidget(self.summary_screen)

    def show_persian_message(self, icon, title, message):
        message_box = QMessageBox(self)
        message_box.setIcon(icon)
        message_box.setWindowTitle(title)
        message_box.setText(message)
        message_box.setStandardButtons(QMessageBox.StandardButton.Ok)
        message_box.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        for label in message_box.findChildren(QLabel):
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        message_box.exec()

    # START SESSION

    def start_session(self):

        self.participant_name = self.name_input.text().strip()

        if not self.participant_name:
            self.show_persian_message(
                QMessageBox.Icon.Warning,
                "نام وارد نشده است",
                "لطفا نام شرکت‌کننده را وارد کنید."
            )
            return

        self.num_words = self.words_input.value()
        self.num_rounds = self.rounds_input.value()

        self.current_round = 1
        self.results = []

        self.stack.setCurrentWidget(self.session_screen)

        # Load the speech-recognition model before starting the first round.
        self.status_label.setText(
            "در حال بارگذاری مدل تشخیص گفتار...\n"
        )
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
        )

        self.play_button.setEnabled(False)
        self.record_button.setEnabled(False)
        self.stop_button.setEnabled(False)
        self.start_button.setEnabled(False)

        self.model_loader = ModelLoader()
        self.model_loader.model_loaded.connect(self.model_loading_finished)
        self.model_loader.error_occurred.connect(self.model_loading_error)
        self.model_loader.start()

    def model_loading_finished(self):
        self.start_button.setEnabled(True)
        self.begin_round()

    def model_loading_error(self, message):
        self.start_button.setEnabled(True)
        self.status_label.setText(
            "بارگذاری مدل تشخیص گفتار ناموفق بود."
        )

        error_box = QMessageBox(self)
        error_box.setIcon(QMessageBox.Icon.Critical)
        error_box.setWindowTitle("خطا در بارگذاری مدل")
        error_box.setText(
            "مدل تشخیص گفتار بارگذاری نشد.\n"
            "لطفا اتصال اینترنت یا تنظیمات مدل را بررسی کنید."
        )
        error_box.setInformativeText(message)
        error_box.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        for label in error_box.findChildren(QLabel):
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        error_box.exec()
        self.stack.setCurrentWidget(self.settings_screen)

    def begin_round(self):

        self.selected_words = []
        self.expected_answer = []

        self.round_label.setText(
            f"مرحله {to_persian_digits(self.current_round)} "
            f"از {to_persian_digits(self.num_rounds)}"
        )

        self.status_label.setText(
            "برای شروع، روی «پخش کلمات» کلیک کنید."
        )

        self.play_button.setText("پخش کلمات")
        self.play_button.setEnabled(True)
        self.record_button.setEnabled(False)
        self.stop_button.setEnabled(False)

    # ROUND NAVIGATION

    def handle_play_button(self):

        if (
            len(self.results) >= self.current_round
            and self.current_round < self.num_rounds
        ):
            self.current_round += 1
            self.begin_round()

        self.play_words()

    # AUDIO PLAYBACK

    def play_words(self):

        self.play_button.setEnabled(False)
        self.record_button.setEnabled(False)
        self.stop_button.setEnabled(False)

        self.selected_words, self.expected_answer = (
            generate_question(self.num_words)
        )

        self.status_label.setText("در حال پخش کلمات...")

        self.audio_worker = AudioWorker(self.selected_words)
        self.audio_worker.finished_playing.connect(
            self.playback_finished
        )
        self.audio_worker.error_occurred.connect(
            self.playback_error
        )
        self.audio_worker.start()

    def playback_finished(self):

        self.status_label.setText(
            "پخش کلمات تمام شد. "
            "اکنون می‌توانید پاسخ خود را ضبط کنید."
        )

        self.record_button.setEnabled(True)

    def playback_error(self, message):

        self.status_label.setText(f"خطا در پخش صدا: {message}")
        self.play_button.setEnabled(True)

    # RECORDING

    def start_recording(self):

        self.record_button.setEnabled(False)
        self.play_button.setEnabled(False)

        self.status_label.setText("در حال راه‌اندازی میکروفون...")

        self.recording_worker = RecordingWorker("start")
        self.recording_worker.recording_started.connect(
            self.recording_started
        )
        self.recording_worker.error_occurred.connect(
            self.recording_error
        )
        self.recording_worker.start()

    def recording_started(self):

        self.is_recording = True
        self.is_stopping = False

        self.status_label.setText(
            "در حال ضبط... حداکثر زمان: "
            f"{to_persian_digits(MAX_RECORDING_DURATION)} ثانیه"
        )

        self.stop_button.setEnabled(True)
        self.recording_timer.start(MAX_RECORDING_DURATION * 1000)

    def request_stop_recording(self):

        if not self.is_recording or self.is_stopping:
            return

        self.is_stopping = True
        self.recording_timer.stop()
        self.stop_button.setEnabled(False)

        self.status_label.setText("در حال ذخیره فایل صوتی...")

        self.recording_worker = RecordingWorker("stop")
        self.recording_worker.recording_stopped.connect(
            self.recording_finished
        )
        self.recording_worker.error_occurred.connect(
            self.recording_error
        )
        self.recording_worker.start()

    def recording_finished(self, path):

        self.is_recording = False
        self.is_stopping = False

        self.status_label.setText(
            "ضبط صدا به پایان رسید. "
            "در حال تبدیل گفتار به متن..."
        )

        self.start_transcription(path)

    def recording_error(self, message):

        self.is_recording = False
        self.is_stopping = False
        self.recording_timer.stop()

        self.status_label.setText(f"خطا در ضبط صدا: {message}")
        self.play_button.setEnabled(True)

    # TRANSCRIPTION

    def start_transcription(self, audio_path):

        self.transcription_worker = TranscriptionWorker(audio_path)
        self.transcription_worker.transcription_finished.connect(
            self.transcription_finished
        )
        self.transcription_worker.error_occurred.connect(
            self.transcription_error
        )
        self.transcription_worker.start()

    def transcription_finished(self, transcription):

        user_answer = transcription["recognized_words"]

        positional_score, perfect_round = evaluate_response(
            self.expected_answer,
            user_answer,
        )

        result = {
            "round": self.current_round,
            "expected_answer": self.expected_answer.copy(),
            "user_answer": user_answer,
            "positional_score": positional_score,
            "perfect_round": perfect_round,
            "transcription": transcription["original_text"],
        }

        self.results.append(result)
        self.show_round_result(result)

    def transcription_error(self, message):

        self.status_label.setText(
            f"خطا در تبدیل گفتار به متن: {message}"
        )
        self.play_button.setEnabled(True)

    # ROUND RESULTS

    def show_round_result(self, result):

        expected = "، ".join(result["expected_answer"])
        actual = "، ".join(result["user_answer"])

        perfect_text = "بله" if result["perfect_round"] else "خیر"

        self.status_label.setText(
            f"پاسخ صحیح: {expected}\n"
            f"پاسخ شما: {actual}\n"
            f"امتیاز: "
            f"{to_persian_digits(result['positional_score'])}/"
            f"{to_persian_digits(self.num_words)}\n"
            f"امتیاز کل مرحله: {perfect_text}"
        )

        self.record_button.setEnabled(False)
        self.stop_button.setEnabled(False)

        if self.current_round < self.num_rounds:
            self.play_button.setText("مرحله بعد")
            self.play_button.setEnabled(True)
        else:
            self.play_button.setEnabled(False)
            self.show_summary()

    # SUMMARY AND PDF

    def show_summary(self):

        total_points = sum(
            result["positional_score"] for result in self.results
        )

        total_possible = self.num_words * len(self.results)

        perfect_rounds = sum(
            result["perfect_round"] for result in self.results
        )

        total_rounds = len(self.results)

        positional_accuracy = (
            total_points / total_possible if total_possible else 0
        )

        perfect_round_rate = (
            perfect_rounds / total_rounds if total_rounds else 0
        )

        summary = {
            "total_points": total_points,
            "total_possible": total_possible,
            "positional_accuracy": positional_accuracy,
            "perfect_rounds": perfect_rounds,
            "total_rounds": total_rounds,
            "perfect_round_rate": perfect_round_rate,
        }

        html = f"""
        <html dir="rtl">
        <body dir="rtl" style="text-align: center;">

            <h3 align="center">خلاصه تست</h3>

            <p dir="rtl" align="center">
                شرکت‌کننده: {escape(self.participant_name)}
            </p>

            <p dir="rtl" align="center">
                مجموع امتیاز ترتیب کلمات:
                {to_persian_digits(total_points)}/
                {to_persian_digits(total_possible)}
            </p>

            <p dir="rtl" align="center">
                درصد صحت ترتیب کلمات:
                {to_persian_digits(f'{positional_accuracy:.1%}')}
            </p>

            <p dir="rtl" align="center">
                تعداد کل پاسخ‌های کاملا صحیح:
                {to_persian_digits(perfect_rounds)}/
                {to_persian_digits(total_rounds)}
            </p>

            <p dir="rtl" align="center">
                درصد مراحل با پاسخ کاملا صحیح:
                {to_persian_digits(f'{perfect_round_rate:.1%}')}
            </p>

            <hr>
            <h3 align="center">جزئیات مراحل</h3>
        """

        for result in self.results:

            expected = "، ".join(result["expected_answer"])
            actual = "، ".join(result["user_answer"])

            perfect_text = (
                "بله" if result["perfect_round"] else "خیر"
            )

            html += f"""
            <h4 dir="rtl" align="center">
                مرحله {to_persian_digits(result["round"])}
            </h4>

            <p dir="rtl" align="center">
                پاسخ صحیح: {escape(expected)}
            </p>

            <p dir="rtl" align="center">
                پاسخ شما: {escape(actual)}
            </p>

            <p dir="rtl" align="center">
                امتیاز ترتیب کلمات:
                {to_persian_digits(result["positional_score"])}/
                {to_persian_digits(self.num_words)}
            </p>

            <p dir="rtl" align="center">
                امتیاز کل مرحله: {perfect_text}
            </p>

            <hr>
            """

        html += """
        </body>
        </html>
        """

        self.results_box.setHtml(html)

        self.session_summary = summary
        self.pdf_label.clear()
        self.stack.setCurrentWidget(self.summary_screen)

    def save_pdf_report(self):
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "ذخیره گزارش",
            str(Path.home() / "WorkingMemoryReport.pdf"),
            "PDF (*.pdf)",
        )
        if not filename:
            return

        output_path = Path(filename)
        # QFileDialog normally adds the selected extension. If it does not,
        # confirm any existing file at the actual destination.
        if output_path.suffix.lower() != ".pdf":
            output_path = output_path.with_name(output_path.name + ".pdf")
            if output_path.exists():
                answer = QMessageBox.question(
                    self, "بازنویسی گزارش", "فایل وجود دارد. جایگزین شود؟",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No,
                )
                if answer != QMessageBox.StandardButton.Yes:
                    return

        try:
            pdf_path = generate_session_pdf(
                participant_name=self.participant_name,
                num_words=self.num_words,
                results=self.results,
                summary=self.session_summary,
                output_path=output_path,
            )
            self.pdf_label.setText(
                f"گزارش با موفقیت ذخیره شد:\n{pdf_path}"
            )
        except Exception as error:
            self.pdf_label.setText(f"تهیه گزارش ناموفق بود:\n{error}")

    # NAVIGATION

    def back_to_settings(self):

        if (
            self.is_recording
            or self.is_stopping
            or self.recording_timer.isActive()
        ):
            self.show_persian_message(
                QMessageBox.Icon.Warning,
                "ضبط در حال انجام است",
                "لطفا ابتدا ضبط را متوقف کنید."
            )
            return

        self.stack.setCurrentWidget(self.settings_screen)

    # WINDOW CLOSE

    def closeEvent(self, event):

        workers_running = any(
            worker and worker.isRunning()
            for worker in (
                self.audio_worker,
                self.recording_worker,
                self.transcription_worker,
            )
        )

        if self.is_recording or self.is_stopping or workers_running:
            self.show_persian_message(
                QMessageBox.Icon.Warning,
                "عملیات در حال انجام است",
                "لطفا تا پایان عملیات جاری صبر کنید."
            )
            event.ignore()
            return

        event.accept()


def main():

    # Give Windows a unique identity for the application.
    # This helps Windows use the application's icon in the taskbar.
    if sys.platform == "win32":
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "WorkingMemoryTrainer.App"
        )

    app = QApplication(sys.argv)
    app.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

    # Set the application icon before creating the main window.
    icon_path = IMAGE_FOLDER / "working_brain.png"

    app_icon = QIcon(str(icon_path))
    app.setWindowIcon(app_icon)

    font_path = FONT_FOLDER / "Vazirmatn-Regular.ttf"

    QFontDatabase.addApplicationFont(str(FONT_FOLDER / "Vazirmatn-Bold.ttf"))
    font_id = QFontDatabase.addApplicationFont(str(font_path))

    if font_id != -1:
        font_families = QFontDatabase.applicationFontFamilies(font_id)

        if font_families:
            app.setFont(QFont(font_families[0], 12))
    else:
        print(f"Could not load font: {font_path}")

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
