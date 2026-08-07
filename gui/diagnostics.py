import os
import platform
from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime

import numpy
import PySide6
import soundfile

from gui.slicing_tasks import SlicingResult


APP_VERSION = "1.4.0"


def build_diagnostic_report(
    settings: Mapping[str, str],
    output_format: str,
    results: Sequence[SlicingResult],
    available_formats: Iterable[str],
    generated_at: datetime | None = None,
) -> str:
    generated_at = generated_at or datetime.now()
    succeeded = sum(1 for result in results if result.success)
    failed = len(results) - succeeded

    lines = [
        "Audio Slicer Diagnostics",
        f"Generated: {generated_at.astimezone().isoformat(timespec='seconds')}",
        "",
        "[Environment]",
        f"Application: Audio Slicer {APP_VERSION}",
        f"Operating System: {platform.system()} {platform.release()}",
        f"Python: {platform.python_version()}",
        f"PySide6: {PySide6.__version__}",
        f"NumPy: {numpy.__version__}",
        f"SoundFile: {soundfile.__version__}",
        "",
        "[Capabilities]",
        f"Supported Audio Formats: {', '.join(sorted(set(available_formats)))}",
        "",
        "[Current Settings]",
    ]

    lines.extend(f"{name}: {value}" for name, value in settings.items())
    lines.extend((
        f"Output Format: {output_format}",
        "",
        "[Latest Results]",
        f"Processed: {len(results)}",
        f"Succeeded: {succeeded}",
        f"Failed: {failed}",
    ))

    if not results:
        lines.append("No tasks have been processed in this session.")
    else:
        for result in results:
            status = "SUCCESS" if result.success else "FAILED"
            name = os.path.basename(result.source_path)
            detail = f"Outputs: {result.output_count}"
            if result.error:
                detail += f" | Error: {_redact_result_paths(result.error, result)}"
            lines.append(f"- {name} | {status} | {detail}")

    return "\n".join(lines) + "\n"


def _redact_result_paths(message: str, result: SlicingResult) -> str:
    sensitive_paths = [result.source_path, *result.output_paths, os.path.expanduser("~")]
    redacted = message
    for path in sorted((path for path in sensitive_paths if path), key=len, reverse=True):
        redacted = redacted.replace(path, "<redacted-path>")
    return redacted
