import os

import soundfile

from typing import List
from PySide6.QtCore import *
from PySide6.QtWidgets import *
from PySide6.QtGui import *

from gui.Ui_MainWindow import Ui_MainWindow
from gui.diagnostics import build_diagnostic_report
from gui.slicing_tasks import SlicingResult, SlicingSettings, parse_slicing_settings, run_slicing_task


UI_TEXT = {
    "en": {
        "language": "Language",
        "add_files": "Add Audio Files...",
        "task_list": "Task List",
        "clear_list": "Clear List",
        "settings": "Settings",
        "threshold": "Threshold (dB)",
        "min_length": "Minimum Length (ms)",
        "min_interval": "Minimum Interval (ms)",
        "hop_size": "Hop Size (ms)",
        "max_silence": "Maximum Silence Length (ms)",
        "output_dir": "Output Directory (leave blank to use the source folder)",
        "output_placeholder": "Choose an output folder (optional)",
        "browse": "Browse...",
        "output_format": "Output Format",
        "about": "About",
        "export_diagnostics": "Export Diagnostics",
        "start": "Start Slicing",
        "slicing": "Slicing...",
        "drop_tip": "Drop audio files or folders here",
        "threshold_tip": "Audio below this RMS level is treated as silence.",
        "min_length_tip": "Minimum duration of each output clip.",
        "min_interval_tip": "Minimum silence duration required for a cut.",
        "hop_size_tip": "Analysis step size. Smaller values provide finer positioning.",
        "max_silence_tip": "Maximum silence retained around each output clip.",
        "browse_output": "Browse Output Directory",
        "select_audio": "Select Audio Files",
        "about_title": "About Audio Slicer",
        "about_body": (
            "Audio Slicer v1.4.0\n\n"
            "Automatically split long audio using RMS silence detection.\n\n"
            "Built with Python, PySide6, NumPy and SoundFile.\n\n"
            "Copyright 2020-2026 OpenVPI Team"
        ),
        "mp3_title": "MP3 Warning",
        "mp3_warning": (
            "MP3 is lossy and is not recommended for saving vocals. "
            "Consider FLAC if you want to save disk space. Continue?"
        ),
        "wait": "Please wait for slicing to complete!",
        "complete": "Slicing complete!",
        "processed": "Processed {count} file(s).",
        "generated": "Generated {count} output file(s).",
        "diagnostics_title": "Export Diagnostic Report",
        "diagnostics_filter": "Text Files (*.txt)",
        "diagnostics_saved": "Diagnostic report saved to:\n{path}",
        "diagnostics_failed": "Could not save diagnostic report:\n{error}",
    },
    "zh": {
        "language": "语言",
        "add_files": "添加音频文件...",
        "task_list": "任务列表",
        "clear_list": "清空列表",
        "settings": "切片设置",
        "threshold": "静音阈值 (dB)",
        "min_length": "最小片段长度 (ms)",
        "min_interval": "最小静音间隔 (ms)",
        "hop_size": "分析步长 (ms)",
        "max_silence": "最大保留静音 (ms)",
        "output_dir": "输出目录（留空则与原音频相同）",
        "output_placeholder": "选择输出文件夹（可选）",
        "browse": "浏览...",
        "output_format": "输出格式",
        "about": "关于",
        "export_diagnostics": "导出诊断报告",
        "start": "开始切片",
        "slicing": "切片中...",
        "drop_tip": "可将音频文件或文件夹拖放到这里",
        "threshold_tip": "RMS 低于该值的音频会被视为静音。",
        "min_length_tip": "每个输出片段允许的最短时长。",
        "min_interval_tip": "静音至少持续这么久才会触发切片。",
        "hop_size_tip": "分析音频的步长；数值越小，定位越精细。",
        "max_silence_tip": "每个输出片段前后最多保留的静音时长。",
        "browse_output": "选择输出目录",
        "select_audio": "选择音频文件",
        "about_title": "关于 Audio Slicer",
        "about_body": (
            "Audio Slicer v1.4.0\n\n"
            "通过 RMS 静音检测自动切分长音频。\n\n"
            "使用 Python、PySide6、NumPy 和 SoundFile 构建。\n\n"
            "Copyright 2020-2026 OpenVPI Team"
        ),
        "mp3_title": "MP3 格式提示",
        "mp3_warning": "MP3 是有损格式，不推荐用于保存人声。如需节省空间，建议使用 FLAC。是否继续？",
        "wait": "请等待当前切片任务完成！",
        "complete": "切片完成！",
        "processed": "已处理 {count} 个文件。",
        "generated": "已生成 {count} 个输出文件。",
        "diagnostics_title": "导出诊断报告",
        "diagnostics_filter": "文本文件 (*.txt)",
        "diagnostics_saved": "诊断报告已保存至：\n{path}",
        "diagnostics_failed": "无法保存诊断报告：\n{error}",
    },
}


