"""Process data model and input validation utilities for the CPU Scheduling Simulator."""

from dataclasses import dataclass
from typing import Iterable, List, Optional


@dataclass
class Process:
    """Represents a single OS process and its scheduling metrics."""

    pid: str
    arrival_time: int
    burst_time: int
    priority: int = 0
    remaining_time: int = 0
    start_time: Optional[int] = None
    completion_time: Optional[int] = None
    waiting_time: int = 0
    turnaround_time: int = 0
    response_time: int = 0

    def __post_init__(self) -> None:
        """Validate process fields and initialize remaining_time."""
        self.pid = str(self.pid).strip()
        if not self.pid:
            raise ValueError("Process ID (PID) cannot be empty.")
        if self.pid.lower() == "idle":
            raise ValueError("Process ID cannot be 'Idle' (reserved for CPU idle state).")
        if self.arrival_time < 0:
            raise ValueError(f"Arrival time for {self.pid} cannot be negative.")
        if self.burst_time <= 0:
            raise ValueError(f"Burst time for {self.pid} must be greater than 0.")
        if self.priority < 0:
            raise ValueError(f"Priority for {self.pid} cannot be negative.")

        self.remaining_time = self.burst_time

    def clone(self) -> "Process":
        """Return a fresh copy of this process with reset scheduling metrics."""
        return Process(
            pid=self.pid,
            arrival_time=self.arrival_time,
            burst_time=self.burst_time,
            priority=self.priority,
        )


def parse_process_inputs(
    pid_text: str,
    arrival_text: str,
    burst_text: str,
    priority_text: str = "0",
) -> Process:
    """Parse raw string inputs from a UI or form into a validated Process."""
    pid = pid_text.strip()
    if not pid:
        raise ValueError("PID field cannot be empty.")
    if not arrival_text.strip():
        raise ValueError("Arrival Time field cannot be empty.")
    if not burst_text.strip():
        raise ValueError("Burst Time field cannot be empty.")
    if not priority_text.strip():
        raise ValueError("Priority field cannot be empty.")

    try:
        arrival = int(arrival_text.strip())
    except ValueError as exc:
        raise ValueError("Arrival Time must be an integer.") from exc

    try:
        burst = int(burst_text.strip())
    except ValueError as exc:
        raise ValueError("Burst Time must be an integer.") from exc

    try:
        priority = int(priority_text.strip())
    except ValueError as exc:
        raise ValueError("Priority must be an integer.") from exc

    return Process(
        pid=pid,
        arrival_time=arrival,
        burst_time=burst,
        priority=priority,
    )


def validate_process_list(processes: Iterable[Process]) -> List[Process]:
    """Validate a collection of processes and return fresh cloned copies."""
    process_list = list(processes)
    if not process_list:
        raise ValueError("Process list cannot be empty. Add at least one process.")

    seen_pids = set()
    cloned: List[Process] = []
    for proc in process_list:
        if proc.pid in seen_pids:
            raise ValueError(f"Duplicate PID found: '{proc.pid}'. PIDs must be unique.")
        seen_pids.add(proc.pid)
        cloned.append(proc.clone())

    return cloned


def validate_quantum(quantum_value: object) -> int:
    """Validate and return a positive integer time quantum for Round Robin."""
    if quantum_value is None or str(quantum_value).strip() == "":
        raise ValueError("Time quantum cannot be empty.")
    try:
        quantum = int(str(quantum_value).strip())
    except ValueError as exc:
        raise ValueError("Time quantum must be a positive integer.") from exc
    if quantum <= 0:
        raise ValueError("Time quantum must be greater than 0.")
    return quantum
