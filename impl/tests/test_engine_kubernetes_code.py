import json

import httpx
import pytest

from odf.engine import JobSpec, KubernetesEngine


def _engine(handler, namespace="data"):
    client = httpx.Client(
        base_url="https://k8s.example", transport=httpx.MockTransport(handler))
    return KubernetesEngine(
        base_url="https://k8s.example", token="test-token",
        namespace=namespace, client=client)


def _spec(**overrides):
    values = dict(
        name="demo-spark",
        engine="spark",
        image="apache/spark:3.5.1",
        main_application_file="",
        spark_version="3.5.1",
        service_account="spark-operator-spark",
        driver_cores=1,
        driver_memory="1g",
        executor_cores=1,
        executor_instances=1,
        executor_memory="1g",
    )
    values.update(overrides)
    return JobSpec(**values)


def test_sql_code_creates_a_configmap_and_mounts_it():
    calls = []

    def handler(request):
        calls.append((request.method, request.url.path,
                      json.loads(request.content)))
        if request.url.path.endswith("/configmaps"):
            return httpx.Response(201, json={"metadata": {"name": "cfg"}})
        return httpx.Response(201, json={"metadata": {"name": "demo-spark"}})

    _engine(handler).submit(_spec(
        language="sql", code="SELECT 1; INSERT INTO t VALUES (1)"))

    assert calls[0][0] == "POST"
    assert calls[0][1] == "/api/v1/namespaces/data/configmaps"
    config = calls[0][2]
    assert config["metadata"]["name"] == "odf-code-demo-spark"
    assert "SparkSession" in config["data"]["job.py"]
    assert "SELECT 1" in config["data"]["job.py"]

    body = calls[1][2]["spec"]
    assert body["type"] == "Python"
    assert body["mainApplicationFile"] == "local:///opt/odf/code/job.py"
    assert {"name": "odf-code",
            "configMap": {"name": "odf-code-demo-spark"}} in body["volumes"]
    mount = {"name": "odf-code", "mountPath": "/opt/odf/code",
             "readOnly": True}
    assert mount in body["driver"]["volumeMounts"]
    assert mount in body["executor"]["volumeMounts"]


def test_python_code_is_mounted_unchanged():
    calls = []

    def handler(request):
        calls.append((request.method, request.url.path,
                      json.loads(request.content)))
        return httpx.Response(201, json={"metadata": {"name": "ok"}})

    _engine(handler).submit(_spec(
        language="python", code="print('hello')\n"))

    assert calls[0][1] == "/api/v1/namespaces/data/configmaps"
    assert calls[0][2]["data"]["job.py"] == "print('hello')\n"


def test_existing_configmap_is_replaced():
    calls = []

    def handler(request):
        calls.append((request.method, request.url.path))
        if request.method == "POST" and request.url.path.endswith("configmaps"):
            if sum(1 for call in calls if call[0] == "POST") == 1:
                return httpx.Response(409, json={"reason": "AlreadyExists"})
            return httpx.Response(201, json={"metadata": {"name": "cfg"}})
        if request.method == "DELETE":
            return httpx.Response(200, json={"status": "Success"})
        return httpx.Response(201, json={"metadata": {"name": "demo-spark"}})

    _engine(handler).submit(_spec(language="sql", code="SELECT 1"))

    assert calls[0] == ("POST", "/api/v1/namespaces/data/configmaps")
    assert calls[1] == (
        "DELETE", "/api/v1/namespaces/data/configmaps/odf-code-demo-spark")
    assert calls[2] == ("POST", "/api/v1/namespaces/data/configmaps")
    assert calls[3][0] == "POST"
    assert calls[3][1].endswith("/sparkapplications")


def test_jar_spec_uses_main_class_without_a_configmap():
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(201, json={"metadata": {"name": "demo-spark"}})

    _engine(handler).submit(_spec(
        language="jar",
        main_application_file="s3://bucket/app.jar",
        main_class="com.acme.Main"))

    assert len(calls) == 1
    spec = json.loads(calls[0].content)["spec"]
    assert spec["mainApplicationFile"] == "s3://bucket/app.jar"
    assert spec["mainClass"] == "com.acme.Main"
    assert "type" not in spec
    assert "volumes" not in spec


def test_delete_code_config_tolerates_missing_configmap():
    calls = []

    def handler(request):
        calls.append((request.method, request.url.path))
        return httpx.Response(404, json={"reason": "NotFound"})

    _engine(handler).delete_code_config("demo-spark")

    assert calls == [(
        "DELETE",
        "/api/v1/namespaces/data/configmaps/odf-code-demo-spark")]


def test_code_volume_is_added_to_existing_mounts():
    seen = {}

    def handler(request):
        if request.url.path.endswith("/configmaps"):
            return httpx.Response(201, json={"metadata": {"name": "cfg"}})
        seen["body"] = json.loads(request.content)
        return httpx.Response(201, json={"metadata": {"name": "demo-spark"}})

    volume = {"name": "jars", "hostPath": {"path": "/opt/jars"}}
    mount = {"name": "jars", "mountPath": "/opt/jars", "readOnly": True}
    _engine(handler).submit(_spec(
        language="sql", code="SELECT 1",
        volumes=[volume], volume_mounts=[mount]))

    spec = seen["body"]["spec"]
    assert [v["name"] for v in spec["volumes"]] == ["jars", "odf-code"]
    assert [m["name"] for m in spec["driver"]["volumeMounts"]] == [
        "jars", "odf-code"]
    assert [m["name"] for m in spec["executor"]["volumeMounts"]] == [
        "jars", "odf-code"]
