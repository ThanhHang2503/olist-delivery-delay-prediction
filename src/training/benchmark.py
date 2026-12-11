"""Wall-clock inference measurement shared by development experiments."""

from statistics import median
from time import perf_counter


def measure_inference(operations, *, n_samples, repeats=31, warmups=3):
    """Measure synchronous operations on the same in-memory full batch."""
    rows = []
    for name, operation in operations.items():
        for _ in range(warmups):
            operation()
        durations = []
        for _ in range(repeats):
            started = perf_counter()
            operation()
            durations.append(perf_counter() - started)
        elapsed = median(durations)
        rows.append({
            "operation": name, "samples": n_samples, "batch_size": n_samples, "repetitions": repeats,
            "warmups": warmups, "aggregation": "median", "seconds": elapsed,
            "seconds_per_order": elapsed / n_samples,
        })
    return rows
