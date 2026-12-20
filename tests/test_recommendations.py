from app.recommendations import paginate_recommendations


def test_paginate_recommendations_preserves_order_across_all_pages():
    items = [{"movie_id": movie_id} for movie_id in range(1, 101)]

    first_page, page, total_pages = paginate_recommendations(items, 1)
    middle_page, _, _ = paginate_recommendations(items, 4)
    last_page, last_page_number, _ = paginate_recommendations(items, 7)
    all_page_items = []
    for page_number in range(1, total_pages + 1):
        page_items, _, _ = paginate_recommendations(items, page_number)
        all_page_items.extend(page_items)

    assert first_page == items[:15]
    assert middle_page == items[45:60]
    assert last_page == items[90:]
    assert all_page_items == items
    assert page == 1
    assert total_pages == last_page_number == 7


def test_paginate_recommendations_clamps_page_to_valid_range():
    items = [{"movie_id": movie_id} for movie_id in range(1, 18)]

    page_items, page, total_pages = paginate_recommendations(items, 99)

    assert page_items == items[15:]
    assert page == total_pages == 2
