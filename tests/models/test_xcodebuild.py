from __future__ import annotations

import io
import logging
import pathlib
import sys
from typing import List

from codemagic.models.xcodebuild import Xcodebuild
from codemagic.models.xcodebuild import XcodebuildCliProcess
from codemagic.utilities import log as log_utils


def test_handle_streams_split_multibyte_utf8(capsys):
    process = XcodebuildCliProcess(["true"], print_streams=True)
    try:
        full_bytes = "テスト\n".encode("utf-8")
        with process.log_path.open("wb") as log_fd:
            log_fd.write(full_bytes[:2])
            log_fd.flush()
            process._handle_streams(buffer_size=8192)

            log_fd.write(full_bytes[2:])
            log_fd.flush()
            process._handle_streams()

        captured = capsys.readouterr()
        assert captured.out == "テスト\n"
    finally:
        if process._buffer:
            process._buffer.close()
        process.log_path.unlink(missing_ok=True)


def test_execute_split_multibyte_utf8_subprocess(capsys):
    script = (
        "import sys, time; "
        "data = 'テスト\\n'.encode('utf-8'); "
        "sys.stdout.buffer.write(data[:2]); "
        "sys.stdout.buffer.flush(); "
        "time.sleep(0.05); "
        "sys.stdout.buffer.write(data[2:]); "
        "sys.stdout.buffer.flush()"
    )
    process = XcodebuildCliProcess([sys.executable, "-c", script], print_streams=True)
    try:
        process.execute(poll_interval=0.01)
        captured = capsys.readouterr()
        assert process.returncode == 0
        assert captured.out == "テスト\n"
        assert process.stdout == "テスト\n"
    finally:
        process.log_path.unlink(missing_ok=True)


def test_execute_invalid_utf8_bytes(capsys):
    script = "import sys; sys.stdout.buffer.write(b'prefix \\xff\\xfe suffix\\n'); sys.stdout.buffer.flush()"
    process = XcodebuildCliProcess([sys.executable, "-c", script], print_streams=True)
    try:
        process.execute()
        captured = capsys.readouterr()
        assert process.returncode == 0
        assert captured.out == "prefix \ufffd\ufffd suffix\n"
        assert process.stdout == "prefix \ufffd\ufffd suffix\n"
    finally:
        process.log_path.unlink(missing_ok=True)


def test_log_process_invalid_utf8_bytes(tmp_path: pathlib.Path):
    xcodebuild = Xcodebuild(
        xcode_project=tmp_path / "App.xcodeproj",
        scheme_name="App",
    )
    xcodebuild.logs_path = tmp_path / "xcodebuild.log"

    script = "import sys; sys.stdout.buffer.write(b'line \\x80 end\\n'); sys.stdout.buffer.flush()"
    process = XcodebuildCliProcess([sys.executable, "-c", script], print_streams=False)
    try:
        process.execute()
        xcodebuild._log_process(process)
        logged = xcodebuild.logs_path.read_text(encoding="utf-8")
        assert "line \ufffd end\n" in logged
    finally:
        process.log_path.unlink(missing_ok=True)


def test_execute_empty_and_ascii_output(capsys):
    empty_proc = XcodebuildCliProcess([sys.executable, "-c", "pass"], print_streams=True)
    ascii_proc = XcodebuildCliProcess([sys.executable, "-c", "print('hello')"], print_streams=True)
    try:
        empty_proc.execute()
        assert empty_proc.returncode == 0
        assert empty_proc.stdout == ""
        assert capsys.readouterr().out == ""

        ascii_proc.execute()
        assert ascii_proc.returncode == 0
        assert ascii_proc.stdout == "hello\n"
        assert capsys.readouterr().out == "hello\n"
    finally:
        empty_proc.log_path.unlink(missing_ok=True)
        ascii_proc.log_path.unlink(missing_ok=True)


def test_execute_normalizes_line_endings(capsys):
    script = r"import sys; sys.stdout.buffer.write(b'10%\r20%\r\ndone\r\n'); sys.stdout.buffer.flush()"
    process = XcodebuildCliProcess([sys.executable, "-c", script], print_streams=True)
    try:
        process.execute()
        assert capsys.readouterr().out == "10%\n20%\ndone\n"
        assert process.stdout == "10%\n20%\ndone\n"
    finally:
        process.log_path.unlink(missing_ok=True)


