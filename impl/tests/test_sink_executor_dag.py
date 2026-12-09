from types import SimpleNamespace

import pyarrow as pa

from odf.pipeline.nodes.sink import SinkExecutor


def test_sink_executor_forwards_create_and_evolve(monkeypatch):
    captured = {}

    class FakeSink:
        def write(self, rows):
            captured["rows"] = rows

    monkeypatch.setattr("odf.pipeline.nodes.sink.sink_for",
                        lambda ds, dag: captured.update(dag) or FakeSink())
    ctx = SimpleNamespace(
        session=SimpleNamespace(get=lambda model, key: object()),
        preview=False,
    )
    SinkExecutor().run(
        [pa.table({"id": [1]})],
        {"datasource_id": 1, "table": "demo.events", "mode": "append",
         "pk": ["id"], "create": True, "evolve": True},
        ctx,
    )
    assert captured["create"] is True
    assert captured["evolve"] is True
