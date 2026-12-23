"""log_monitor command construction (no simulator needed)."""

import io

import log_monitor
import pytest


class FakeProcess:
    def __init__(self, cmd, stdout="", stderr="", returncode=0):
        self.args = cmd
        self.stdout = io.StringIO(stdout)
        self.stderr = io.StringIO(stderr)
        self.returncode = returncode

    def wait(self):
        return self.returncode

    def terminate(self):
        pass


@pytest.fixture
def fake_popen(monkeypatch):
    """Replace Popen; returns the commands run. Set `result` to change the process."""
    calls, result = [], {}

    def popen(cmd, **_kwargs):
        calls.append(cmd)
        return FakeProcess(cmd, **result)

    monkeypatch.setattr(log_monitor.subprocess, "Popen", popen)
    monkeypatch.setattr(log_monitor.signal, "signal", lambda *_: None)
    return calls, result


def test_last_reads_history_with_log_show(fake_popen):
    calls, result = fake_popen
    result["stdout"] = "something error happened\n"
    monitor = log_monitor.LogMonitor(app_bundle_id="com.example.MyApp")

    assert monitor.stream_logs(last_minutes=monitor.parse_time_duration("90s") / 60)

    assert calls[0][4:8] == ["log", "show", "--last", "90s"]
    assert "--start" not in calls[0]
    assert "--predicate" in calls[0]
    assert monitor.error_count == 1


def test_live_capture_still_uses_log_stream(fake_popen):
    calls, _ = fake_popen

    assert log_monitor.LogMonitor().stream_logs(follow=True)

    assert calls[0][4:] == ["log", "stream"]


@pytest.mark.parametrize("window", [{"last_minutes": 5}, {"duration": 30}])
def test_failed_log_command_is_reported(fake_popen, capsys, window):
    _, result = fake_popen
    result.update(stderr="No devices are booted.\n", returncode=148)

    assert not log_monitor.LogMonitor().stream_logs(**window)

    assert "exit 148): No devices are booted." in capsys.readouterr().err


def test_logs_read_before_a_failure_are_kept(fake_popen, monkeypatch, tmp_path, capsys):
    _, result = fake_popen
    result.update(stdout="something error happened\n", stderr="gone\n", returncode=148)
    argv = ["log_monitor.py", "--duration", "30s", "--output", str(tmp_path)]
    monkeypatch.setattr(log_monitor.sys, "argv", argv)

    with pytest.raises(SystemExit) as stopped:
        log_monitor.main()

    assert stopped.value.code == 1
    assert "Total lines: 1" in capsys.readouterr().out
    assert any("something error" in f.read_text() for f in tmp_path.iterdir())


def test_stream_stopped_by_signal_is_not_a_failure(fake_popen):
    _, result = fake_popen
    result["returncode"] = -15

    assert log_monitor.LogMonitor().stream_logs(follow=True)
