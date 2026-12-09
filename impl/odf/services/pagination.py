def envelope(items, total: int, page: int, page_size: int):
    return {"items": items, "total": int(total), "page": int(page),
            "page_size": int(page_size)}


def limits(page=1, page_size=50, max_size=200):
    try:
        page = max(1, int(page or 1))
    except (TypeError, ValueError):
        page = 1
    try:
        page_size = max(1, min(int(page_size or 50), max_size))
    except (TypeError, ValueError):
        page_size = 50
    return page, page_size


def page_query(query, page=1, page_size=50, max_size=200):
    page, page_size = limits(page, page_size, max_size)
    total = query.order_by(None).count()
    rows = query.offset((page - 1) * page_size).limit(page_size).all()
    return rows, total, page, page_size
