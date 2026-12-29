from __future__ import annotations

import logging
import pathlib

from codemagic.utilities import log as log_utils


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
