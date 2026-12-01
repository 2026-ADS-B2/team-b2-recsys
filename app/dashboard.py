
"""Streamlit dashboard for Sprint 2 dataset analysis (T5 and T6)."""

import json
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

QUALITY_PATH = Path("reports/quality.json")
SPLIT_PATH = Path("reports/split_sizes.json")
RATINGS_PATH = Path("data/processed/ratings.parquet")
MOVIES_PATH = Path("data/processed/movies.parquet")
SPLIT_FILES = {
    "Train": Path("data/processed/train.parquet"),
    "Validation": Path("data/processed/val.parquet"),
    "Test": Path("data/processed/test.parquet"),
}

st.set_page_config(
    page_title="MovieLens · Dataset Dashboard",
    page_icon="🎬",
    layout="wide",
)
st.title("MovieLens dataset")
st.caption("Dataset overview, rating trends and quality checks")

# -------------------------------------------------------------------
# Load reports and data
# -------------------------------------------------------------------

for path, message in [
    (QUALITY_PATH, "reports/quality.json was not found. Run the quality pipeline first."),
    (SPLIT_PATH, "reports/split_sizes.json was not found. Run the data split pipeline first."),
    (RATINGS_PATH, "Processed ratings data was not found."),
    (MOVIES_PATH, "Processed movies data was not found."),
]:
    if not path.exists():
        st.error(message)
        st.stop()

with QUALITY_PATH.open(encoding="utf-8") as file:
    quality = json.load(file)

with SPLIT_PATH.open(encoding="utf-8") as file:
    split_sizes = json.load(file)

ratings = pd.read_parquet(RATINGS_PATH)
movies = pd.read_parquet(MOVIES_PATH)

ratings["timestamp"] = pd.to_datetime(ratings["timestamp"], errors="coerce")
ratings = ratings.dropna(subset=["timestamp", "rating", "user_id", "movie_id"])
ratings["year_rated"] = ratings["timestamp"].dt.year

catalog_movies = movies["movie_id"].nunique()
rated_movies = ratings["movie_id"].nunique()
unrated_movies = max(catalog_movies - rated_movies, 0)
n_ratings = len(ratings)
n_users = ratings["user_id"].nunique()
possible_ratings = n_users * catalog_movies
sparsity = 1 - n_ratings / possible_ratings if possible_ratings else 0
mean_rating = ratings["rating"].mean()
first_date = ratings["timestamp"].min().date()
last_date = ratings["timestamp"].max().date()


# Static charts: no pan/zoom or selection interactions.
def bar_chart(
    data,
    x,
    y,
    *,
    x_title=None,
    y_title=None,
    sort=None,
    x_type="O",
    height=300,
):
    axis = alt.Axis(
        labelAngle=-35 if x_type == "O" else 0,
    )

    if x_type == "Q":
        axis = alt.Axis(
            labelAngle=0,
            format="d",
        )

    x_encoding = alt.X(
        f"{x}:{x_type}",
        title=x_title or x,
        sort=sort,
        axis=axis,
    )
    chart = (
        alt.Chart(data)
        .mark_bar()
        .encode(
            x=x_encoding,
            y=alt.Y(f"{y}:Q", title=y_title or y, scale=alt.Scale(zero=True)),
            tooltip=[
                alt.Tooltip(f"{x}:{x_type}", title=x_title or x),
                alt.Tooltip(f"{y}:Q", title=y_title or y, format=","),
            ],
        )
        .properties(height=height)
    )
    st.altair_chart(chart, use_container_width=True)


def line_chart(data, x, y, *, x_title=None, y_title=None, y_percent=False):
    y_axis = alt.Axis(format=".0%" if y_percent else ".2f")
    chart = (
        alt.Chart(data)
        .mark_line(point=True)
        .encode(
            x=alt.X(f"{x}:Q", title=x_title or x, axis=alt.Axis(format="d")),
            y=alt.Y(
                f"{y}:Q",
                title=y_title or y,
                axis=y_axis,
                scale=alt.Scale(domain=[0, 1]) if y_percent else alt.Scale(zero=False),
            ),
            tooltip=[
                alt.Tooltip(f"{x}:Q", title=x_title or x, format="d"),
                alt.Tooltip(
                    f"{y}:Q",
                    title=y_title or y,
                    format=".1%" if y_percent else ".2f",
                ),
            ],
        )
        .properties(height=300)
    )
    st.altair_chart(chart, use_container_width=True)


