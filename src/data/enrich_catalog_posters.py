import time
import tomllib
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

CATALOG_PATH = Path("data/processed/catalog.parquet")
POSTERS_PATH = Path("data/processed/movie_posters.parquet")
SECRETS_PATH = Path(".streamlit/secrets.toml")
PLACEHOLDER_IMAGE = "https://placehold.co/300x450?text=No+poster"
TMDB_API_URL = "https://api.themoviedb.org/3"


def save_posters(catalog: pd.DataFrame, poster_urls: dict[int, str]) -> None:
    rows = [
        {"movie_id": movie_id, "image_url": poster_urls[movie_id]}
        for movie_id in catalog["movie_id"]
        if movie_id in poster_urls
    ]
    POSTERS_PATH.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=["movie_id", "image_url"]).to_parquet(
        POSTERS_PATH,
        index=False,
    )


def main() -> None:
    catalog = pd.read_parquet(CATALOG_PATH)
    if POSTERS_PATH.exists():
        existing_posters = pd.read_parquet(POSTERS_PATH)
        poster_urls = dict(
            zip(existing_posters["movie_id"], existing_posters["image_url"])
        )
    else:
        poster_urls = {}

    for movie_id, image_url in catalog[
        ["movie_id", "image_url"]
    ].itertuples(index=False, name=None):
        if (
            movie_id not in poster_urls
            and isinstance(image_url, str)
            and image_url != PLACEHOLDER_IMAGE
        ):
            poster_urls[movie_id] = image_url

    rows_to_check = catalog[~catalog["movie_id"].isin(poster_urls)]
    rows_to_check = rows_to_check[
        rows_to_check["tmdb_url"].map(lambda value: isinstance(value, str) and bool(value))
    ]

    if rows_to_check.empty:
        save_posters(catalog, poster_urls)
        poster_count = sum(url != PLACEHOLDER_IMAGE for url in poster_urls.values())
        print(
            f"Done. Saved poster metadata for {len(poster_urls)} movies "
            f"({poster_count} posters)."
        )
        return

    with SECRETS_PATH.open("rb") as secrets_file:
        token = tomllib.load(secrets_file)["TMDB_READ_ACCESS_TOKEN"]

    session = requests.Session()
    session.headers.update(
        {
            "Authorization": f"Bearer {token}",
            "accept": "application/json",
        }
    )

    retry = Retry(
        total=5,
        backoff_factor=1,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods={"GET"},
        respect_retry_after_header=True,
    )
    session.mount("https://", HTTPAdapter(max_retries=retry))

    config_response = session.get(f"{TMDB_API_URL}/configuration", timeout=20)
    config_response.raise_for_status()
    image_config = config_response.json()["images"]
    image_base_url = image_config["secure_base_url"]
    poster_size = "w500" if "w500" in image_config["poster_sizes"] else "original"

    try:
        for number, movie in enumerate(rows_to_check.itertuples(index=False), start=1):
            tmdb_id = urlparse(movie.tmdb_url).path.rstrip("/").rsplit("/", 1)[-1]
            response = session.get(
                f"{TMDB_API_URL}/movie/{tmdb_id}",
                params={"language": "en-US"},
                timeout=20,
            )

            poster_url = PLACEHOLDER_IMAGE
            if response.status_code != 404:
                response.raise_for_status()
                poster_path = response.json().get("poster_path")
                if poster_path:
                    poster_url = f"{image_base_url}{poster_size}{poster_path}"

            poster_urls[movie.movie_id] = poster_url
            time.sleep(0.1)

            if number % 100 == 0:
                save_posters(catalog, poster_urls)
                print(f"Checked {number} of {len(rows_to_check)} movies")
    finally:
        save_posters(catalog, poster_urls)

    poster_count = sum(url != PLACEHOLDER_IMAGE for url in poster_urls.values())
    print(f"Done. Saved poster metadata for {len(poster_urls)} movies ({poster_count} posters).")


if __name__ == "__main__":
    main()