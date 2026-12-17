"""Unit tests for Process validation and all CPU scheduling algorithms."""

import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from process import Process, parse_process_inputs, validate_process_list, validate_quantum
from scheduler import (
    calculate_metrics,
    compare_all,
    fcfs,
    priority_non_preemptive,
    priority_preemptive,
    round_robin,
    sjf_non_preemptive,
    srtf,
)


def make_textbook_processes():
    """Return the standard textbook test case: P1(0,5), P2(1,3), P3(2,8), P4(3,6)."""
    return [
        Process("P1", arrival_time=0, burst_time=5, priority=2),
        Process("P2", arrival_time=1, burst_time=3, priority=1),
        Process("P3", arrival_time=2, burst_time=8, priority=4),
        Process("P4", arrival_time=3, burst_time=6, priority=3),
    ]


class TestScheduler(unittest.TestCase):
    """Test suite for scheduling algorithms, metrics, and edge cases."""

    def test_fcfs_hand_verified(self):
        """Verify FCFS timeline and hand-calculated average waiting time (5.75)."""
        timeline, procs = fcfs(make_textbook_processes())
        metrics = calculate_metrics(timeline, procs)

        self.assertEqual(
            timeline,
            [("P1", 0, 5), ("P2", 5, 8), ("P3", 8, 16), ("P4", 16, 22)],
        )
        # Hand calculation: WT = [0, 4, 6, 13] -> Avg WT = 23 / 4 = 5.75
        self.assertEqual([p.waiting_time for p in procs], [0, 4, 6, 13])
        self.assertEqual([p.turnaround_time for p in procs], [5, 7, 14, 19])
        self.assertAlmostEqual(metrics["avg_wt"], 5.75)
        self.assertAlmostEqual(metrics["avg_tat"], 11.25)
        self.assertAlmostEqual(metrics["cpu_utilization"], 100.0)

    def test_sjf_non_preemptive(self):
        """Verify non-preemptive SJF on the textbook example."""
        timeline, procs = sjf_non_preemptive(make_textbook_processes())
        metrics = calculate_metrics(timeline, procs)

        self.assertEqual(
            timeline,
            [("P1", 0, 5), ("P2", 5, 8), ("P4", 8, 14), ("P3", 14, 22)],
        )
        self.assertEqual([p.completion_time for p in procs], [5, 8, 22, 14])
        self.assertAlmostEqual(metrics["avg_wt"], 5.25)

    def test_srtf_preemptive(self):
        """Verify preemptive SRTF on the textbook example."""
        timeline, procs = srtf(make_textbook_processes())
        metrics = calculate_metrics(timeline, procs)

        self.assertEqual(
            timeline,
            [("P1", 0, 1), ("P2", 1, 4), ("P1", 4, 8), ("P4", 8, 14), ("P3", 14, 22)],
        )
        self.assertEqual([p.completion_time for p in procs], [8, 4, 22, 14])
        self.assertEqual([p.response_time for p in procs], [0, 0, 12, 5])
        self.assertAlmostEqual(metrics["avg_wt"], 5.0)

    def test_priority_non_preemptive(self):
        """Verify non-preemptive Priority scheduling (lower number = higher priority)."""
        timeline, procs = priority_non_preemptive(make_textbook_processes())
        metrics = calculate_metrics(timeline, procs)

        self.assertEqual(
            timeline,
            [("P1", 0, 5), ("P2", 5, 8), ("P4", 8, 14), ("P3", 14, 22)],
        )
        self.assertEqual([p.waiting_time for p in procs], [0, 4, 12, 5])
        self.assertAlmostEqual(metrics["avg_wt"], 5.25)

    def test_priority_preemptive(self):
        """Verify preemptive Priority scheduling (lower number = higher priority)."""
        timeline, procs = priority_preemptive(make_textbook_processes())
        metrics = calculate_metrics(timeline, procs)

        self.assertEqual(
            timeline,
            [("P1", 0, 1), ("P2", 1, 4), ("P1", 4, 8), ("P4", 8, 14), ("P3", 14, 22)],
        )
        self.assertEqual([p.waiting_time for p in procs], [3, 0, 12, 5])
        self.assertAlmostEqual(metrics["avg_wt"], 5.0)

    def test_round_robin(self):
        """Verify Round Robin with quantum=2 on the textbook example."""
        timeline, procs = round_robin(make_textbook_processes(), quantum=2)
        metrics = calculate_metrics(timeline, procs)

        self.assertEqual(
            timeline,
            [
                ("P1", 0, 2),
                ("P2", 2, 4),
                ("P3", 4, 6),
                ("P1", 6, 8),
                ("P4", 8, 10),
                ("P2", 10, 11),
                ("P3", 11, 13),
                ("P1", 13, 14),
                ("P4", 14, 16),
                ("P3", 16, 18),
                ("P4", 18, 20),
                ("P3", 20, 22),
            ],
        )
        self.assertEqual([p.completion_time for p in procs], [14, 11, 22, 20])
        self.assertEqual([p.waiting_time for p in procs], [9, 7, 12, 11])
        self.assertEqual([p.response_time for p in procs], [0, 1, 2, 5])
        self.assertAlmostEqual(metrics["avg_wt"], 9.75)

    def test_idle_time_handling(self):
        """Verify CPU Idle blocks appear at startup and between separated arrivals."""
        procs_input = [
            Process("P1", arrival_time=2, burst_time=3, priority=1),
            Process("P2", arrival_time=8, burst_time=2, priority=1),
        ]
        for algo in (fcfs, sjf_non_preemptive, srtf, priority_non_preemptive, priority_preemptive):
            timeline, procs = algo(procs_input)
            self.assertEqual(timeline, [("Idle", 0, 2), ("P1", 2, 5), ("Idle", 5, 8), ("P2", 8, 10)])
            metrics = calculate_metrics(timeline, procs)
            self.assertAlmostEqual(metrics["cpu_utilization"], 50.0)
            self.assertAlmostEqual(metrics["throughput"], 0.2)

        rr_timeline, _ = round_robin(procs_input, quantum=2)
        self.assertEqual(rr_timeline, [("Idle", 0, 2), ("P1", 2, 5), ("Idle", 5, 8), ("P2", 8, 10)])

    def test_tie_breaking_arrival_then_pid(self):
        """Verify ties are broken by arrival time first, then by PID."""
        procs_input = [
            Process("P10", arrival_time=0, burst_time=4, priority=1),
            Process("P2", arrival_time=0, burst_time=4, priority=1),
            Process("P1", arrival_time=1, burst_time=4, priority=1),
        ]
        timeline, _ = sjf_non_preemptive(procs_input)
        # At t=0, P2 and P10 tie on BT=4 and AT=0 -> P2 runs before P10.
        # At t=4, P10 (AT=0) beats P1 (AT=1) on arrival time.
        self.assertEqual(timeline, [("P2", 0, 4), ("P10", 4, 8), ("P1", 8, 12)])

    def test_invalid_inputs(self):
        """Verify invalid process fields, duplicate PIDs, and bad quantum values raise ValueError."""
        with self.assertRaises(ValueError):
            Process("", arrival_time=0, burst_time=3)
        with self.assertRaises(ValueError):
            Process("P1", arrival_time=-1, burst_time=3)
        with self.assertRaises(ValueError):
            Process("P1", arrival_time=0, burst_time=0)
        with self.assertRaises(ValueError):
            Process("P1", arrival_time=0, burst_time=3, priority=-2)
        with self.assertRaises(ValueError):
            parse_process_inputs("P1", "", "4", "1")
        with self.assertRaises(ValueError):
            validate_process_list([])
        with self.assertRaises(ValueError):
            validate_process_list([Process("P1", 0, 2), Process("P1", 1, 3)])
        with self.assertRaises(ValueError):
            validate_quantum(0)
        with self.assertRaises(ValueError):
            validate_quantum(-3)
        with self.assertRaises(ValueError):
            round_robin(make_textbook_processes(), quantum=0)

    def test_compare_all(self):
        """Verify compare_all returns 6 algorithm results and identifies the best one."""
        results, best = compare_all(make_textbook_processes(), quantum=2)
        self.assertEqual(len(results), 6)
        self.assertIn("SRTF", best)


if __name__ == "__main__":
    unittest.main()
