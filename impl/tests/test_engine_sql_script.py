from odf.engine.sqlscript import split_sql, sql_driver_script


def test_split_sql_keeps_statements_without_trailing_semicolon():
    assert split_sql("SELECT 1; SELECT 2") == ["SELECT 1", "SELECT 2"]


def test_split_sql_ignores_semicolons_in_strings():
    sql = "INSERT INTO t VALUES ('a;b', \"c;d\"); SELECT 1"
    assert split_sql(sql) == [
        "INSERT INTO t VALUES ('a;b', \"c;d\")", "SELECT 1"]


def test_split_sql_ignores_semicolons_in_comments():
    sql = "-- a; comment\nSELECT 1;\n/* b; comment */ SELECT 2;"
    assert split_sql(sql) == [
        "-- a; comment\nSELECT 1", "/* b; comment */ SELECT 2"]


def test_split_sql_handles_escaped_quotes():
    sql = "SELECT 'it''s; fine'; SELECT \"a\"\"b;c\""
    assert split_sql(sql) == [
        "SELECT 'it''s; fine'", "SELECT \"a\"\"b;c\""]


def test_sql_driver_runs_each_statement():
    script = sql_driver_script(["SELECT 1", "CREATE TABLE t (id INT)"])
    assert "SparkSession.builder.getOrCreate()" in script
    assert "SELECT 1" in script
    assert "CREATE TABLE t (id INT)" in script
    assert "spark.sql(statement)" in script


def test_sql_driver_escapes_statement_text():
    script = sql_driver_script(["SELECT 'line\nbreak'"])
    assert "\\n" in script
