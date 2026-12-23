#!/usr/bin/env python3
"""Send fake watch readings to the ACMS backend, for manual tests.

Example:
    ACMS_PASSWORD=<password> python tools/simulate_watch.py --username <name> \\
        --user-id <id> --scenario meltdown --seconds 90

The script logs in first and sends the login token with every reading. The user id must
belong to the username. Prefer ACMS_PASSWORD over --password: a command line argument
is visible to other users of the machine.

Scenarios:
    calm       resting heart rate, still wrist
    activity   calm, with short movement bursts and a small heart rate rise
    meltdown   movement turns erratic, then heart rate climbs to about 130 BPM
"""

import argparse
import json
import math
import os
import random
import sys
import time
import urllib.error
import urllib.request

DEFAULT_BACKEND_URL = "http://localhost:5000"
CALM_HR = 80.0
MELTDOWN_ONSET_S = 5
MELTDOWN_LAG_S = 5
MELTDOWN_RAMP_S = 25
MELTDOWN_PEAK_HR = 130.0
ACTIVITY_BURSTS = ((10, 16), (35, 41), (60, 65))
REQUEST_TIMEOUT_S = 5


def gravity() -> list:
    """A fixed wrist orientation of 1 g, so the magnitude is near 1 when still."""
    return [0.1, 0.98, -0.12]


def noisy(base: list, sd: float) -> list:
    return [round(v + random.gauss(0, sd), 3) for v in base]


def reading(scenario: str, second: int, hr_noise: float) -> tuple:
    """Return (heart_rate, [x, y, z]) for one second of a scenario."""
    base = gravity()
    hr = CALM_HR + hr_noise
    if scenario == "calm":
        return hr, noisy(base, 0.02)
    if scenario == "activity":
        for start, end in ACTIVITY_BURSTS:
            if start <= second < end:
                hr += 12 * min(1.0, (second - start + 1) / 4)
                return hr, noisy(base, 0.6)
            if second >= end:
                hr += 12 * math.exp(-(second - end) / 8)
        return hr, noisy(base, 0.02)
    # meltdown
    if second < MELTDOWN_ONSET_S:
        return hr, noisy(base, 0.02)
    sd = 1.0 if random.random() > 0.2 else 0.25
    progress = (second - MELTDOWN_ONSET_S - MELTDOWN_LAG_S + 1) / MELTDOWN_RAMP_S
    progress = max(0.0, min(1.0, progress))
    return hr + (MELTDOWN_PEAK_HR - CALM_HR) * progress, noisy(base, sd)


def login(backend_url: str, username: str, password: str) -> str:
    """Return the login token, or exit with a message if the login fails."""
    request = urllib.request.Request(
        backend_url + "/auth/login",
        data=json.dumps({"username": username, "password": password}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_S) as response:
            token = json.load(response).get("token")
    except urllib.error.HTTPError as error:
        sys.exit(f"Login failed: HTTP {error.code}")
    except (urllib.error.URLError, TimeoutError, ValueError) as error:
        sys.exit(f"Login failed: {error}")
    if not isinstance(token, str) or not token:
        sys.exit("Login failed: the server sent no token")
    return token


def post(url: str, payload: dict, token: str) -> str:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_S) as response:
            return str(response.status)
    except urllib.error.HTTPError as error:
        return f"HTTP {error.code}"
    except (urllib.error.URLError, TimeoutError) as error:
        return f"failed ({error})"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--username", required=True, help="account to log in with")
    parser.add_argument("--password", default=os.getenv("ACMS_PASSWORD"),
                        help="account password (default: env ACMS_PASSWORD)")
    parser.add_argument("--user-id", required=True, help="user id the readings belong to")
    parser.add_argument("--scenario", choices=("calm", "meltdown", "activity"), default="calm")
    parser.add_argument("--seconds", type=int, default=60, help="length of the run in simulated seconds")
    parser.add_argument("--interval", type=float, default=1.0, help="real seconds between readings")
    parser.add_argument("--backend-url", default=os.getenv("BACKEND_URL", DEFAULT_BACKEND_URL))
    parser.add_argument("--seed", type=int, default=None, help="fix the random numbers")
    args = parser.parse_args()
    if args.seconds < 1 or args.interval < 0:
        parser.error("--seconds must be at least 1 and --interval cannot be negative")
    if not args.password:
        parser.error("give --password or set the ACMS_PASSWORD environment variable")

    random.seed(args.seed)
    backend_url = args.backend_url.rstrip("/")
    token = login(backend_url, args.username, args.password)
    url = backend_url + "/receive"
    hr_noise = 0.0
    for second in range(args.seconds):
        hr_noise = 0.8 * hr_noise + random.gauss(0, 1.5)  # slow drift, not white noise
        heart_rate, accel = reading(args.scenario, second, hr_noise)
        payload = {"userId": args.user_id, "heartRate": round(heart_rate, 1), "accelerometer": accel}
        status = post(url, payload, token)
        print(f"t={second:3d}s  hr={payload['heartRate']:6.1f}  accel={accel}  -> {status}")
        if args.interval:
            time.sleep(args.interval)
    return 0


if __name__ == "__main__":
    sys.exit(main())
