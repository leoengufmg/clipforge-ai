#!/usr/bin/env python
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import requests


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="End-to-end test using a public video URL.")
    parser.add_argument("--api-base", default="http://localhost:8000", help="API base URL")
    parser.add_argument("--video-url", required=True, help="Public video URL")
    parser.add_argument("--max-clips", type=int, default=2, help="Max clips to request")
    parser.add_argument("--timeout", type=int, default=1200, help="Timeout in seconds")
    parser.add_argument("--poll-interval", type=int, default=5, help="Polling interval in seconds")
    parser.add_argument(
        "--allow-missing-files",
        action="store_true",
        help="Do not fail if output paths do not exist on this machine (e.g. Docker).",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    submit_url = f"{args.api_base.rstrip('/')}/v1/jobs"

    payload = {
        "video_url": args.video_url,
        "max_clips": args.max_clips,
    }

    resp = requests.post(submit_url, json=payload, timeout=30)
    resp.raise_for_status()
    job = resp.json()
    job_id = job.get("job_id")
    if not job_id:
        print("Missing job_id in response")
        return 1

    status_url = f"{args.api_base.rstrip('/')}/v1/jobs/{job_id}"
    start = time.time()

    while True:
        if time.time() - start > args.timeout:
            print("Timeout waiting for job completion")
            return 1
        time.sleep(args.poll_interval)

        status_resp = requests.get(status_url, timeout=30)
        status_resp.raise_for_status()
        state = status_resp.json()
        status = state.get("status")
        if status in {"completed", "failed"}:
            break

    print(json.dumps(state, indent=2, ensure_ascii=False))

    if status != "completed":
        print("Job failed")
        return 1

    outputs = state.get("outputs", [])
    if not outputs:
        print("No outputs returned")
        return 1

    missing = []
    for output in outputs:
        path_value = output.get("video_path")
        if not path_value:
            missing.append("<empty>")
            continue
        path = Path(path_value)
        if path.is_absolute() and not path.exists():
            missing.append(path_value)
        if not path.is_absolute():
            local = Path.cwd() / path_value
            if not local.exists():
                missing.append(str(local))

    if missing:
        print("Missing output files:")
        for item in missing:
            print(f"- {item}")
        if not args.allow_missing_files:
            return 1

    print("E2E validation OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
