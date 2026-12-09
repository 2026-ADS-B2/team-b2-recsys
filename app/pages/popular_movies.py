import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.ratings_state import load_viewer_ratings, record_rating
from src.data.catalog import load_catalog


@st.cache_data
def get_catalog():
    return load_catalog()


catalog = get_catalog()

# S3 T5: account ratings come from the database, guest ratings from the session.
load_viewer_ratings()
known_movie_ids = set(catalog["movie_id"])

st.title("Popular movies")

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
                    record_rating(movie_id, rating + 1, known_movie_ids)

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
