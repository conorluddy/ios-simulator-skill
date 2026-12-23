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