def test_handle_streams_split_crlf(capsys):
    process = XcodebuildCliProcess(["true"], print_streams=True)
    try:
        with process.log_path.open("wb") as log_fd:
            log_fd.write(b"line1\r")
            log_fd.flush()
            process._handle_streams(buffer_size=8192)

            log_fd.write(b"\nline2\r\n")
            log_fd.flush()
            process._handle_streams()

        captured = capsys.readouterr()
        assert captured.out == "line1\nline2\n"
    finally:
        if process._buffer:
            process._buffer.close()
        process.log_path.unlink(missing_ok=True)


def test_execute_non_utf8_stdout_locale(monkeypatch):
    # US-ASCII stdout: multibyte UTF-8 and replacement chars cannot be encoded
    ascii_buf = io.BytesIO()
    ascii_stdout = io.TextIOWrapper(ascii_buf, encoding="ascii", errors="strict")
    monkeypatch.setattr(sys, "stdout", ascii_stdout)

    script = "import sys; sys.stdout.buffer.write('テスト '.encode('utf-8') + b'\\xff\\n'); sys.stdout.buffer.flush()"
    process = XcodebuildCliProcess([sys.executable, "-c", script], print_streams=True)
    try:
        process.execute()
        ascii_stdout.flush()
        assert process.returncode == 0
        assert ascii_buf.getvalue() == b"??? ?\n"
        assert process.stdout == "テスト \ufffd\n"
    finally:
        process.log_path.unlink(missing_ok=True)

    # ISO-8859-1 stdout: 'é' is representable, replacement char U+FFFD is not
    latin1_buf = io.BytesIO()
    latin1_stdout = io.TextIOWrapper(latin1_buf, encoding="iso8859-1", errors="strict")
    monkeypatch.setattr(sys, "stdout", latin1_stdout)

    script_latin1 = (
        "import sys; sys.stdout.buffer.write('café '.encode('utf-8') + b'\\xff\\n'); sys.stdout.buffer.flush()"
    )
    process_latin1 = XcodebuildCliProcess([sys.executable, "-c", script_latin1], print_streams=True)
    try:
        process_latin1.execute()
        latin1_stdout.flush()
        assert process_latin1.returncode == 0
        assert latin1_buf.getvalue().decode("iso8859-1") == "café ?\n"
        assert process_latin1.stdout == "café \ufffd\n"
    finally:
        process_latin1.log_path.unlink(missing_ok=True)


def test_execute_with_xcpretty(capsys):
    class FakeXcpretty:
        def __init__(self):
            self.chunks: List[str] = []
            self.flushed = False

        def format(self, chunk: str):
            self.chunks.append(chunk)

        def flush(self):
            self.flushed = True

    fake_xcpretty = FakeXcpretty()
    script = (
        "import sys, time; "
        "data = 'テスト '.encode('utf-8') + b'\\xff\\n'; "
        "sys.stdout.buffer.write(data[:2]); "
        "sys.stdout.buffer.flush(); "
        "time.sleep(0.05); "
        "sys.stdout.buffer.write(data[2:]); "
        "sys.stdout.buffer.flush()"
    )
    process = XcodebuildCliProcess(
        [sys.executable, "-c", script],
        xcpretty=fake_xcpretty,  # type: ignore[arg-type]
        print_streams=True,
    )
    try:
        process.execute(poll_interval=0.01)
        assert process.returncode == 0
        assert "".join(fake_xcpretty.chunks) == "テスト \ufffd\n"
        assert fake_xcpretty.flushed is True
        assert capsys.readouterr().out == ""
        assert process.stdout == "テスト \ufffd\n"
    finally:
        process.log_path.unlink(missing_ok=True)


def test_file_handler_uses_utf8_encoding(tmp_path: pathlib.Path, monkeypatch):
    log_file = tmp_path / "codemagic.log"
    monkeypatch.setattr(log_utils, "get_log_path", lambda: log_file)
    previous_handler = log_utils.LogHandlers._file_handler
    handler = log_utils.LogHandlers.configure_file_handler()
    try:
        assert handler.encoding == "utf-8"
        record = logging.LogRecord(
            name="test",
            level=logging.DEBUG,
            pathname=__file__,
            lineno=1,
            msg="STDOUT: %s",
            args=("café テスト",),
            exc_info=None,
        )
        handler.emit(record)
        handler.flush()
        assert "café テスト" in log_file.read_text(encoding="utf-8")
    finally:
        handler.close()
        log_utils.LogHandlers._file_handler = previous_handler
