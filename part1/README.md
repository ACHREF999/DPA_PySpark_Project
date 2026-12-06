## Usage
Checkout this repository and run, in this directory (`part1/`):
```
docker compose up --build
```

That single command:
1. builds the image (pinned to `quay.io/jupyter/pyspark-notebook:spark-4.2.1`),
2. downloads the Citi Bike 2023 trip data and the NYC weather data **inside the container**
   into the `citibike-data` volume (~1.6 GB download, ~6.4 GB extracted; first start only),
3. starts Jupyter.

The webinterface is then available at [http://localhost:8889](http://localhost:8889)
(no token or password). Wait for the `[setup] Starting Jupyter` line in the logs.
Run the notebooks in `workspace/` in order; each phase hands over to the next through a parquet checkpoint in `data/`:

| Notebook | Phase | Reads | Writes |
|---|---|---|---|
| `1_ingestion.ipynb` | load CSVs, missing values, duplicates, coordinate fallback, drop nulls | `data/2023-citibike-tripdata/*.csv` | `data/citi-bike-non-na.parquet` |
| `2_cleaning.ipynb` | date range, ride duration/distance, outliers, station id fixes | `data/citi-bike-non-na.parquet` | `data/citi-bike-clean_consistent_df.parquet` |
| `3_analysis.ipynb` | demand over time, per station, weather impact | `data/citi-bike-clean_consistent_df.parquet` | – |

`dpa-1 final.ipynb` is the original single notebook the three phases were split from.

While a Spark session is running, the Spark UI is available at [http://localhost:4040](http://localhost:4040).

No local download is needed; `project/download.sh` / `project/download.bat` are only for running the notebook outside Docker.

### Volumes
- `citibike-data` → `/home/jovyan/data`: the dataset and the parquet checkpoints. Later starts skip the download.
- `diss-master-spark-rdd-tp` → `/home/jovyan/workspace`: the notebook. Edits made in the browser are saved here, **not** in the repository's copy of the notebook.

### Resetting
```
docker compose down -v      # removes both volumes: next start re-downloads the data and re-copies the notebook from the image
```
To pick up a changed notebook from the repository without re-downloading the data, remove only the workspace volume:
```
docker compose down
docker volume rm part1_diss-master-spark-rdd-tp
docker compose up --build
```
