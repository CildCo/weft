from odf.services.templates import list_templates


def test_templates_expose_category_and_tags():
    items = list_templates()
    assert items
    for item in items:
        assert item["category"]
        assert isinstance(item["tags"], list)
        assert item["tags"]


def test_templates_filter_by_type_keeps_metadata():
    items = list_templates("dashboard")
    assert items
    assert all(item["type"] == "dashboard" for item in items)
    assert all(item["category"] == "dashboard" for item in items)


def test_apply_dashboard_template_creates_asset():
    from odf.db import SessionLocal
    from odf.services.templates import apply_template

    with SessionLocal() as s:
        result = apply_template(s, 1, "dashboard-start",
                                {"name": "Market test"}, "admin")
        assert result["type"] == "dashboard"
        s.rollback()
