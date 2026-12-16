"""Network health monitor: ping and TCP checks with outage logging and alerts."""
import argparse
import json
import logging
import os
import platform
import socket
import subprocess
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

log = logging.getLogger("monitor")


def check_tcp(host, port, timeout=3):
    """Return True if a TCP connection to host:port succeeds."""
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def check_ping(host, timeout=3):
    """Return True if the host answers one ICMP echo request."""
    count_flag = "-n" if platform.system() == "Windows" else "-c"
    try:
        result = subprocess.run(
            ["ping", count_flag, "1", host],
            capture_output=True,
            timeout=timeout,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0


def run_check(target):
    if target["type"] == "tcp":
        return check_tcp(target["host"], target["port"])
    if target["type"] == "ping":
        return check_ping(target["host"])
    raise ValueError(f"Unknown check type: {target['type']}")


def send_alert(message, webhook_url):
    """Post to a Slack or Discord webhook. A failed alert never stops monitoring."""
    if not webhook_url:
        return
    body = json.dumps({"text": message, "content": message}).encode()
    headers = {"Content-Type": "application/json", "User-Agent": "net-monitor"}
    try:
        request = urllib.request.Request(webhook_url, data=body, headers=headers)
        urllib.request.urlopen(request, timeout=5).close()
    except (OSError, ValueError) as error:
        log.error("Alert failed: %s", error)


class Monitor:
    """Tracks target state so alerts fire on changes, not on every check."""

    def __init__(self, threshold=3):
        self.threshold = threshold
        self.failures = {}
        self.down = set()

    def record(self, name, is_up):
        """Return 'DOWN' or 'RECOVERED' when state changes, otherwise None."""
        if is_up:
            self.failures[name] = 0
            if name in self.down:
                self.down.remove(name)
                return "RECOVERED"
            return None
        self.failures[name] = self.failures.get(name, 0) + 1
        if self.failures[name] >= self.threshold and name not in self.down:
            self.down.add(name)
            return "DOWN"
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--once", action="store_true", help="check once and exit")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    with open(args.config) as file:
        config = json.load(file)

    webhook_url = os.environ.get("WEBHOOK_URL")
    monitor = Monitor(config.get("failure_threshold", 3))

    while True:
        with ThreadPoolExecutor() as pool:
            results = list(pool.map(run_check, config["targets"]))
        for target, is_up in zip(config["targets"], results):
            log.info("%s %s", target["name"], "UP" if is_up else "FAIL")
            event = monitor.record(target["name"], is_up)
            if event:
                message = f"{event}: {target['name']} ({target['host']})"
                log.warning(message)
                send_alert(message, webhook_url)
        if args.once:
            break
        time.sleep(config.get("interval_seconds", 30))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
