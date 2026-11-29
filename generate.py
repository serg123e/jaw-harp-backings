"""ДЗ 1: 10 фоновых треков под варган на одном запуске ACE-Step Endpoint.

Usage: ENDPOINT_URL=http://IP:8000 TOKEN=... CREATED_AT=<unix> python generate.py v2.json
Ждёт готовности сервера, генерирует треки из конфига, пишет out-<имя>/*.wav и metrics-<имя>.json.
v1 (30 с, C minor, теги) — в git-истории этого файла и prompts.md.
"""

import json
import os
import statistics
import sys
import time
from pathlib import Path

import requests

HERE = Path(__file__).parent
URL = os.environ["ENDPOINT_URL"].rstrip("/")
HEADERS = {"Authorization": f"Bearer {os.environ['TOKEN']}"}
CREATED_AT = float(os.environ["CREATED_AT"])  # когда создан Endpoint, unix-время


def wait_ready() -> float:
    while True:
        try:
            if requests.get(f"{URL}/v1/models", headers=HEADERS, timeout=10).status_code == 200:
                return time.time()
        except requests.RequestException:
            pass
        time.sleep(15)


def main() -> None:
    config_path = HERE / sys.argv[1]
    name = config_path.stem
    config = json.loads(config_path.read_text())
    out = HERE / f"out-{name}"
    out.mkdir(exist_ok=True)

    ready_at = wait_ready()
    print(f"ready after {ready_at - CREATED_AT:.0f} s", flush=True)
    runs = []
    for track in config["tracks"]:
        fields = {k: track[k] for k in ("prompt", "lyrics", "bpm", "key_scale")}
        t0 = time.time()
        r = requests.post(
            f"{URL}/v1/audio/generations", headers=HEADERS, json={**config["common"], **fields}, timeout=900
        )
        r.raise_for_status()
        dt = time.time() - t0
        path = out / f"{track['n']:02d}-{track['bpm']}bpm.wav"
        path.write_bytes(r.content)
        runs.append({**track, "seconds": round(dt, 2), "file": path.name})
        print(f"{track['n']:2d} {track['style']:<24} {dt:6.1f} s", flush=True)

    gen = [x["seconds"] for x in runs]
    metrics = {
        "config": config_path.name,
        "startup_to_ready_s": round(ready_at - CREATED_AT, 1),
        "median_generation_s": round(statistics.median(gen), 2),
        "total_generation_s": round(sum(gen), 1),
        "runs": runs,
    }
    (HERE / f"metrics-{name}.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False))
    print(json.dumps({k: v for k, v in metrics.items() if k != "runs"}, indent=2), flush=True)


if __name__ == "__main__":
    main()
