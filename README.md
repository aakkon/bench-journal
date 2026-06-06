# Bench Journal

Small Python tool to collect machine log files from SMB shares and generate Excel event journal reports.

This is a public/portfolio version: company paths, IPs, share names, customer names and credentials are not hardcoded. Configuration values are examples only.

## What it does

1. Connects to configured SMB shares.
2. Copies recent `.log` and `.txt` files into a local run folder.
3. Parses relevant events from the logs.
4. Classifies events by business type:
   - `MONITORING`
   - `CYCLE`
   - `ERROR`
   - `SMARTSTOP`
   - `START`
   - `STOP`
5. Ignores configurable noise patterns such as version or ready-state messages.
6. Generates individual Excel reports per log file.
7. Generates a master workbook with:
   - `Processed Files`
   - `All Events`
   - `Events per Week`

## Project structure

```text
bench_journal/
├── app.py              # Main orchestration
├── collector.py        # Copy recent logs from reachable targets
├── config.py           # Environment-based configuration
├── discovery.py        # SMB target discovery/connectivity
├── logging_utils.py    # Console/file logging setup
├── parser.py           # Log parsing and event classification
└── report.py           # Excel report generation
main.py                 # CLI entry point
```

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Create your environment variables using `.env.example` as a reference.

Minimum required variables:

```bash
SMB_USER=your_user
SMB_PASS=your_password
BENCH_JOURNAL_TARGET_IPS=10.0.0.10,10.0.0.11
```

## Run

```bash
python main.py
```

Dry-run mode:

```bash
python main.py --dry-run
```

## Processing rules

By default, all detected tests are processed:

```bash
BENCH_JOURNAL_ALLOWED_TESTS=
```

To restrict processing, provide your own public-safe or local test labels:

```bash
BENCH_JOURNAL_ALLOWED_TESTS=TEST-A,TEST-B
```

Recent files are selected by modification date. The default is today and yesterday:

```bash
BENCH_JOURNAL_DAYS_TO_COLLECT=2
```

## Sanitization

This repository intentionally uses placeholders such as `10.0.0.10`, `example_share`, `example_folder`, `TEST-A`, and `your_user`. Replace them locally through environment variables. Do not commit real company paths, IPs, credentials, customer names, event messages, or network shares.

## Notes

The tool intentionally stays simple. It is not a dashboard, not a database app and not a cloud pipeline. The goal is to demonstrate practical automation with Python, SMB, pandas and Excel reporting.