# -------------------------------------------------------------------
# Dataset overview - T5
# -------------------------------------------------------------------

st.header("Dataset overview")

col1, col2, col3, col4 = st.columns(4)
col1.metric("Ratings", f"{n_ratings:,}")
col2.metric("Users", f"{n_users:,}")
col3.metric("Movies in catalog", f"{catalog_movies:,}")
col4.metric("Mean rating", f"{mean_rating:.2f} / 5")

col5, col6, col7 = st.columns(3)
col5.metric("Sparsity", f"{sparsity:.2%}")
col6.metric("Movies with ratings", f"{rated_movies:,}")
col7.metric("Movies without ratings", f"{unrated_movies:,}")

st.caption(f"Rating date range: {first_date} – {last_date}")


# -------------------------------------------------------------------
# Train, validation and test sizes - T5 / T6
# -------------------------------------------------------------------

st.subheader("Dataset split")

split_names = {"train": "Train", "val": "Validation", "test": "Test"}
split_rows = []
for key, label in split_names.items():
    split = split_sizes.get(key, {})
    split_rows.append(
        {
            "Split": label,
            "Ratings": split.get("rows", 0),
            "Share": split.get("share", 0),
            "Users": split.get("users", 0),
            "Movies": split.get("movies", 0),
        }
    )

split_table = pd.DataFrame(split_rows)
st.dataframe(
    split_table.style.format({"Share": "{:.2%}"}),
    use_container_width=True,
    hide_index=True,
)
bar_chart(
    split_table,
    "Split",
    "Ratings",
    x_title="Dataset split",
    y_title="Number of ratings",
    sort=["Train", "Validation", "Test"],
)

st.write("**Rating distribution by split**")
split_distribution_rows = []
split_mean_rows = []
split_files_available = all(path.exists() for path in SPLIT_FILES.values())
if split_files_available:
    for split_label, split_path in SPLIT_FILES.items():
        split_ratings = pd.read_parquet(split_path)
        split_counts = split_ratings["rating"].value_counts().sort_index()
        split_share = split_counts / split_counts.sum()
        split_mean_rows.append(
            {
                "Split": split_label,
                "Ratings": len(split_ratings),
                "Mean rating": split_ratings["rating"].mean(),
            }
        )
        for rating_value, share in split_share.items():
            split_distribution_rows.append(
                {"Split": split_label, "Rating": rating_value, "Share": share}
            )

    split_distribution = pd.DataFrame(split_distribution_rows)
    split_chart = (
        alt.Chart(split_distribution)
        .mark_bar()
        .encode(
            x=alt.X(
                "Rating:O",
                title="Rating",
                sort=sorted(split_distribution["Rating"].unique()),
            ),
            xOffset=alt.XOffset("Split:N"),
            y=alt.Y(
                "Share:Q",
                title="Share of ratings",
                axis=alt.Axis(format=".0%"),
                scale=alt.Scale(zero=True),
            ),
            color=alt.Color("Split:N", title="Dataset split"),
            tooltip=[
                alt.Tooltip("Split:N"),
                alt.Tooltip("Rating:O"),
                alt.Tooltip("Share:Q", format=".1%"),
            ],
        )
        .properties(height=320)
    )
    st.altair_chart(split_chart, use_container_width=True)
    split_mean_table = pd.DataFrame(split_mean_rows)
    st.dataframe(
        split_mean_table.style.format({"Mean rating": "{:.2f}"}),
        use_container_width=True,
        hide_index=True,
    )
else:
    st.info("Train, validation or test parquet files are missing; split comparison is unavailable.")

# -------------------------------------------------------------------
# Yearly rating trends - T5
# -------------------------------------------------------------------

st.subheader("Rating trends by year")
yearly = (
    ratings.groupby("year_rated")
    .agg(rating_count=("rating", "size"), mean_rating=("rating", "mean"))
    .reset_index()
    .sort_values("year_rated")
)

trend_col1, trend_col2 = st.columns(2)
with trend_col1:
    st.write("**Number of ratings**")
    bar_chart(
        yearly,
        "year_rated",
        "rating_count",
        x_title="Year",
        y_title="Number of ratings",
        x_type="Q",
    )

