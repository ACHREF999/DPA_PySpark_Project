import csv
import gzip
import time
import heapq
import itertools
import json
import argparse
import os
import random
from datetime import datetime, timedelta

SAMPLE = "data/citibike_2024-01-13_to_2024-01-20.csv.gz"
SAMPLE_FROM, SAMPLE_TO = "2024-01-13 00:00:00", "2024-01-21 00:00:00"


def parse_ts(s):
    for fmt in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(s, fmt)
        except (TypeError, ValueError):
            pass
    return None


def fmt_ts(t):
    return t.strftime("%Y-%m-%d %H:%M:%S.") + f"{t.microsecond // 1000:03d}"


def to_float(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def trip_to_events(row):
    for kind, side, time_col in (("departure", "start", "started_at"), ("arrival", "end", "ended_at")):
        t = parse_ts(row[time_col])
        if t is None:
            continue
        yield t, {
            "event_id": f"{row['ride_id']}-{kind[0].upper()}",
            "ride_id": row["ride_id"],
            "event_type": kind,
            "event_time": fmt_ts(t),
            "station_id": row[f"{side}_station_id"] or None,
            "station_name": row[f"{side}_station_name"] or None,
            "lat": to_float(row[f"{side}_lat"]),
            "lng": to_float(row[f"{side}_lng"]),
            "rideable_type": row["rideable_type"],
            "member_casual": row["member_casual"],
        }


def make_events(args):

    t_from, t_to = parse_ts(args.t_from), parse_ts(args.t_to)
    heap, tie = [], itertools.count()      

    def push(emit, event):
        heapq.heappush(heap, (emit, next(tie), event))

    opener = gzip.open if args.input.endswith(".gz") else open
    with opener(args.input, "rt", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            now = parse_ts(row["started_at"])
            for t, event in trip_to_events(row):
                if not (t_from <= t < t_to):
                    continue
                emit = t
                if args.emit_at_trip_end and event["event_type"] == "departure":
                    emit = max(t, parse_ts(row["ended_at"]) or t)   
                if random.random() < args.late_prob:                 
                    emit += timedelta(minutes=random.uniform(1, args.late_max_min))
                push(emit, event)
                if random.random() < args.dup_prob:                 
                    push(emit + timedelta(seconds=random.uniform(0, 30)), dict(event))
            while heap and now and heap[0][0] <= now:
                emit, _, event = heapq.heappop(heap)
                yield emit, event
    while heap:
        emit, _, event = heapq.heappop(heap)
        yield emit, event


def broken(event):

    kind = random.choice(["not_json", "missing_field", "bad_time", "bad_type"])
    if kind == "not_json":
        return '{"event_id": "broken'
    bad = dict(event)
    if kind == "missing_field":
        del bad[random.choice(["event_time", "station_id", "event_type"])]
    elif kind == "bad_time":
        bad["event_time"] = "17/01/2024 8h03"
    else:
        bad["lat"] = "forty"
    return json.dumps(bad)


def delivery_report(err, msg):
    if err is not None:
        print(f"delivery failed for key={msg.key()}: {err}")


def main():
    ap = argparse.ArgumentParser(description="Replay Citi Bike trips as JSON events on a Kafka topic")
    ap.add_argument("--bootstrap", default=os.getenv("KAFKA_BOOTSTRAP", "kafka:9092"))
    ap.add_argument("--topic", default="citibike-events")
    ap.add_argument("--input", default=SAMPLE, help="trip CSV(.gz) sorted by started_at")
    ap.add_argument("--from", dest="t_from", default=SAMPLE_FROM, help="start of the replayed period")
    ap.add_argument("--to", dest="t_to", default=SAMPLE_TO, help="end of the replayed period (excluded)")
    ap.add_argument("--speed", type=float, default=60,
                    help="event-time seconds per real second (60 = 1 h of data per minute)")
    ap.add_argument("--key-field", default="station_id", help="event field used as message key")
    ap.add_argument("--emit-at-trip-end", action="store_true",
                    help="publish departures only when the trip ends (realistic delays)")
    ap.add_argument("--late-prob", type=float, default=0, help="fraction of events delayed on purpose")
    ap.add_argument("--late-max-min", type=float, default=30, help="max delay of those events (minutes)")
    ap.add_argument("--dup-prob", type=float, default=0, help="fraction of events sent twice")
    ap.add_argument("--bad-prob", type=float, default=0, help="fraction of extra malformed messages")
    ap.add_argument("--limit", type=int, default=0, help="stop after N messages (0 = all)")
    ap.add_argument("--dry-run", action="store_true", help="print the messages instead of sending them")
    args = ap.parse_args()
    random.seed(42)

    if args.dry_run:
        producer = None
    else:
        from confluent_kafka import Producer
        producer = Producer({"bootstrap.servers": args.bootstrap, "client.id": "citibike-producer"})
    print(f"replaying {args.input} [{args.t_from}, {args.t_to}) at x{args.speed:g} "
          f"to '{args.topic}' on {args.bootstrap} - Ctrl-C to stop")

    def send(value, key):
        if producer is None:
            print(value)
            return
        while True:
            try:
                producer.produce(args.topic, key=key, value=value, callback=delivery_report)
                break
            except BufferError:        
                producer.poll(1)
        producer.poll(0)                 

    sent = 0
    start_sim = start_real = None
    try:
        for emit, event in make_events(args):
            
            if start_sim is None:
                start_sim, start_real = emit, time.monotonic()
            wait = start_real + (emit - start_sim).total_seconds() / args.speed - time.monotonic()
            if wait > 0 and producer is not None:
                time.sleep(wait)
            event["emitted_at"] = fmt_ts(emit)    
            key = event.get(args.key_field)
            send(json.dumps(event), str(key) if key is not None else None)
            sent += 1
            if random.random() < args.bad_prob:
                send(broken(event), None)
                sent += 1
            if sent % 5000 == 0:
                print(f"{sent} messages sent, replay clock {fmt_ts(emit)}")
            if args.limit and sent >= args.limit:
                break
    except KeyboardInterrupt:
        pass
    finally:
        if producer is not None:
            producer.flush(10)           #
        print(f"done: {sent} messages sent")


if __name__ == "__main__":
    main()
