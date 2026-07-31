# Learning Notes — Project 3

## Observability building blocks

- **Metrics** — numeric measurements over time (CPU%)
- **Inventory** — what exists (processes, NICs)
- **Logs** — what happened (we store snapshots + optional file logs)

## psutil

Cross-platform Python library for process and system utilities — common in monitoring agents and admin scripts.

## Flask dashboard

A minimal local web UI + JSON API. Real stacks often use Prometheus/Grafana; this teaches the same idea at small scale.

## Interview prompts

1. What is the difference between monitoring and observability?
2. Why bind a lab dashboard to localhost?
3. How could high CPU + new unknown process inform a SOC investigation?
4. What are limitations of process lists vs full EDR telemetry?