with trend_col2:
    st.write("**Mean rating**")
    line_chart(
        yearly,
        "year_rated",
        "mean_rating",
        x_title="Year",
        y_title="Mean rating (0.5–5)",
    )


# -------------------------------------------------------------------
# Movie popularity - T5
# -------------------------------------------------------------------

st.subheader("Most-rated movies")

movie_rating_stats = (
    ratings.groupby("movie_id")
    .agg(rating_count=("rating", "size"), mean_rating=("rating", "mean"))
    .reset_index()
)

movie_stats = movies[["movie_id", "title"]].merge(
    movie_rating_stats,
    on="movie_id",
    how="left",
)

movie_stats["rating_count"] = (
    movie_stats["rating_count"].fillna(0).astype(int)
)

movie_stats = movie_stats.sort_values(
    ["rating_count", "title"], ascending=[False, True]
).reset_index(drop=True)

movie_limit = st.selectbox(
    "Number of movies to display",
    options=[5, 10, 20, 50, 100, "All movies"],
    index=1,
)
if movie_limit == "All movies":
    selected_movies = movie_stats
else:
    selected_movies = movie_stats.head(int(movie_limit))

movie_table = selected_movies[
    ["title", "movie_id", "rating_count", "mean_rating"]
].rename(
    columns={
        "title": "Title",
        "movie_id": "Movie ID",
        "rating_count": "Rating count",
        "mean_rating": "Mean rating",
    }
)
st.dataframe(
    movie_table.style.format(
    {"Mean rating": lambda value: f"{value:.2f}" if pd.notna(value) else "—"}),
    use_container_width=True,
    hide_index=True,
)

st.write("Rating counts for the 20 most-rated movies")
popularity_plot = movie_stats.head(20).rename(
    columns={"title": "Movie", "rating_count": "Ratings", "mean_rating": "Mean rating"}
)
popularity_chart = (
    alt.Chart(popularity_plot)
    .mark_bar()
    .encode(
        x=alt.X("Ratings:Q", title="Number of ratings", scale=alt.Scale(zero=True)),
        y=alt.Y("Movie:N", title=None, sort="-x"),
        tooltip=["Movie:N", "Ratings:Q", alt.Tooltip("Mean rating:Q", format=".2f")],
    )
    .properties(height=500)
)
st.altair_chart(popularity_chart, use_container_width=True)


# -------------------------------------------------------------------
# Rating distributions - T6
# -------------------------------------------------------------------

st.header("Rating distributions")

split_choice = st.selectbox(
    "Rating data",
    options=["All ratings", "Train", "Validation", "Test"],
    index=0,
)
if split_choice == "All ratings":
    selected_ratings = ratings
else:
    split_path = SPLIT_FILES[split_choice]
    if split_path.exists():
        selected_ratings = pd.read_parquet(split_path)
    else:
        st.warning(f"{split_path.as_posix()} was not found. Showing all ratings.")
        selected_ratings = ratings

rating_counts = selected_ratings["rating"].value_counts().sort_index()
rating_shares = rating_counts / rating_counts.sum()
rating_distribution = pd.DataFrame(
    {"Rating count": rating_counts, "Rating share": rating_shares}
)
rating_distribution.index.name = "Rating"

st.write("**Rating counts and shares (exact rating)**")
st.dataframe(
    rating_distribution.style.format({"Rating share": "{:.2%}"}),
    use_container_width=True,
)

rating_plot = rating_counts.rename_axis("Rating").reset_index(name="Rating count")
bar_chart(
    rating_plot,
    "Rating",
    "Rating count",
    x_title="Rating",
    y_title="Number of ratings",
    sort=rating_plot["Rating"].tolist(),
    x_type="O",
)

