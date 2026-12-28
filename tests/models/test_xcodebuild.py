from __future__ import annotations

import pathlib
import sys

from codemagic.models.xcodebuild import Xcodebuild
from codemagic.models.xcodebuild import XcodebuildCliProcess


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
