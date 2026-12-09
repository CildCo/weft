import re

from odf.apistudio.catalog import table_columns
from odf.connectors.registry import supports
from odf.models import Datasource
from odf.pipeline.schema import validate_dag


def _err(node_id, field, message):
    return {"node_id": node_id, "field": field, "message": message}


def validate_pipeline_content(session, content, project_id=0):
    errs = list(validate_dag(content))
    nodes = content.get("nodes") or []
    for node in nodes:
        if not isinstance(node, dict):
            continue
        if node.get("type") == "spark":
            config = node.get("config") or {}
            if not (config.get("image") or "").strip():
                errs.append(_err(node.get("id"), "image", "缺少镜像"))
            language = (config.get("language") or "").strip().lower()
            code = (config.get("code") or "").strip()
            if language and language not in ("sql", "python", "jar"):
                errs.append(_err(node.get("id"), "language",
                                 "不支持的作业类型"))
                continue
            if language in ("sql", "python"):
                if not code:
                    errs.append(_err(node.get("id"), "code", "缺少作业代码"))
                continue
            if code and not language:
                errs.append(_err(node.get("id"), "language",
                                 "请选择作业类型"))
                continue
            main = config.get("main_application_file") or ""
            if not main.startswith(("local://", "s3://", "s3a://")):
                errs.append(_err(node.get("id"), "main_application_file",
                                 "程序包必须使用 local:// 或 s3://"))
            continue
        if node.get("type") == "flink_sql":
            config = node.get("config") or {}
            if not (config.get("statement") or "").strip():
                errs.append(_err(node.get("id"), "statement",
                                 "缺少 SQL 语句"))
            continue
        if node.get("type") not in ("source", "sink"):
            continue
        nid = node.get("id")
        config = node.get("config") or {}
        ds_id = config.get("datasource_id")
        ds = session.get(Datasource, ds_id) if ds_id else None
        if not ds:
            errs.append(_err(nid, "datasource_id", "数据源不存在"))
            continue
        if project_id and ds.project_id != project_id:
            errs.append(_err(nid, "datasource_id", "数据源不属于当前项目"))
            continue
        if node.get("type") == "source" and not supports(ds.kind, "source"):
            errs.append(_err(nid, "datasource_id",
                             "source kind %s is not supported" % ds.kind))
            continue
        if node.get("type") == "sink" and not supports(ds.kind, "sink"):
            errs.append(_err(nid, "datasource_id",
                             "sink kind %s is not supported" % ds.kind))
            continue
        table = config.get("table")
        if not table:
            errs.append(_err(nid, "table", "缺少表名"))
            continue
        schema = table.split(".", 1)[0] if "." in table else ""
        if ds.kind == "trino" and not schema:
            from odf.trino.client import client_for_datasource
            schema = getattr(client_for_datasource(ds), "schema", "")
        match = re.match(r"^odf_p(\d+)$", schema, re.IGNORECASE)
        if project_id and match and int(match.group(1)) != int(project_id):
            errs.append(_err(nid, "table", "表属于其他项目"))
            continue
        if supports(ds.kind, "metadata") and not (
                node.get("type") == "sink" and config.get("create")):
            try:
                table_columns(session, ds, table)
            except ValueError as e:
                errs.append(_err(nid, "table", str(e)))
                continue
            if node.get("type") == "source" and not config.get("pk")                     and ds.kind != "airbyte":
                errs.append(_err(nid, "pk", "source 缺少主键"))
        if node.get("type") == "sink" and supports(ds.kind, "metadata") \
                and not config.get("pk") \
                and (config.get("mode") or "upsert") != "append":
            errs.append(_err(nid, "pk", "sink 缺少主键"))
    try:
        from odf.pipeline.schema_service import content_schemas
        content_schemas(session, content, project_id)
    except ValueError as e:
        errs.append(_err(None, "schema", str(e)))
    return errs