# Cumulative distribution: count and share at or below each rating value.
cumulative_counts = rating_counts.cumsum()
cumulative_shares = cumulative_counts / cumulative_counts.iloc[-1]
cumulative_distribution = pd.DataFrame(
    {
        "Rating threshold": [f"≤ {rating:.1f}" for rating in rating_counts.index],
        "Rating count": cumulative_counts.values,
        "Rating share": cumulative_shares.values,
    }
)
st.write("**Cumulative rating distribution**")
st.caption("Each row includes ratings equal to or below the displayed threshold.")
st.dataframe(
    cumulative_distribution.style.format({"Rating share": "{:.2%}"}),
    use_container_width=True,
    hide_index=True,
)
cumulative_plot = cumulative_distribution.rename(
    columns={"Rating threshold": "Threshold", "Rating share": "Cumulative share"}
)
cumulative_chart = (
    alt.Chart(cumulative_plot)
    .mark_line(point=True)
    .encode(
        x=alt.X("Threshold:N", title="Rating threshold", sort=cumulative_plot["Threshold"].tolist()),
        y=alt.Y(
            "Cumulative share:Q",
            title="Cumulative share of ratings",
            axis=alt.Axis(format=".0%"),
            scale=alt.Scale(domain=[0, 1]),
        ),
        tooltip=[
            alt.Tooltip("Threshold:N"),
            alt.Tooltip("Rating count:Q", format=","),
            alt.Tooltip("Cumulative share:Q", format=".1%"),
        ],
    )
    .properties(height=300)
)
st.altair_chart(cumulative_chart, use_container_width=True)


# -------------------------------------------------------------------
# User rating-count groups - T6
# -------------------------------------------------------------------

st.subheader("User activity")

user_rating_counts = ratings.groupby("user_id").size()
user_group_labels = ["1–5", "6–20", "21–50", "51–100", "101–200", "201+"]
user_groups = pd.cut(
    user_rating_counts,
    bins=[0, 5, 20, 50, 100, 200, float("inf")],
    labels=user_group_labels,
    include_lowest=True,
)
user_group_counts = user_groups.value_counts(sort=False).reindex(
    user_group_labels, fill_value=0
)
user_group_plot = user_group_counts.rename_axis("Rating-count group").reset_index(name="Users")
st.write("Number of users by rating-count group (full dataset)")
bar_chart(
    user_group_plot,
    "Rating-count group",
    "Users",
    x_title="Ratings per user",
    y_title="Number of users",
    sort=user_group_labels,
)


# -------------------------------------------------------------------
# Cumulative rating share by movie share - T6
# -------------------------------------------------------------------

st.subheader("Movie popularity and long tail")

movie_counts = (
    movies[["movie_id"]]
    .merge(
        ratings.groupby("movie_id").size().rename("rating_count"),
        on="movie_id",
        how="left",
    )
)

movie_counts["rating_count"] = movie_counts["rating_count"].fillna(0)

movie_counts = movie_counts.sort_values(
    "rating_count", ascending=False
)["rating_count"].reset_index(drop=True)

cumulative_rating_share = movie_counts.cumsum() / movie_counts.sum()
cumulative_movie_share = pd.Series(
    range(1, len(movie_counts) + 1)
) / len(movie_counts)

long_tail_plot = pd.DataFrame(
    {
        "movie_share": cumulative_movie_share.values,
        "rating_share": cumulative_rating_share.values,
    }
)
long_tail_chart = (
    alt.Chart(long_tail_plot)
    .mark_line()
    .encode(
        x=alt.X(
            "movie_share:Q",
            title="Cumulative share of movies",
            axis=alt.Axis(format=".0%"),
            scale=alt.Scale(domain=[0, 1]),
        ),
        y=alt.Y(
            "rating_share:Q",
            title="Cumulative share of ratings",
            axis=alt.Axis(format=".0%"),
            scale=alt.Scale(domain=[0, 1]),
        ),
        tooltip=[
            alt.Tooltip("movie_share:Q", title="Movies", format=".1%"),
            alt.Tooltip("rating_share:Q", title="Ratings", format=".1%"),
        ],
    )
    .properties(height=320)
)
st.altair_chart(long_tail_chart, use_container_width=True)

top_ten_percent_count = max(1, int(len(movie_counts) * 0.10))
top_ten_percent_rating_share = movie_counts.head(top_ten_percent_count).sum() / movie_counts.sum()
st.metric(
    "Ratings covered by the top 10% of catalog movies",
    f"{top_ten_percent_rating_share:.1%}",
)
st.caption(
    "Movies are ordered from most-rated to least-rated. "
    "The x-axis is the cumulative share of all catalog movies; the y-axis is the "
    "cumulative share of ratings. Movies without ratings are included at the end. "
    "For example, a point at 20% and 80% means the top 20% of catalog movies "
    "account for 80% of ratings."
)


