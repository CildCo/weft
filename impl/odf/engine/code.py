"""Shared names for Spark jobs whose program is stored beside the job."""

from odf.engine.sqlscript import split_sql, sql_driver_script

VOLUME_NAME = "odf-code"
MOUNT_PATH = "/opt/odf/code"
FILE_NAME = "job.py"


def code_config_name(job_name: str) -> str:
    return ("odf-code-" + (job_name or "job"))[:253]


def program_script(language: str, code: str) -> str:
    if language == "sql":
        return sql_driver_script(split_sql(code))
    return code
