# Network Health Monitor

[![CI](https://github.com/jainilpatelwork-lgtm/network-health-monitor/actions/workflows/ci.yml/badge.svg)](https://github.com/jainilpatelwork-lgtm/network-health-monitor/actions/workflows/ci.yml)

A lightweight Python tool that checks hosts with ping and TCP, logs failures, and sends an alert when a target goes down or recovers.

## Why
Alerting on every failed check creates noise. This tool alerts only after several failures in a row, and only when the state changes.

## How it works
    config.json -> monitor.py -> ping / TCP checks -> logs -> Slack or Discord webhook

## Run locally
Requires Python 3.8+ and no third-party packages.

    python monitor.py --once
    python monitor.py

## Run with Docker

    docker build -t net-monitor .
    docker run --rm net-monitor

## Alerts
Set `WEBHOOK_URL` to a Slack or Discord incoming webhook. Never commit it.

    docker run --rm -e WEBHOOK_URL="$WEBHOOK_URL" net-monitor

## Configuration
Edit `config.json`: `interval_seconds`, `failure_threshold` and `targets`.
Rebuild the Docker image after editing.

## Tests

    python -m unittest discover -s tests -t .

## Possible improvements
- Check targets in parallel
- Record latency
- Export Prometheus metrics

## Example: outage detection
Test with an unreachable address (`192.0.2.1`) and a threshold of 3:

    2026-12-08 21:16:47 INFO Fake Router FAIL
    2026-12-08 21:16:55 INFO Fake Router FAIL
    2026-12-08 21:17:03 INFO Fake Router FAIL
    2026-12-08 21:17:03 WARNING DOWN: Fake Router (192.0.2.1)
    2026-12-08 21:17:12 INFO Fake Router FAIL

The alert fires once, not on every failed check.