# -------------------------------------------------------------------
# Genre rating counts and mean ratings - T6
# -------------------------------------------------------------------

st.subheader("Ratings by genre")
genre_movies = movies[["movie_id", "genres"]].copy()


def parse_genres(value):
    """Return genres as a list, supporting list and pipe-separated formats."""
    if isinstance(value, str):
        return value.split("|")
    if hasattr(value, "tolist"):
        value = value.tolist()
    if isinstance(value, (list, tuple, set)):
        return list(value)
    return []


genre_movies["genres"] = genre_movies["genres"].apply(parse_genres)
genre_movies = genre_movies.explode("genres")
genre_movies = genre_movies[
    genre_movies["genres"].notna()
    & (genre_movies["genres"] != "")
    & (genre_movies["genres"] != "(no genres listed)")
]
ratings_with_genres = ratings.merge(genre_movies, on="movie_id", how="inner")
genre_stats = (
    ratings_with_genres.groupby("genres")
    .agg(rating_count=("rating", "size"), mean_rating=("rating", "mean"))
    .sort_values("rating_count", ascending=False)
)
genre_stats.index.name = "Genre"

genre_table = genre_stats.rename(
    columns={"rating_count": "Rating count", "mean_rating": "Mean rating"}
)
st.dataframe(
    genre_table.style.format({"Mean rating": "{:.2f}"}),
    use_container_width=True,
)

st.write("Rating counts by genre")
genre_plot = genre_stats.reset_index().rename(
    columns={"genres": "Genre", "rating_count": "Rating count"}
)
bar_chart(
    genre_plot,
    "Genre",
    "Rating count",
    x_title="Genre",
    y_title="Number of ratings",
    sort="-y",
)


# -------------------------------------------------------------------
# Distribution of movie rating counts - additional T5 insight
# -------------------------------------------------------------------

st.subheader("Distribution of movie rating counts")
movie_group_labels = ["0", "1", "2–5", "6–10", "11–25", "26–50", "51–100", "101+"]

movie_group_counts = pd.Series(
    [
        int((movie_counts == 0).sum()),
        int((movie_counts == 1).sum()),
        int(movie_counts.between(2, 5).sum()),
        int(movie_counts.between(6, 10).sum()),
        int(movie_counts.between(11, 25).sum()),
        int(movie_counts.between(26, 50).sum()),
        int(movie_counts.between(51, 100).sum()),
        int((movie_counts >= 101).sum()),
    ],
    index=movie_group_labels,
)

movie_group_plot = movie_group_counts.rename_axis("Rating-count group").reset_index(name="Movies")
st.write("Number of movies by rating-count group (including unrated movies)")
bar_chart(
    movie_group_plot,
    "Rating-count group",
    "Movies",
    x_title="Ratings per movie",
    y_title="Number of movies",
    sort=movie_group_labels,
)


# -------------------------------------------------------------------
# Data quality checks - T6
# -------------------------------------------------------------------

st.header("Data validation")
checks = quality.get("checks", {})
summary = quality.get("summary", {})

summary_col1, summary_col2, summary_col3 = st.columns(3)
summary_col1.metric("Checks", summary.get("total", len(checks)))
summary_col2.metric("Passed", summary.get("passed", 0))
summary_col3.metric("Failed", summary.get("failed", 0))

if summary.get("all_passed", False):
    st.success("All data quality checks passed.")
else:
    st.warning("Some data quality checks failed.")

for check_name, check_result in checks.items():
    passed = check_result.get("passed", False)
    details = check_result.get("details", {})
    status = "Passed" if passed else "Failed"
    with st.expander(f"{status}: {check_name}"):
        st.write("**Result:**", status)
        st.json(details)
        if not passed:
            st.error("This check failed. See the details above.")

failed_checks = summary.get("failed_checks", [])
if failed_checks:
    st.subheader("Failed checks")
    st.write(f"{len(failed_checks)} checks failed:")
    for check_name in failed_checks:
        st.write(f"- {check_name}")
else:
    st.info("No failed checks were reported.")

with st.expander("View full quality report"):
    st.json(quality)
