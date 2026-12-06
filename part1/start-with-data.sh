#!/bin/bash
# Container entrypoint: download the dataset into the data volume on first start,
# then launch Jupyter. Later starts reuse the volume and skip the download.
set -euo pipefail

DATA_DIR=/home/jovyan/data
MARKER="$DATA_DIR/.download-complete"
EXPECTED_CSVS=40

if [ ! -f "$MARKER" ]; then
    echo "[setup] Dataset not found in volume - downloading (~1.6 GB, first start only)..."
    # clear leftovers from an interrupted earlier attempt
    find "$DATA_DIR" -mindepth 1 -delete
    cd /home/jovyan
    bash download.sh

    # "|| true": a missing folder/file must reach the error message below, not abort via set -e/pipefail
    n_csv=$( (find "$DATA_DIR/2023-citibike-tripdata" -name '2023??-citibike-tripdata_?.csv' 2>/dev/null || true) | wc -l)
    n_weather=$( (wc -l < "$DATA_DIR/nyc_weather_2023.csv") 2>/dev/null || echo 0)
    if [ "$n_csv" -ne "$EXPECTED_CSVS" ] || [ "$n_weather" -lt 8763 ]; then
        echo "[setup] ERROR: download incomplete ($n_csv/$EXPECTED_CSVS trip CSVs, $n_weather weather lines)." >&2
        echo "[setup] Restart the container to retry." >&2
        exit 1
    fi
    touch "$MARKER"
    echo "[setup] Dataset ready: $n_csv trip CSVs + weather data."
else
    echo "[setup] Dataset already present in volume - skipping download."
fi

echo "[setup] Starting Jupyter at http://localhost:8889"
exec start-notebook.py --IdentityProvider.token='' "$@"