class MainWindow(QMainWindow):
    def __init__(self):
        super(MainWindow, self).__init__()

        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self.language = "en"

        self.ui.pushButtonAddFiles.clicked.connect(self._q_add_audio_files)
        self.ui.pushButtonBrowse.clicked.connect(self._q_browse_output_dir)
        self.ui.pushButtonClearList.clicked.connect(self._q_clear_audio_list)
        self.ui.pushButtonAbout.clicked.connect(self._q_about)
        self.ui.pushButtonExportDiagnostics.clicked.connect(self._q_export_diagnostics)
        self.ui.pushButtonStart.clicked.connect(self._q_start)
        self.ui.comboBoxLanguage.currentIndexChanged.connect(self._q_change_language)

        self.ui.progressBar.setMinimum(0)
        self.ui.progressBar.setMaximum(100)
        self.ui.progressBar.setValue(0)
        self.ui.pushButtonStart.setDefault(True)

        validator = QRegularExpressionValidator(QRegularExpression(r"\d+"))
        self.ui.lineEditThreshold.setValidator(QDoubleValidator())
        self.ui.lineEditMinLen.setValidator(validator)
        self.ui.lineEditMinInterval.setValidator(validator)
        self.ui.lineEditHopSize.setValidator(validator)
        self.ui.lineEditMaxSilence.setValidator(validator)

        self.ui.listWidgetTaskList.setAlternatingRowColors(True)

        # State variables
        self.workers: list[QThread] = []
        self.workCount = 0
        self.workFinished = 0
        self.workSucceeded = 0
        self.workFailed = 0
        self.workResults: list[SlicingResult] = []
        self.processing = False

        self._apply_usability_layout()
        self._apply_language()

        self.setWindowTitle(QApplication.applicationName())

        # Must set to accept drag and drop events
        self.setAcceptDrops(True)

        # Get available formats/extensions supported
        self.availableFormats = [str(formatExt).lower(
        ) for formatExt in soundfile.available_formats().keys()]
        # libsndfile supports Opus in Ogg container
        # .opus is a valid extension and recommended for Ogg Opus (see RFC 7845, Section 9)
        # append opus for convenience as tools like youtube-dl(p) extract to .opus by default
        self.availableFormats.append("opus")

        self.formatAllFilter = " ".join(
            [f"*.{formatExt}" for formatExt in self.availableFormats])
        self.formatIndividualFilter = ";;".join(
            [f"{formatExt} (*.{formatExt})" for formatExt in sorted(self.availableFormats)])

    def _apply_usability_layout(self):
        self.ui.verticalLayout.setContentsMargins(18, 18, 18, 18)
        self.ui.verticalLayout.setSpacing(12)
        self.ui.horizontalLayout.setSpacing(12)
        self.ui.pushButtonAddFiles.setMinimumHeight(32)
        self.ui.pushButtonStart.setMinimumSize(120, 36)
        self.ui.comboBoxLanguage.setMinimumWidth(100)
        self.ui.listWidgetTaskList.setMinimumWidth(320)

    def _q_change_language(self, index: int):
        self.language = "zh" if index == 1 else "en"
        self._apply_language()

    def _apply_language(self):
        text = UI_TEXT[self.language]
        self.ui.labelLanguage.setText(text["language"])
        self.ui.pushButtonAddFiles.setText(text["add_files"])
        self.ui.groupBox.setTitle(text["task_list"])
        self.ui.pushButtonClearList.setText(text["clear_list"])
        self.ui.groupBox_2.setTitle(text["settings"])
        self.ui.label_2.setText(text["threshold"])
        self.ui.label_3.setText(text["min_length"])
        self.ui.label_4.setText(text["min_interval"])
        self.ui.label_5.setText(text["hop_size"])
        self.ui.label_6.setText(text["max_silence"])
        self.ui.label_7.setText(text["output_dir"])
        self.ui.lineEditOutputDir.setPlaceholderText(text["output_placeholder"])
        self.ui.pushButtonBrowse.setText(text["browse"])
        self.ui.label.setText(text["output_format"])
        self.ui.pushButtonAbout.setText(text["about"])
        self.ui.pushButtonExportDiagnostics.setText(text["export_diagnostics"])
        self.ui.pushButtonStart.setText(text["slicing"] if self.processing else text["start"])
        self.ui.listWidgetTaskList.setToolTip(text["drop_tip"])
        self.ui.lineEditThreshold.setToolTip(text["threshold_tip"])
        self.ui.lineEditMinLen.setToolTip(text["min_length_tip"])
        self.ui.lineEditMinInterval.setToolTip(text["min_interval_tip"])
        self.ui.lineEditHopSize.setToolTip(text["hop_size_tip"])
        self.ui.lineEditMaxSilence.setToolTip(text["max_silence_tip"])

    def _q_browse_output_dir(self):
        path = QFileDialog.getExistingDirectory(
            self, UI_TEXT[self.language]["browse_output"], ".")
        if path != "":
            self.ui.lineEditOutputDir.setText(QDir.toNativeSeparators(path))

    def _q_add_audio_files(self):
        if self.processing:
            self.warningProcessNotFinished()
            return

        paths, _ = QFileDialog.getOpenFileNames(
            self, UI_TEXT[self.language]["select_audio"], ".",
            f'Audio ({self.formatAllFilter});;{self.formatIndividualFilter}')
        for path in paths:
            self._add_audio_path(path)

    def _add_audio_path(self, path: str):
        item = QListWidgetItem()
        item.setSizeHint(QSize(200, 24))
        item.setText(QFileInfo(path).fileName())
        # Save full path at custom role
        item.setData(Qt.ItemDataRole.UserRole + 1, path)
        self.ui.listWidgetTaskList.addItem(item)

    def _is_supported_audio_file(self, path: str) -> bool:
        if not os.path.isfile(path):
            return False
        ext = os.path.splitext(path)[1]
        return ext[1:].lower() in self.availableFormats

    def _iter_audio_paths(self, path: str):
        if self._is_supported_audio_file(path):
            yield path
            return
        if not os.path.isdir(path):
            return

        for root, dirs, files in os.walk(path):
            dirs.sort()
            for filename in sorted(files):
                candidate = os.path.join(root, filename)
                if self._is_supported_audio_file(candidate):
                    yield candidate

    def _q_clear_audio_list(self):
        if self.processing:
            self.warningProcessNotFinished()
            return

        self.ui.listWidgetTaskList.clear()

    def _q_about(self):
        text = UI_TEXT[self.language]
        QMessageBox.information(
            self,
            text["about_title"],
            text["about_body"],
        )

    def _q_export_diagnostics(self):
        text = UI_TEXT[self.language]
        path, _ = QFileDialog.getSaveFileName(
            self,
            text["diagnostics_title"],
            "audio-slicer-diagnostics.txt",
            text["diagnostics_filter"],
        )
        if not path:
            return

        settings = {
            "Threshold (dB)": self.ui.lineEditThreshold.text(),
            "Minimum Length (ms)": self.ui.lineEditMinLen.text(),
            "Minimum Interval (ms)": self.ui.lineEditMinInterval.text(),
            "Hop Size (ms)": self.ui.lineEditHopSize.text(),
            "Maximum Silence Length (ms)": self.ui.lineEditMaxSilence.text(),
        }
        report = build_diagnostic_report(
            settings=settings,
            output_format=self.ui.buttonGroup.checkedButton().text(),
            results=self.workResults,
            available_formats=self.availableFormats,
        )

        try:
            with open(path, "w", encoding="utf-8") as report_file:
                report_file.write(report)
        except OSError as exc:
            QMessageBox.critical(
                self,
                text["diagnostics_title"],
                text["diagnostics_failed"].format(error=exc),
            )
            return

        QMessageBox.information(
            self,
            text["diagnostics_title"],
            text["diagnostics_saved"].format(path=QDir.toNativeSeparators(path)),
        )

    def _q_start(self):
        if self.processing:
            self.warningProcessNotFinished()
            return

        item_count = self.ui.listWidgetTaskList.count()
        if item_count == 0:
            return

        settings, error_message = parse_slicing_settings(
            self.ui.lineEditThreshold.text(),
            self.ui.lineEditMinLen.text(),
            self.ui.lineEditMinInterval.text(),
            self.ui.lineEditHopSize.text(),
            self.ui.lineEditMaxSilence.text(),
        )
        if error_message:
            QMessageBox.warning(self, QApplication.applicationName(), error_message)
            return

        output_format = self.ui.buttonGroup.checkedButton().text()
        if output_format == "mp3":
            text = UI_TEXT[self.language]
            ret = QMessageBox.warning(self, text["mp3_title"],
                                      text["mp3_warning"],
                                      QMessageBox.Ok | QMessageBox.Cancel, QMessageBox.Cancel)
            if ret == QMessageBox.Cancel:
                return

        output_dir = self.ui.lineEditOutputDir.text()

        class WorkThread(QThread):
            oneFinished = Signal(object)

            def __init__(self, filenames: List[str], output_dir: str, output_format: str, settings: SlicingSettings):
                super().__init__()

                self.filenames = filenames
                self.output_dir = output_dir
                self.output_format = output_format
                self.settings = settings

            def run(self):
                for filename in self.filenames:
                    result = run_slicing_task(
                        filename,
                        self.output_dir,
                        self.output_format,
                        self.settings,
                    )
                    self.oneFinished.emit(result)

        # Collect paths
        paths: list[str] = []
        for i in range(0, item_count):
            item = self.ui.listWidgetTaskList.item(i)
            path = item.data(Qt.ItemDataRole.UserRole + 1)  # Get full path
            paths.append(path)

        self.ui.progressBar.setMaximum(item_count)
        self.ui.progressBar.setValue(0)

        self.workCount = item_count
        self.workFinished = 0
        self.workSucceeded = 0
        self.workFailed = 0
        self.workResults = []
        self.setProcessing(True)

        # Start work thread
        worker = WorkThread(paths, output_dir, output_format, settings)
        worker.oneFinished.connect(self._q_oneFinished)
        worker.finished.connect(self._q_threadFinished)
        worker.start()

        self.workers.append(worker)  # Collect in case of auto deletion

    def _q_oneFinished(self, result: SlicingResult):
        self.workResults.append(result)
        self.workFinished += 1
        if result.success:
            self.workSucceeded += 1
        else:
            self.workFailed += 1
        self.ui.progressBar.setValue(self.workFinished)

    def _q_threadFinished(self):
        # Join all workers
        for worker in self.workers:
            worker.wait()
        self.workers.clear()
        self.setProcessing(False)
        self._show_completion_message(self.workResults)

    def _show_completion_message(self, results: list[SlicingResult]):
        processed_count = len(results)
        success_count = sum(1 for result in results if result.success)
        failed_count = processed_count - success_count
        total_outputs = sum(result.output_count for result in results)
        if failed_count == 0:
            text = UI_TEXT[self.language]
            QMessageBox.information(
                self,
                QApplication.applicationName(),
                "\n".join((
                    text["complete"],
                    text["processed"].format(count=processed_count),
                    text["generated"].format(count=total_outputs),
                )),
            )
            return

        first_failure = next(result for result in results if not result.success)
        failure_name = QFileInfo(first_failure.source_path).fileName() or first_failure.source_path
        failure_message = (
            f"Failed: {failure_name}\n{first_failure.error}"
            if first_failure.error
            else f"Failed: {failure_name}"
        )

        if success_count == 0:
            QMessageBox.critical(
                self,
                QApplication.applicationName(),
                f"Slicing failed for all {processed_count} file(s).\n{failure_message}",
            )
            return

        QMessageBox.warning(
            self,
            QApplication.applicationName(),
            "Slicing finished with errors.\n"
            f"Succeeded: {success_count}\n"
            f"Failed: {failed_count}\n"
            f"Generated {total_outputs} output file(s).\n"
            f"{failure_message}",
        )

    def warningProcessNotFinished(self):
        QMessageBox.warning(
            self,
            QApplication.applicationName(),
            UI_TEXT[self.language]["wait"],
        )

    def setProcessing(self, processing: bool):
        enabled = not processing
        text = UI_TEXT[self.language]
        self.ui.pushButtonStart.setText(
            text["slicing"] if processing else text["start"])
        self.ui.pushButtonStart.setEnabled(enabled)
        self.ui.pushButtonAddFiles.setEnabled(enabled)
        self.ui.listWidgetTaskList.setEnabled(enabled)
        self.ui.pushButtonClearList.setEnabled(enabled)
        self.ui.pushButtonExportDiagnostics.setEnabled(enabled)
        self.ui.lineEditThreshold.setEnabled(enabled)
        self.ui.lineEditMinLen.setEnabled(enabled)
        self.ui.lineEditMinInterval.setEnabled(enabled)
        self.ui.lineEditHopSize.setEnabled(enabled)
        self.ui.lineEditMaxSilence.setEnabled(enabled)
        self.ui.lineEditOutputDir.setEnabled(enabled)
        self.ui.pushButtonBrowse.setEnabled(enabled)
        self.processing = processing

    # Event Handlers
    def closeEvent(self, event):
        if self.processing:
            self.warningProcessNotFinished()
            event.ignore()

    def dragEnterEvent(self, event):
        urls = event.mimeData().urls()
        valid = False
        for url in urls:
            if not url.isLocalFile():
                continue
            path = url.toLocalFile()
            if os.path.isdir(path) or self._is_supported_audio_file(path):
                valid = True
                break
        if valid:
            event.accept()

    def dropEvent(self, event):
        urls = event.mimeData().urls()
        for url in urls:
            if not url.isLocalFile():
                continue
            path = url.toLocalFile()
            for audio_path in self._iter_audio_paths(path):
                self._add_audio_path(audio_path)
