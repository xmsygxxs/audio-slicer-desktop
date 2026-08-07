import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from gui.mainwindow import MainWindow
from gui.slicing_tasks import SlicingResult


class MainWindowCompletionMessageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.window = MainWindow()

    def tearDown(self):
        self.window.close()

    def test_show_completion_message_uses_warning_when_some_tasks_fail(self):
        results = [
            SlicingResult(
                source_path="ok.wav",
                success=True,
                output_paths=("ok_0.wav", "ok_1.wav"),
            ),
            SlicingResult(
                source_path="bad.wav",
                success=False,
                error="RuntimeError: disk full",
            ),
        ]

        with (
            mock.patch.object(QMessageBox, "information") as information,
            mock.patch.object(QMessageBox, "warning") as warning,
            mock.patch.object(QMessageBox, "critical") as critical,
        ):
            self.window._show_completion_message(results)

        information.assert_not_called()
        critical.assert_not_called()
        warning.assert_called_once()
        self.assertIn("bad.wav", warning.call_args.args[2])

    def test_start_blocks_invalid_settings_before_worker_starts(self):
        self.window.ui.listWidgetTaskList.addItem("input.wav")

        with (
            mock.patch.object(QMessageBox, "warning") as warning,
            mock.patch("gui.mainwindow.parse_slicing_settings", return_value=(None, "Invalid settings")) as parse_settings,
            mock.patch("gui.mainwindow.QThread.start") as thread_start,
        ):
            self.window._q_start()

        parse_settings.assert_called_once()
        thread_start.assert_not_called()
        warning.assert_called_once()
        self.assertFalse(self.window.processing)
        self.assertEqual(self.window.workFinished, 0)

    def test_iter_audio_paths_recursively_filters_supported_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            nested = root / "nested"
            nested.mkdir()
            wav_path = root / "voice.wav"
            flac_path = nested / "music.FLAC"
            text_path = root / "notes.txt"
            wav_path.touch()
            flac_path.touch()
            text_path.touch()

            paths = list(self.window._iter_audio_paths(str(root)))

        self.assertEqual(paths, [str(wav_path), str(flac_path)])

    def test_language_selector_updates_interface_text(self):
        self.window.ui.comboBoxLanguage.setCurrentIndex(1)

        self.assertEqual(self.window.language, "zh")
        self.assertEqual(self.window.ui.pushButtonAddFiles.text(), "添加音频文件...")
        self.assertEqual(self.window.ui.pushButtonStart.text(), "开始切片")
        self.assertIn("RMS", self.window.ui.lineEditThreshold.toolTip())

        self.window.setProcessing(True)
        self.assertEqual(self.window.ui.pushButtonStart.text(), "切片中...")
        self.window.setProcessing(False)

        self.window.ui.comboBoxLanguage.setCurrentIndex(0)
        self.assertEqual(self.window.language, "en")
        self.assertEqual(self.window.ui.pushButtonStart.text(), "Start Slicing")

    def test_export_diagnostics_writes_privacy_safe_report(self):
        source_path = r"C:\Users\tester\private\voice.wav"
        self.window.workResults = [
            SlicingResult(
                source_path=source_path,
                success=True,
                output_paths=(r"C:\Users\tester\private\voice_0.wav",),
            )
        ]

        with tempfile.TemporaryDirectory() as temp_dir:
            report_path = Path(temp_dir) / "diagnostics.txt"
            with (
                mock.patch.object(QFileDialog, "getSaveFileName", return_value=(str(report_path), "")),
                mock.patch.object(QMessageBox, "information") as information,
            ):
                self.window._q_export_diagnostics()

            report = report_path.read_text(encoding="utf-8")

        self.assertIn("Processed: 1", report)
        self.assertIn("voice.wav | SUCCESS | Outputs: 1", report)
        self.assertNotIn(source_path, report)
        information.assert_called_once()


if __name__ == "__main__":
    unittest.main()
