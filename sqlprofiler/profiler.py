import time
import traceback
import re
from collections import defaultdict
from dataclasses import dataclass, field
from rich.console import Console
from rich.table import Table


@dataclass
class QueryRecord:
    template: str
    calls: int = 0
    total_ms: float = 0.0
    callers: list[str] = field(default_factory=list)

    @property
    def avg_ms(self) -> float:
        return self.total_ms / self.calls if self.calls else 0


def _normalize(sql: str) -> str:
    sql = re.sub(r"\s+", " ", sql.strip())
    sql = re.sub(r"'[^']*'", "?", sql)
    sql = re.sub(r"\b\d+\b", "?", sql)
    return sql


class Profiler:
    def __init__(self, slow_threshold_ms: float = 100, n1_threshold: int = 5):
        self.slow_threshold_ms = slow_threshold_ms
        self.n1_threshold = n1_threshold
        self._records: dict[str, QueryRecord] = defaultdict(lambda: QueryRecord(""))
        self._pending: dict[object, tuple[str, float]] = {}

    def before(self, conn, cursor, statement, parameters, context, executemany):
        caller = next(
            (f"{f.filename}:{f.lineno}" for f in traceback.extract_stack()[:-3] if "site-packages" not in f.filename),
            "unknown"
        )
        key = id(cursor)
        self._pending[key] = (_normalize(statement), time.perf_counter(), caller)

    def after(self, conn, cursor, statement, parameters, context, executemany):
        key = id(cursor)
        if key not in self._pending:
            return
        template, start, caller = self._pending.pop(key)
        elapsed = (time.perf_counter() - start) * 1000
        rec = self._records[template]
        rec.template = template
        rec.calls += 1
        rec.total_ms += elapsed
        rec.callers.append(caller)

    def report(self):
        console = Console()
        table = Table(title="SQL Query Profile", show_lines=True)
        table.add_column("Query", max_width=60)
        table.add_column("Flags", style="bold")
        table.add_column("Calls", justify="right")
        table.add_column("Total ms", justify="right")
        table.add_column("Avg ms", justify="right")

        for rec in sorted(self._records.values(), key=lambda r: r.total_ms, reverse=True):
            flags = []
            if rec.avg_ms > self.slow_threshold_ms:
                flags.append("[red]SLOW[/red]")
            if rec.calls >= self.n1_threshold:
                flags.append("[yellow]N+1[/yellow]")
            table.add_row(
                rec.template[:60],
                " ".join(flags),
                str(rec.calls),
                f"{rec.total_ms:.1f}",
                f"{rec.avg_ms:.1f}",
            )
        console.print(table)


def attach(engine, slow_threshold_ms: float = 100, n1_threshold: int = 5) -> Profiler:
    from sqlalchemy import event
    p = Profiler(slow_threshold_ms=slow_threshold_ms, n1_threshold=n1_threshold)
    event.listen(engine, "before_cursor_execute", p.before)
    event.listen(engine, "after_cursor_execute", p.after)
    return p
