from __future__ import annotations

import argparse
import struct
import time
from pathlib import Path

import httpx

RECORD_SIZE = 10


def iter_records(payload: bytes):
    for offset in range(0, len(payload) - (len(payload) % RECORD_SIZE), RECORD_SIZE):
        chunk = payload[offset : offset + RECORD_SIZE]
        value = int.from_bytes(chunk[:2], byteorder="little", signed=True)
        timestamp = int.from_bytes(chunk[2:], byteorder="little", signed=True)
        yield value, timestamp


def main() -> None:
    parser = argparse.ArgumentParser(description="VitalsOS device simulator")
    parser.add_argument("--file", required=True, help="Path to 10-byte ECG binary file")
    parser.add_argument("--url", default="http://127.0.0.1:8000/stream", help="Streaming ingestion endpoint")
    parser.add_argument("--device-id", default="demo-device", help="Device identifier")
    parser.add_argument("--rate", type=int, default=180, help="Samples per second")
    parser.add_argument("--batch", type=int, default=45, help="Samples per POST")
    parser.add_argument("--loop", action="store_true", help="Loop file when done")
    args = parser.parse_args()

    payload = Path(args.file).read_bytes()
    records = list(iter_records(payload))
    if not records:
        raise SystemExit("No records found")

    interval = args.batch / max(args.rate, 1)

    client = httpx.Client(timeout=5.0)
    index = 0
    print(f"Streaming {args.file} -> {args.url} at {args.rate} samples/sec")
    try:
        while True:
            batch = []
            for _ in range(args.batch):
                value, timestamp = records[index]
                batch.append({"value": int(value), "timestamp": int(timestamp)})
                index += 1
                if index >= len(records):
                    if args.loop:
                        index = 0
                    else:
                        print("Reached end of file")
                        return

            response = client.post(args.url, json={"device_id": args.device_id, "samples": batch})
            response.raise_for_status()
            summary = response.json()
            print(f"sent={summary.get('samples_received')} buffer={summary.get('samples_in_buffer')}")
            time.sleep(interval)
    finally:
        client.close()


if __name__ == "__main__":
    main()
