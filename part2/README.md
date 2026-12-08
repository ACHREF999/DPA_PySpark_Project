# Part 2 — Streaming

Replays one week of Citi Bike trips (13–20 Jan 2024) through Kafka and compares each station, hour by hour,
with a normal January 2023 hour from Part 1.

**Question**: which stations lose bikes faster than usual, and does demand drop with bad weather?

## Run

```bash
docker compose up  --build
```

1. Open http://localhost:8888 (first start downloads ~1.4 GB, wait until its over i removed -d from compose so i can see the download status nd check on it).
2. Run `1_baseline.ipynb` (I will leave the intermediate parquets present so u can skip the work if the tables are already in `data/part1/`).
3. Run `2_streaming.ipynb`. It starts the producer itself; the full week takes ~45 minutes.

**New run from scratch**: `docker compose down`, delete `data/output/`, `docker compose up -d`.


## Files

| file | what |
|---|---|
| `producer.py` | sends the 2024 trips to Kafka (`python producer.py --help`) |
| `1_baseline.ipynb` | builds the Part 1 tables |
| `2_streaming.ipynb` | the streaming job and analysis |
| `docker-compose.yml`, `Dockerfile`, `start.sh` | Kafka + Jupyter/Spark |

## Data

* Citi Bike trips: https://citibikenyc.com/system-data (Citi Bike Data License)
* Part 1 cleaned trips: https://www.kaggle.com/datasets/achref999/citibike2023-clean-consistent-df
* Weather: https://open-meteo.com (CC BY 4.0)
