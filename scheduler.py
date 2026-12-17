"""CPU scheduling algorithms and performance metric calculations."""

from collections import deque
import re
from typing import Callable, Dict, Iterable, List, Optional, Tuple

from process import Process, validate_process_list, validate_quantum

TimelineEntry = Tuple[str, int, int]
ScheduleResult = Tuple[List[TimelineEntry], List[Process]]

ALGORITHM_NAMES = [
    "FCFS (Non-Preemptive)",
    "SJF (Non-Preemptive)",
    "SRTF / SJF (Preemptive)",
    "Priority (Non-Preemptive)",
    "Priority (Preemptive)",
    "Round Robin",
]


def _pid_sort_key(pid: str) -> Tuple[Tuple[int, object], ...]:
    """Return a natural sort key so 'P2' sorts before 'P10'."""
    parts = re.split(r"(\d+)", pid.lower())
    key_parts = []
    for part in parts:
        if part.isdigit():
            key_parts.append((0, int(part)))
        else:
            key_parts.append((1, part))
    return tuple(key_parts)


def _append_timeline(timeline: List[TimelineEntry], label: str, start: int, end: int) -> None:
    """Append a timeline slice, merging consecutive slices with the same label."""
    if start >= end:
        return
    if timeline and timeline[-1][0] == label and timeline[-1][2] == start:
        prev_label, prev_start, _ = timeline[-1]
        timeline[-1] = (prev_label, prev_start, end)
    else:
        timeline.append((label, start, end))


def _finalize_process_metrics(processes: List[Process]) -> None:
    """Compute turnaround, waiting, and response times for all completed processes."""
    for proc in processes:
        if proc.completion_time is None or proc.start_time is None:
            raise RuntimeError(f"Process {proc.pid} did not complete scheduling.")
        proc.turnaround_time = proc.completion_time - proc.arrival_time
        proc.waiting_time = proc.turnaround_time - proc.burst_time
        proc.response_time = proc.start_time - proc.arrival_time


def _run_non_preemptive(
    processes: Iterable[Process],
    key_fn: Callable[[Process], Tuple],
) -> ScheduleResult:
    """Execute a generic non-preemptive scheduler using a custom priority key."""
    procs = validate_process_list(processes)
    remaining = list(procs)
    timeline: List[TimelineEntry] = []
    current_time = 0

    while remaining:
        ready = [p for p in remaining if p.arrival_time <= current_time]
        if not ready:
            next_arrival = min(p.arrival_time for p in remaining)
            _append_timeline(timeline, "Idle", current_time, next_arrival)
            current_time = next_arrival
            ready = [p for p in remaining if p.arrival_time <= current_time]

        chosen = min(ready, key=key_fn)
        remaining.remove(chosen)

        chosen.start_time = current_time
        end_time = current_time + chosen.burst_time
        chosen.completion_time = end_time
        chosen.remaining_time = 0

        _append_timeline(timeline, chosen.pid, current_time, end_time)
        current_time = end_time

    _finalize_process_metrics(procs)
    return timeline, procs


def _run_preemptive(
    processes: Iterable[Process],
    key_fn: Callable[[Process], Tuple],
) -> ScheduleResult:
    """Execute an event-driven preemptive scheduler using a custom priority key."""
    procs = validate_process_list(processes)
    unfinished = list(procs)
    timeline: List[TimelineEntry] = []
    current_time = 0

    while unfinished:
        ready = [p for p in unfinished if p.arrival_time <= current_time]
        if not ready:
            next_arrival = min(p.arrival_time for p in unfinished)
            _append_timeline(timeline, "Idle", current_time, next_arrival)
            current_time = next_arrival
            ready = [p for p in unfinished if p.arrival_time <= current_time]

        chosen = min(ready, key=key_fn)
        if chosen.start_time is None:
            chosen.start_time = current_time

        # Run until the process finishes or until the next future arrival triggers re-evaluation.
        future_arrivals = [p.arrival_time for p in unfinished if p.arrival_time > current_time]
        if future_arrivals:
            next_event = min(future_arrivals)
            run_for = min(chosen.remaining_time, next_event - current_time)
        else:
            run_for = chosen.remaining_time

        end_time = current_time + run_for
        _append_timeline(timeline, chosen.pid, current_time, end_time)
        chosen.remaining_time -= run_for
        current_time = end_time

        if chosen.remaining_time == 0:
            chosen.completion_time = current_time
            unfinished.remove(chosen)

    _finalize_process_metrics(procs)
    return timeline, procs


def fcfs(processes: Iterable[Process]) -> ScheduleResult:
    """First-Come, First-Served (non-preemptive), breaking ties by PID."""
    return _run_non_preemptive(
        processes,
        key_fn=lambda p: (p.arrival_time, _pid_sort_key(p.pid)),
    )


def sjf_non_preemptive(processes: Iterable[Process]) -> ScheduleResult:
    """Shortest Job First (non-preemptive), breaking ties by arrival time then PID."""
    return _run_non_preemptive(
        processes,
        key_fn=lambda p: (p.burst_time, p.arrival_time, _pid_sort_key(p.pid)),
    )


def srtf(processes: Iterable[Process]) -> ScheduleResult:
    """Shortest Remaining Time First (preemptive SJF), breaking ties by arrival then PID."""
    return _run_preemptive(
        processes,
        key_fn=lambda p: (p.remaining_time, p.arrival_time, _pid_sort_key(p.pid)),
    )


