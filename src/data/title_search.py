def title_matches(title: object, query: str) -> bool:
    """Match a title by literal, case-insensitive substring."""
    if not query:
        return True
    return isinstance(title, str) and query.casefold() in title.casefold()