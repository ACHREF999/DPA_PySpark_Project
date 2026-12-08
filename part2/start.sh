#!/bin/bash

set -uo pipefail

DATA=/home/jovyan/work/data
PART1="$DATA/part1"
WEATHER="$DATA/weather"
mkdir -p "$PART1" "$WEATHER"


KAGGLE_URL="https://www.kaggle.com/api/v1/datasets/download/achref999/citibike2023-clean-consistent-df"
CLEAN="$PART1/citi-bike-clean_consistent_df.parquet"
MARKER="$PART1/.download-complete"

if [ ! -f "$MARKER" ]; then
    echo "[setup] Downloading Part 1 cleaned trips from Kaggle (~1.4 GB, first start only)..."
    rm -rf "$CLEAN" "$PART1/clean.zip"
    if curl -fsSL --retry 3 -o "$PART1/clean.zip" "$KAGGLE_URL" \
       && unzip -q "$PART1/clean.zip" -d "$PART1" \
       && ls "$CLEAN"/part-*.parquet > /dev/null 2>&1; then
        touch "$MARKER"
        echo "[setup] Part 1 trips ready: $(ls "$CLEAN"/part-*.parquet | wc -l) parquet files."
    else
        echo "[setup] WARNING: Part 1 download failed (restart the container to retry)." >&2
    fi
    rm -f "$PART1/clean.zip"
else
    echo "[setup] Part 1 trips already present - skipping download."
fi


HOURLY="temperature_2m,relative_humidity_2m,weather_code,apparent_temperature,precipitation,rain,snowfall,wind_speed_10m"
download_weather() {   
    if [ ! -s "$1" ]; then
        echo "[setup] Downloading weather $2 -> $3..."
        curl -fsSL --retry 3 -o "$1" "https://archive-api.open-meteo.com/v1/archive?latitude=40.7143&longitude=-74.006&start_date=$2&end_date=$3&hourly=$HOURLY&timezone=America%2FNew_York&format=csv" \
            || { rm -f "$1"; echo "[setup] WARNING: weather download failed." >&2; }
    fi
}
download_weather "$WEATHER/nyc_weather_2023.csv" 2023-01-01 2023-12-31
download_weather "$WEATHER/nyc_weather_2024-01.csv" 2024-01-01 2024-01-31

echo "[setup] Starting Jupyter at http://localhost:8888"
exec start-notebook.py --IdentityProvider.token='' --ServerApp.root_dir=/home/jovyan/work "$@"