def priority_non_preemptive(processes: Iterable[Process]) -> ScheduleResult:
    """Priority scheduling (non-preemptive; lower number = higher priority)."""
    return _run_non_preemptive(
        processes,
        key_fn=lambda p: (p.priority, p.arrival_time, _pid_sort_key(p.pid)),
    )


def priority_preemptive(processes: Iterable[Process]) -> ScheduleResult:
    """Priority scheduling (preemptive; lower number = higher priority)."""
    return _run_preemptive(
        processes,
        key_fn=lambda p: (p.priority, p.arrival_time, _pid_sort_key(p.pid)),
    )


def round_robin(processes: Iterable[Process], quantum: int) -> ScheduleResult:
    """Round Robin scheduling with a positive user-defined time quantum."""
    q = validate_quantum(quantum)
    procs = validate_process_list(processes)
    arrival_sorted = sorted(procs, key=lambda p: (p.arrival_time, _pid_sort_key(p.pid)))

    ready_queue: deque[Process] = deque()
    timeline: List[TimelineEntry] = []
    current_time = 0
    idx = 0
    total = len(arrival_sorted)

    while idx < total or ready_queue:
        if not ready_queue:
            next_arrival = arrival_sorted[idx].arrival_time
            if current_time < next_arrival:
                _append_timeline(timeline, "Idle", current_time, next_arrival)
                current_time = next_arrival
            while idx < total and arrival_sorted[idx].arrival_time <= current_time:
                ready_queue.append(arrival_sorted[idx])
                idx += 1

        chosen = ready_queue.popleft()
        if chosen.start_time is None:
            chosen.start_time = current_time

        slice_len = min(q, chosen.remaining_time)
        end_time = current_time + slice_len
        _append_timeline(timeline, chosen.pid, current_time, end_time)

        chosen.remaining_time -= slice_len
        current_time = end_time

        # Enqueue newly arrived processes up to current_time before re-queuing the preempted one.
        while idx < total and arrival_sorted[idx].arrival_time <= current_time:
            ready_queue.append(arrival_sorted[idx])
            idx += 1

        if chosen.remaining_time > 0:
            ready_queue.append(chosen)
        else:
            chosen.completion_time = current_time

    _finalize_process_metrics(procs)
    return timeline, procs


def calculate_metrics(
    timeline: List[TimelineEntry],
    processes: List[Process],
) -> Dict[str, float]:
    """Calculate summary averages, CPU utilization %, and throughput."""
    if not processes or not timeline:
        raise ValueError("Timeline and processes must be non-empty.")

    n = len(processes)
    avg_wt = sum(p.waiting_time for p in processes) / n
    avg_tat = sum(p.turnaround_time for p in processes) / n
    avg_rt = sum(p.response_time for p in processes) / n

    total_time = timeline[-1][2] - timeline[0][1]
    busy_time = sum(end - start for label, start, end in timeline if label != "Idle")
    cpu_utilization = (busy_time / total_time) * 100.0 if total_time > 0 else 0.0
    throughput = n / total_time if total_time > 0 else 0.0

    return {
        "avg_wt": avg_wt,
        "avg_tat": avg_tat,
        "avg_rt": avg_rt,
        "cpu_utilization": cpu_utilization,
        "throughput": throughput,
        "total_time": float(total_time),
        "busy_time": float(busy_time),
    }


def run_algorithm(
    algorithm_name: str,
    processes: Iterable[Process],
    quantum: Optional[int] = None,
) -> ScheduleResult:
    """Dispatch a scheduling run by algorithm display name."""
    dispatch: Dict[str, Callable[[Iterable[Process]], ScheduleResult]] = {
        "FCFS (Non-Preemptive)": fcfs,
        "SJF (Non-Preemptive)": sjf_non_preemptive,
        "SRTF / SJF (Preemptive)": srtf,
        "Priority (Non-Preemptive)": priority_non_preemptive,
        "Priority (Preemptive)": priority_preemptive,
    }
    if algorithm_name == "Round Robin":
        return round_robin(processes, quantum)  # type: ignore[arg-type]
    if algorithm_name in dispatch:
        return dispatch[algorithm_name](processes)
    raise ValueError(f"Unknown scheduling algorithm: '{algorithm_name}'.")


def compare_all(
    processes: Iterable[Process],
    quantum: int = 2,
) -> Tuple[List[Dict[str, object]], str]:
    """Run all 6 algorithms on the same processes and identify the best one."""
    q = validate_quantum(quantum)
    results: List[Dict[str, object]] = []

    for name in ALGORITHM_NAMES:
        timeline, updated = run_algorithm(name, processes, quantum=q)
        metrics = calculate_metrics(timeline, updated)
        label = f"Round Robin (Q={q})" if name == "Round Robin" else name
        results.append(
            {
                "algorithm": label,
                "timeline": timeline,
                "processes": updated,
                "metrics": metrics,
            }
        )

    best_entry = min(
        results,
        key=lambda item: (
            item["metrics"]["avg_wt"],  # type: ignore[index]
            item["metrics"]["avg_tat"],  # type: ignore[index]
        ),
    )
    return results, str(best_entry["algorithm"])
