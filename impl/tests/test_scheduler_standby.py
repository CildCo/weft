from odf.services import jobs


class FakeConnection:
    def __init__(self, got):
        self.got = got
        self.closed = False

    def execute(self, _statement):
        class Result:
            def __init__(self, value):
                self.value = value

            def scalar(self):
                return self.value

        return Result(self.got)

    def close(self):
        self.closed = True


class FakeEngine:
    class dialect:
        name = "postgresql"

    def __init__(self, values):
        self.values = list(values)
        self.connections = []

    def connect(self):
        connection = FakeConnection(self.values.pop(0))
        self.connections.append(connection)
        return connection


def test_scheduler_standby_retries_until_lock(monkeypatch):
    engine = FakeEngine([False, True])
    monkeypatch.setattr("odf.db.engine", engine)
    slept = []
    monkeypatch.setattr(jobs.time, "sleep", lambda seconds: slept.append(seconds))
    ran = []
    monkeypatch.setattr(jobs, "scheduler_loop", lambda: ran.append(True))

    jobs.scheduler_main()

    assert ran == [True]
    assert len(engine.connections) == 2
    assert engine.connections[0].closed is True
    assert engine.connections[1].closed is True
    assert slept == [jobs.STANDBY_RETRY_S]


def test_scheduler_without_postgres_runs_directly(monkeypatch):
    class SqliteEngine:
        class dialect:
            name = "sqlite"

    monkeypatch.setattr("odf.db.engine", SqliteEngine())
    ran = []
    monkeypatch.setattr(jobs, "scheduler_loop", lambda: ran.append(True))

    jobs.scheduler_main()

    assert ran == [True]
