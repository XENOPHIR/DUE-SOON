"""Service level objectives, measured from the app's JSON request logs (see docs/SLO.md)."""

import json
import math
from collections.abc import Iterable
from dataclasses import dataclass

AVAILABILITY_TARGET = 0.995  # share of API requests answered without a server error
LATENCY_TARGET_MS = 300  # time in the app for 95 % of API requests
LATENCY_PERCENTILE = 0.95
# Docker calls the health check every 30 seconds; that traffic says nothing about users
NOT_COUNTED = frozenset({"/v1/health"})


@dataclass(frozen=True)
class SloReport:
    requests: int
    server_errors: int
    latency_ms: float | None

    @property
    def availability(self) -> float | None:
        return 1 - self.server_errors / self.requests if self.requests else None

    @property
    def availability_met(self) -> bool | None:
        return None if self.availability is None else self.availability >= AVAILABILITY_TARGET

    @property
    def latency_met(self) -> bool | None:
        return None if self.latency_ms is None else self.latency_ms <= LATENCY_TARGET_MS


def percentile(values: list[float], fraction: float) -> float:
    """Nearest-rank percentile: the smallest value that `fraction` of the values do not exceed."""
    ordered = sorted(values)
    return ordered[max(0, math.ceil(fraction * len(ordered)) - 1)]


def measure(log_lines: Iterable[str]) -> SloReport:
    """Read JSON log lines and keep the request records of the API; anything else is skipped."""
    durations: list[float] = []
    server_errors = 0
    for line in log_lines:
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if not isinstance(record, dict) or record.get("message") != "request":
            continue
        path = str(record.get("path", ""))
        if not path.startswith("/v1/") or path in NOT_COUNTED:
            continue
        durations.append(float(record.get("duration_ms", 0)))
        if int(record.get("status", 0)) >= 500:
            server_errors += 1
    latency = percentile(durations, LATENCY_PERCENTILE) if durations else None
    return SloReport(requests=len(durations), server_errors=server_errors, latency_ms=latency)


def describe(report: SloReport) -> str:
    if not report.requests:
        return "No API requests in these logs."

    def verdict(met: bool | None) -> str:
        return "met" if met else "missed"

    return "\n".join(
        [
            f"API requests: {report.requests} (health checks not counted)",
            f"Availability: {report.availability:.2%} (target {AVAILABILITY_TARGET:.1%}): "
            f"{verdict(report.availability_met)}",
            f"95th percentile latency: {report.latency_ms:.1f} ms "
            f"(target {LATENCY_TARGET_MS} ms): {verdict(report.latency_met)}",
        ]
    )
