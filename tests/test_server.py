"""Integration tests for the HTTP API server and static web UI serving."""

import json
import os
import sys
import threading
import unittest
import urllib.error
import urllib.request

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from server import create_server


TEXTBOOK_PAYLOAD = [
    {"pid": "P1", "arrival_time": 0, "burst_time": 5, "priority": 2},
    {"pid": "P2", "arrival_time": 1, "burst_time": 3, "priority": 1},
    {"pid": "P3", "arrival_time": 2, "burst_time": 8, "priority": 4},
    {"pid": "P4", "arrival_time": 3, "burst_time": 6, "priority": 3},
]


class TestWebServer(unittest.TestCase):
    """Test suite for server.py endpoints and static index.html delivery."""

    @classmethod
    def setUpClass(cls) -> None:
        """Start an ephemeral ThreadingHTTPServer in a background thread."""
        os.environ["SIMULATOR_QUIET_HTTP"] = "1"
        cls.server = create_server(host="127.0.0.1", port=0)
        cls.port = cls.server.server_address[1]
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        """Shut down the test HTTP server cleanly."""
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=3)

    def _get(self, path: str):
        """Send a GET request and return status code and decoded body text."""
        with urllib.request.urlopen(f"{self.base_url}{path}") as resp:
            return resp.status, resp.read().decode("utf-8")

    def _post_json(self, path: str, data: dict):
        """Send a POST JSON request and return status code and parsed JSON."""
        raw = json.dumps(data).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}{path}",
            data=raw,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            with err:
                return err.code, json.loads(err.read().decode("utf-8"))

    def test_health_and_index_served(self):
        """Verify /api/health returns OK and / serves index.html."""
        status, body = self._get("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["status"], "ok")

        html_status, html_body = self._get("/index.html")
        self.assertEqual(html_status, 200)
        self.assertIn("CPU Scheduling Simulator", html_body)

    def test_api_run_fcfs_and_round_robin(self):
        """Verify /api/run computes exact FCFS and Round Robin results."""
        status, fcfs_data = self._post_json(
            "/api/run",
            {"algorithm": "FCFS (Non-Preemptive)", "processes": TEXTBOOK_PAYLOAD},
        )
        self.assertEqual(status, 200)
        self.assertAlmostEqual(fcfs_data["metrics"]["avg_wt"], 5.75)
        self.assertEqual(fcfs_data["engine"], "python-scheduler")

        rr_status, rr_data = self._post_json(
            "/api/run",
            {"algorithm": "Round Robin", "processes": TEXTBOOK_PAYLOAD, "quantum": 2},
        )
        self.assertEqual(rr_status, 200)
        self.assertAlmostEqual(rr_data["metrics"]["avg_wt"], 9.75)
        self.assertEqual(rr_data["algorithm"], "Round Robin (Q=2)")

    def test_api_compare(self):
        """Verify /api/compare returns all 6 algorithms and picks SRTF as best."""
        status, data = self._post_json(
            "/api/compare",
            {"processes": TEXTBOOK_PAYLOAD, "quantum": 2},
        )
        self.assertEqual(status, 200)
        self.assertEqual(len(data["results"]), 6)
        self.assertIn("SRTF", data["best_algorithm"])

    def test_api_validation_errors(self):
        """Verify invalid quantum or negative inputs return HTTP 400 with error message."""
        status, err_data = self._post_json(
            "/api/run",
            {"algorithm": "Round Robin", "processes": TEXTBOOK_PAYLOAD, "quantum": 0},
        )
        self.assertEqual(status, 400)
        self.assertIn("error", err_data)

        bad_status, bad_data = self._post_json(
            "/api/run",
            {
                "algorithm": "FCFS (Non-Preemptive)",
                "processes": [{"pid": "P1", "arrival_time": -1, "burst_time": 4}],
            },
        )
        self.assertEqual(bad_status, 400)
        self.assertIn("error", bad_data)


if __name__ == "__main__":
    unittest.main()
