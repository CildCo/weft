import time

from odf.dashboards import service
from odf.db import SessionLocal
from odf.settings import clear_overrides, replace_overrides


def _widget(wid):
    return {"id": wid, "type": "table", "dataset_id": 1}


def test_widgets_query_in_parallel(monkeypatch):
    monkeypatch.setattr(service, "validate_widget", lambda *a, **k: [])

    def slow(session, dataset_id, **kwargs):
        time.sleep(0.15)
        return {"columns": ["x"], "rows": [], "row_count": 0, "ms": 150}

    monkeypatch.setattr(service, "preview_dataset", slow)
    replace_overrides({"dashboard_parallel_workers": 4})
    try:
        with SessionLocal() as session:
            started = time.time()
            out = service._execute_widgets(
                session, {"widgets": [_widget("a"), _widget("b")]},
                10, project_id=1)
            elapsed = time.time() - started
        assert set(out) == {"a", "b"}
        assert out["a"]["error"] is None
        assert elapsed < 0.28
    finally:
        clear_overrides()


def test_widgets_run_sequentially_when_workers_disabled(monkeypatch):
    monkeypatch.setattr(service, "validate_widget", lambda *a, **k: [])
    calls = []

    def slow(session, dataset_id, **kwargs):
        calls.append(dataset_id)
        return {"columns": [], "rows": [], "row_count": 0, "ms": 0}

    monkeypatch.setattr(service, "preview_dataset", slow)
    replace_overrides({"dashboard_parallel_workers": 1})
    try:
        with SessionLocal() as session:
            out = service._execute_widgets(
                session, {"widgets": [_widget("a"), _widget("b")]},
                10, project_id=1)
        assert len(calls) == 2
        assert set(out) == {"a", "b"}
    finally:
        clear_overrides()
