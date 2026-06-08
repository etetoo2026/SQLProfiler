# SQLProfiler

> Decorator-based SQL query profiler for SQLAlchemy — catch slow queries and N+1 patterns before they hit production

## What it does
Wraps SQLAlchemy's engine event system to intercept every query, measure execution time, detect N+1 patterns (same query fired many times in a loop), and log a report. Zero changes to your existing models or queries — just attach it to your engine.

## Quick Start
```bash
git clone https://github.com/MrHassan2027/SQLProfiler
cd SQLProfiler
pip install -e .
```

```python
from sqlalchemy import create_engine
from sqlprofiler import attach

engine = create_engine("sqlite:///app.db")
profiler = attach(engine, slow_threshold_ms=100)

# ... run your app ...

profiler.report()  # prints summary to console
```

## Features
- Attaches to any SQLAlchemy engine via event hooks (no code changes)
- Tracks: query text, execution time, call count, caller stack frame
- Detects N+1: flags queries called >5× with the same template
- `slow_threshold_ms` config — highlights queries over threshold
- `.report()` prints a sorted table via `rich`
- `.export_json(path)` for CI integration

## Tech Stack
| Tool | Why |
|------|-----|
| Python 3.11+ | `sqlalchemy.event` hooks |
| `SQLAlchemy` | Engine event system for interception |
| `rich` | Pretty report table |
| `traceback` | Caller identification |

## Example Report
```
┌──────────────────────────────────────────┬───────┬──────────┬────────┐
│ Query                                    │ Count │ Total ms │ Avg ms │
├──────────────────────────────────────────┼───────┼──────────┼────────┤
│ SELECT * FROM users WHERE id = ?  [N+1!] │  47   │  940 ms  │  20ms  │
│ SELECT * FROM orders               SLOW  │   1   │  320 ms  │ 320ms  │
└──────────────────────────────────────────┴───────┴──────────┴────────┘
```
