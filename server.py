"""Lightweight standard-library HTTP server connecting index.html to scheduler.py."""

from functools import partial
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from typing import Any, Dict, List, Tuple

from process import Process, validate_quantum
from scheduler import calculate_metrics, compare_all, run_algorithm

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))


def _serialize_process(proc: Process) -> Dict[str, Any]:
    """Convert a Process instance into a JSON-serializable dictionary."""
    return {
        "pid": proc.pid,
        "arrival_time": proc.arrival_time,
        "burst_time": proc.burst_time,
        "priority": proc.priority,
        "remaining_time": proc.remaining_time,
        "start_time": proc.start_time,
        "completion_time": proc.completion_time,
        "waiting_time": proc.waiting_time,
        "turnaround_time": proc.turnaround_time,
        "response_time": proc.response_time,
    }


def _parse_processes_payload(raw_list: Any) -> List[Process]:
    """Validate and convert JSON process objects into Process instances."""
    if not isinstance(raw_list, list) or not raw_list:
        raise ValueError("Request must include a non-empty 'processes' array.")

    processes: List[Process] = []
    for idx, item in enumerate(raw_list, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"Process entry #{idx} must be an object.")
        try:
            pid = str(item["pid"]).strip()
            arrival = int(item["arrival_time"])
            burst = int(item["burst_time"])
            priority = int(item.get("priority", 0))
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(
                f"Invalid fields in process entry #{idx}: {exc}"
            ) from exc

        processes.append(
            Process(
                pid=pid,
                arrival_time=arrival,
                burst_time=burst,
                priority=priority,
            )
        )
    return processes


def handle_run_request(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Run a single scheduling algorithm from a parsed JSON request payload."""
    processes = _parse_processes_payload(payload.get("processes"))
    algorithm = str(payload.get("algorithm", "")).strip()
    if not algorithm:
        raise ValueError("Field 'algorithm' is required.")

    quantum = None
    if algorithm == "Round Robin":
        quantum = validate_quantum(payload.get("quantum"))

    timeline, updated_procs = run_algorithm(algorithm, processes, quantum=quantum)
    metrics = calculate_metrics(timeline, updated_procs)
    display_algo = (
        f"Round Robin (Q={quantum})" if algorithm == "Round Robin" else algorithm
    )
    return {
        "algorithm": display_algo,
        "timeline": [
            {"pid": label, "start": start, "end": end}
            for label, start, end in timeline
        ],
        "processes": [_serialize_process(p) for p in updated_procs],
        "metrics": metrics,
        "engine": "python-scheduler",
    }


def handle_compare_request(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Run all 6 scheduling algorithms and return comparison metrics."""
    processes = _parse_processes_payload(payload.get("processes"))
    quantum = validate_quantum(payload.get("quantum", 2))
    results, best_algorithm = compare_all(processes, quantum=quantum)

    serialized_results = [
        {
            "algorithm": entry["algorithm"],
            "metrics": entry["metrics"],
            "timeline": [
                {"pid": label, "start": start, "end": end}
                for label, start, end in entry["timeline"]  # type: ignore[attr-defined]
            ],
        }
        for entry in results
    ]
    return {
        "results": serialized_results,
        "best_algorithm": best_algorithm,
        "engine": "python-scheduler",
    }


class SimulatorRequestHandler(SimpleHTTPRequestHandler):
    """HTTP request handler serving static web UI files and scheduling JSON APIs."""

    def _send_json(self, status_code: int, body: Dict[str, Any]) -> None:
        """Write a JSON response with CORS headers for local development."""
        encoded = json.dumps(body).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(encoded)

    def _read_json_body(self) -> Dict[str, Any]:
        """Read and decode the JSON request body safely."""
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError as exc:
            raise ValueError("Invalid Content-Length header.") from exc

        if length <= 0 or length > 1_048_576:
            raise ValueError("Request body is empty or exceeds 1 MB limit.")

        raw_bytes = self.rfile.read(length)
        try:
            parsed = json.loads(raw_bytes.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("Request body must be valid JSON.") from exc

        if not isinstance(parsed, dict):
            raise ValueError("JSON payload must be an object.")
        return parsed

    def do_OPTIONS(self) -> None:
        """Handle CORS preflight requests."""
        self.send_response(HTTPStatus.NO_CONTENT)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self) -> None:
        """Serve health endpoint or static files from the project root."""
        if self.path == "/api/health":
            self._send_json(
                HTTPStatus.OK,
                {"status": "ok", "engine": "python-scheduler"},
            )
            return
        super().do_GET()

    def do_POST(self) -> None:
        """Dispatch /api/run and /api/compare JSON simulation endpoints."""
        try:
            payload = self._read_json_body()
            if self.path == "/api/run":
                result = handle_run_request(payload)
                self._send_json(HTTPStatus.OK, result)
            elif self.path == "/api/compare":
                result = handle_compare_request(payload)
                self._send_json(HTTPStatus.OK, result)
            else:
                self._send_json(
                    HTTPStatus.NOT_FOUND,
                    {"error": f"Unknown API endpoint: {self.path}"},
                )
        except ValueError as err:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(err)})
        except Exception as err:  # pragma: no cover - defensive fallback
            self._send_json(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                {"error": f"Server error: {err}"},
            )

    def log_message(self, format: str, *args: Any) -> None:
        """Suppress noisy console request logging during automated tests."""
        if os.environ.get("SIMULATOR_QUIET_HTTP") == "1":
            return
        super().log_message(format, *args)


def create_server(host: str = "127.0.0.1", port: int = 8000) -> ThreadingHTTPServer:
    """Create and configure a ThreadingHTTPServer serving the project root."""
    handler = partial(SimulatorRequestHandler, directory=ROOT_DIR)
    return ThreadingHTTPServer((host, port), handler)


def run_server(host: str = "127.0.0.1", port: int = 8000) -> Tuple[str, int]:
    """Start the HTTP server and serve until KeyboardInterrupt."""
    server = create_server(host=host, port=port)
    actual_host, actual_port = server.server_address[:2]
    print(f"CPU Scheduling Simulator Web UI running at http://{actual_host}:{actual_port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down web server...")
    finally:
        server.server_close()
    return str(actual_host), int(actual_port)


if __name__ == "__main__":
    run_server()
