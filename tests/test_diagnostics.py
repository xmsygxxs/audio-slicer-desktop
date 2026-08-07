import unittest
from datetime import datetime, timezone

from gui.diagnostics import build_diagnostic_report
from gui.slicing_tasks import SlicingResult


class DiagnosticReportTests(unittest.TestCase):
    def test_report_contains_environment_settings_and_result_summary(self):
        report = build_diagnostic_report(
            settings={"Threshold (dB)": "-40", "Minimum Length (ms)": "5000"},
            output_format="wav",
            results=[
                SlicingResult(
                    source_path=r"C:\Users\tester\voice.wav",
                    success=True,
                    output_paths=("voice_0.wav", "voice_1.wav"),
                ),
                SlicingResult(
                    source_path=r"C:\Users\tester\broken.wav",
                    success=False,
                    error="RuntimeError: unsupported encoding",
                ),
            ],
            available_formats=["wav", "flac", "wav"],
            generated_at=datetime(2026, 8, 7, 12, 0, tzinfo=timezone.utc),
        )

        self.assertIn("[Environment]", report)
        self.assertIn("[Current Settings]", report)
        self.assertIn("Threshold (dB): -40", report)
        self.assertIn("Supported Audio Formats: flac, wav", report)
        self.assertIn("Processed: 2", report)
        self.assertIn("Succeeded: 1", report)
        self.assertIn("Failed: 1", report)
        self.assertIn("voice.wav | SUCCESS | Outputs: 2", report)
        self.assertIn("broken.wav | FAILED", report)

    def test_report_redacts_paths_from_error_messages(self):
        source_path = r"C:\Users\tester\private\secret.wav"
        output_path = r"C:\Users\tester\private\secret_0.wav"
        report = build_diagnostic_report(
            settings={},
            output_format="wav",
            results=[
                SlicingResult(
                    source_path=source_path,
                    success=False,
                    output_paths=(output_path,),
                    error=f"Failed to read {source_path}; partial output: {output_path}",
                )
            ],
            available_formats=["wav"],
        )

        self.assertNotIn(source_path, report)
        self.assertNotIn(output_path, report)
        self.assertIn("secret.wav | FAILED", report)
        self.assertIn("<redacted-path>", report)


if __name__ == "__main__":
    unittest.main()
