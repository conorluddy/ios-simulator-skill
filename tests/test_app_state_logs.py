"""app_state_capture log capture (no simulator needed)."""

from types import SimpleNamespace

import app_state_capture
import pytest


@pytest.fixture
def log_show(monkeypatch):
    """Replace subprocess.run; set attributes on the returned result to change it."""
    result = SimpleNamespace(stdout="", stderr="", returncode=0)
    monkeypatch.setattr(app_state_capture.subprocess, "run", lambda *_a, **_k: result)
    return result


def capture(tmp_path):
    capturer = app_state_capture.AppStateCapture(app_bundle_id="com.example.MyApp")
    return capturer.capture_logs(tmp_path / "app-logs.txt")


def test_failed_log_command_is_not_captured(log_show, tmp_path):
    log_show.stderr = "Invalid device: booted\n"
    log_show.returncode = 148

    assert capture(tmp_path) == {"captured": False, "error": "exit 148: Invalid device: booted"}


def test_successful_log_command_is_counted(log_show, tmp_path):
    log_show.stdout = "an error\na warning"

    assert capture(tmp_path) == {"captured": True, "lines": 2, "warnings": 1, "errors": 1}


def test_cli_says_why_logs_were_not_captured(monkeypatch, capsys):
    summary = {"output_dir": "out", "logs": {"captured": False, "error": "exit 148: nope"}}
    monkeypatch.setattr(app_state_capture, "resolve_udid", lambda _udid: "UDID-1")
    monkeypatch.setattr(app_state_capture.AppStateCapture, "capture_all", lambda *_a, **_k: summary)
    monkeypatch.setattr("sys.argv", ["app_state_capture.py"])

    app_state_capture.main()

    assert "Logs not captured: exit 148: nope" in capsys.readouterr().out
