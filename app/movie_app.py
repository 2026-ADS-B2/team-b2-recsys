import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.auth import require_viewer
from app.ratings_state import load_viewer_ratings, record_rating
from app.recommendations import (
    N_RECOMMENDATIONS,
    RecommendationError,
    fetch_recommendations,
    popular_fallback,
)
from src.data.catalog import load_catalog
from src.storage.database import init_db

st.set_page_config(page_title="Movie Recommender", layout="wide")


@st.cache_resource
def setup_database():
    """Create the user/rating database once per app process (S3 T1)."""
    return init_db()


setup_database()

# S3 T3: show the log in / register screen until the viewer has logged in.
# `viewer` is {"type": "account", "user_id", "username"}.
viewer = require_viewer()


@st.cache_data
def get_catalog():
    return load_catalog()


catalog = get_catalog()

# S3 T5: an account's saved ratings are loaded from the database; a guest starts empty.
load_viewer_ratings(viewer)
known_movie_ids = set(catalog["movie_id"])

# App title
st.title("Movie Recommender 🎬")
st.write("Find your next watch!")


# Filled at the end of the script, once this run's ratings are known
recommendations_area = st.container()

st.subheader("Browse movies")

search_query = st.text_input("Search by title")

available_genres = sorted(
    {
        genre
        for movie_genres in catalog["genres"]
        for genre in movie_genres
    }
)

selected_genres = st.multiselect("Filter by genre", available_genres)

filtered_catalog = catalog

if search_query:
    filtered_catalog = filtered_catalog[
        filtered_catalog["title"].str.contains(
            search_query,
            case=False,
            na=False,
            regex=False,
        )
    ]

if selected_genres:
    filtered_catalog = filtered_catalog[
        filtered_catalog["genres"].apply(
            lambda movie_genres: any(
                genre in movie_genres for genre in selected_genres
            )
        )
    ]

st.caption(f"{len(filtered_catalog):,} movies match")

page_size = 15

if "movie_page" not in st.session_state:
    st.session_state.movie_page = 1

current_filters = (search_query, tuple(sorted(selected_genres)))
if st.session_state.get("movie_filters") != current_filters:
    st.session_state.movie_filters = current_filters
    st.session_state.movie_page = 1

total_pages = max(
    1,
    (len(filtered_catalog) + page_size - 1) // page_size,
)
st.session_state.movie_page = min(st.session_state.movie_page, total_pages)


page_start = (st.session_state.movie_page - 1) * page_size
page_movies = filtered_catalog.iloc[page_start : page_start + page_size]

if page_movies.empty:
    st.info("No movies match your search and genre filters. Try changing or clearing them.")
else:
    for row_start in range(0, len(page_movies), 5):
        card_columns = st.columns(5)
        movie_rows = page_movies.iloc[row_start : row_start + 5].iterrows()

        for column, (_, movie) in zip(card_columns, movie_rows):
            with column.container(border=True):
                st.image(movie["image_url"], width='stretch')
                st.markdown(f"**{movie['title']}**")

                if movie["n_ratings"] > 0:
                    st.write(f"Average rating: {movie['mean_rating']:.2f} / 5")
                else:
                    st.write("No ratings yet")

                movie_id = int(movie["movie_id"])
                rating_key = f"rating_{movie_id}"

                if (
                    movie_id in st.session_state.movie_ratings
                    and rating_key not in st.session_state
                ):
                    st.session_state[rating_key] = (
                        st.session_state.movie_ratings[movie_id] - 1
                    )

                rating = st.feedback("stars", key=rating_key)

                if rating is not None:
                    record_rating(movie_id, rating + 1, known_movie_ids, viewer)

                imdb_url = movie["imdb_url"]
                if isinstance(imdb_url, str) and imdb_url:
                    st.link_button("View on IMDb", imdb_url)

ratings_payload = [
    {"movie_id": movie_id, "rating": rating}
    for movie_id, rating in sorted(st.session_state.movie_ratings.items())
]

_, previous_col, page_col, next_col, _ = st.columns([5, 1, 2, 1, 5])

if previous_col.button(
    "Previous",
    disabled=st.session_state.movie_page == 1,
):
    st.session_state.movie_page -= 1
    st.rerun()

page_col.write(f"Page {st.session_state.movie_page} of {total_pages}")

if next_col.button(
    "Next",
    disabled=st.session_state.movie_page == total_pages,
):
    st.session_state.movie_page += 1
    st.rerun()


# Recommendations
ratings_count = len(ratings_payload)

with st.sidebar:
    st.header("Your recommendations")
    st.write(f"Movies rated: **{ratings_count}**")
    if ratings_count == 0:
        st.caption("Rate at least one movie with the stars to get recommendations.")
    recommend_clicked = st.button(
        "Recommend",
        type="primary",
        disabled=ratings_count == 0,
        width="stretch",
    )

if recommend_clicked and ratings_payload:
    try:
        with st.spinner("Finding movies you might like..."):
            items = fetch_recommendations(ratings_payload, n=N_RECOMMENDATIONS)
        st.session_state.recommendations = {"items": items, "fallback": False}
    except RecommendationError:
        items = popular_fallback(
            catalog, [rating["movie_id"] for rating in ratings_payload], n=N_RECOMMENDATIONS
        )
        st.session_state.recommendations = {"items": items, "fallback": True}

result = st.session_state.get("recommendations")

if result:
    catalog_by_id = catalog.set_index("movie_id")

    with recommendations_area:
        if result["fallback"]:
            st.warning(
                "The recommendation service is currently unavailable, so these are not "
                "personalised. Here are some popular movies you have not rated yet."
            )
            st.subheader("Popular now")
        else:
            st.subheader("Recommended for you")

        for row_start in range(0, len(result["items"]), 5):
            card_columns = st.columns(5)
            for column, item in zip(card_columns, result["items"][row_start : row_start + 5]):
                with column.container(border=True):
                    movie_id = item["movie_id"]
                    if movie_id in catalog_by_id.index:
                        st.image(catalog_by_id.at[movie_id, "image_url"], width="stretch")
                    st.markdown(f"**{item['title']}**")
                    if item.get("source") == "popular":
                        st.caption("Popular pick")
                    elif "score" in item:
                        st.caption(f"Match score: {item['score']:.2f}")
        st.divider()