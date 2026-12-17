# CPU Scheduling Simulator

A modular Operating Systems mini project for simulating and comparing classic CPU scheduling algorithms, featuring both a **Python Tkinter + Matplotlib desktop app** and a **production-ready Web UI (`index.html`)** with Python API connectivity and a built-in **browser backup simulation engine**. Designed for the **Process Management / CPU Scheduling** unit.

---

## Features

- **6 Classic CPU Scheduling Algorithms**:
  1. First-Come, First-Served (FCFS — Non-Preemptive)
  2. Shortest Job First (SJF — Non-Preemptive)
  3. Shortest Remaining Time First (SRTF — Preemptive SJF)
  4. Priority Scheduling (Non-Preemptive; lower number = higher priority)
  5. Priority Scheduling (Preemptive; lower number = higher priority)
  6. Round Robin (User-defined Time Quantum)
- **Interactive Process Table**: Add and remove processes (`PID`, `Arrival Time`, `Burst Time`, `Priority`) with built-in input validation.
- **Dynamic Quantum Field**: Time Quantum input appears only when **Round Robin** is selected.
- **Colour-Coded Gantt Chart**: Distinct colour per process, hatched **Idle** intervals when no process is ready, and x-axis ticks at every context switch.
- **Detailed Process Metrics & Summary**:
  - Per-process **Completion Time (CT)**, **Turnaround Time (TAT)**, **Waiting Time (WT)**, and **Response Time (RT)**.
  - Overall **Average WT**, **Average TAT**, **Average RT**, **CPU Utilization (%)**, and **Throughput**.
- **Compare All Mode**: Runs all 6 algorithms on the same input, plots a grouped bar chart of **Avg WT** vs **Avg TAT**, and highlights the best-performing algorithm.
- **Utilities**: **Load Sample Data** (textbook example), **Clear**, and **Export Results to CSV**.
- **Web UI (`index.html`) + Backup Simulations**:
  - Works out-of-the-box statically (e.g., on GitHub Pages or `file://`) using the built-in browser JS backup simulation engine, or connects automatically to `server.py` (`/api/health`, `/api/run`, `/api/compare`) powered by `scheduler.py`.
  - Includes preset backup scenarios and local snapshot save/restore via `localStorage`.

---

## Project Structure

```text
cpu-scheduler-simulator/
├── index.html             # Web UI (SVG Gantt/comparison charts + backup JS engine)
├── server.py              # Standard-library HTTP server connecting Web UI to scheduler.py
├── main.py                # Starts the Tkinter GUI
├── process.py             # Process dataclass and input validation
├── scheduler.py           # All 6 scheduling algorithms and metric calculations
├── gantt.py               # Matplotlib Gantt and comparison bar chart builders
├── gui.py                 # Tkinter user interface
├── tests/
│   ├── test_scheduler.py  # Unit tests for all algorithms and edge cases
│   └── test_server.py     # Integration tests for server.py API endpoints
├── requirements.txt       # Project dependencies (matplotlib)
└── README.md              # Documentation and Viva Q&A
```

---

## How to Install and Run

### Prerequisites
- **Python 3.10+** with **Tkinter** (included with standard Windows/macOS Python installers; on Debian/Ubuntu install `python3-tk`).

### Setup & Launch

1. Open a terminal inside the `cpu-scheduler-simulator/` directory:
   ```bash
   cd cpu-scheduler-simulator
   ```
2. (Optional) Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # Linux / macOS:
   source .venv/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. **Run the Desktop GUI**:
   ```bash
   python main.py
   ```
5. **Run the Web UI with Python API backend** (or open `index.html` directly / host on GitHub Pages for offline backup mode):
   ```bash
   python server.py
   # Open http://127.0.0.1:8000 in your browser
   ```
6. **Run the unit & server tests**:
   ```bash
   python -m unittest discover -s tests -v
   ```

---

## Screenshots

> Add screenshots of your running simulator here after capturing them on your machine:
>
> - **Main Window & Gantt Chart**: `screenshots/gantt_view.png`
> - **Compare All Bar Chart**: `screenshots/compare_view.png`

---

## Scheduling Formulas & Algorithms Explained

### Core Formulas
- **Turnaround Time (TAT)** = `Completion Time - Arrival Time`
- **Waiting Time (WT)** = `Turnaround Time - Burst Time`
- **Response Time (RT)** = `First CPU Time - Arrival Time`
- **CPU Utilization (%)** = `(Total Busy Time / Total Schedule Time) × 100`
- **Throughput** = `Number of Processes / Total Schedule Time`

### Algorithms
1. **FCFS (Non-Preemptive)**: Executes processes strictly in arrival order (ties broken by PID). Simple and starvation-free, but suffers from the *convoy effect* when a long process arrives before short ones.
2. **SJF (Non-Preemptive)**: Selects the arrived process with the smallest burst time. Provably optimal for minimizing average waiting time among non-preemptive algorithms, though long jobs may starve.
3. **SRTF (Preemptive SJF)**: Preempts the running process whenever a newly arrived process has a strictly shorter remaining burst time. Achieves the lowest possible average waiting time.
4. **Priority (Non-Preemptive)**: Picks the arrived process with the highest priority (smallest priority integer). Runs it until completion.
5. **Priority (Preemptive)**: Preempts the running process if a newly arrived process has a strictly higher priority (smaller priority integer).
6. **Round Robin (RR)**: Gives each ready process a fixed **Time Quantum (Q)** in FIFO order. Prevents starvation and provides good response time for interactive systems.

### Tie-Breaking & Edge Cases
- **CPU Idle Time**: When no process has arrived at the current clock time, the simulator inserts an `"Idle"` block until the next arrival.
- **Tie-Breaking**: Ties on burst time, remaining time, or priority are broken first by **Arrival Time**, then by **PID**.

---

## Sample Input and Output

Using the textbook dataset (**Load Sample Data**):

| PID | Arrival Time (AT) | Burst Time (BT) | Priority |
|-----|-------------------|-----------------|----------|
| P1  | 0                 | 5               | 2        |
| P2  | 1                 | 3               | 1        |
| P3  | 2                 | 8               | 4        |
| P4  | 3                 | 6               | 3        |

### Sample Output — FCFS (Non-Preemptive)
**Gantt Chart**: `| P1 (0–5) | P2 (5–8) | P3 (8–16) | P4 (16–22) |`

| PID | CT | TAT | WT | RT |
|-----|----|-----|----|----|
| P1  | 5  | 5   | 0  | 0  |
| P2  | 8  | 7   | 4  | 4  |
| P3  | 16 | 14  | 6  | 6  |
| P4  | 22 | 19  | 13 | 13 |

- **Average Waiting Time**: `(0 + 4 + 6 + 13) / 4 = 5.75`
- **Average Turnaround Time**: `(5 + 7 + 14 + 19) / 4 = 11.25`
- **Average Response Time**: `5.75`
- **CPU Utilization**: `100.00%`
- **Throughput**: `0.1818 processes/unit time`

### Sample Comparison (Quantum = 2 for Round Robin)
- **SRTF / SJF (Preemptive)**: Avg WT = `5.00`, Avg TAT = `10.50` *(Best)*
- **Priority (Preemptive)**: Avg WT = `5.00`, Avg TAT = `10.50`
- **SJF (Non-Preemptive)**: Avg WT = `5.25`, Avg TAT = `10.75`
- **Priority (Non-Preemptive)**: Avg WT = `5.25`, Avg TAT = `10.75`
- **FCFS (Non-Preemptive)**: Avg WT = `5.75`, Avg TAT = `11.25`
- **Round Robin (Q=2)**: Avg WT = `9.75`, Avg TAT = `15.25`

---

## Viva Q&A (10 Likely Questions)

1. **What is the difference between Preemptive and Non-Preemptive scheduling?**
   - *Non-preemptive* scheduling allows a process to keep the CPU until it finishes or blocks. *Preemptive* scheduling can interrupt a running process mid-execution when a higher-priority/shorter process arrives or its time quantum expires.
2. **What is the difference between Waiting Time and Response Time?**
   - *Waiting Time* is the total time a process spends waiting in the ready queue (`TAT - BT`). *Response Time* is the time from process arrival until it gets the CPU for the **first time** (`First Start Time - AT`). For non-preemptive algorithms, `WT == RT`.
3. **What is the Convoy Effect in FCFS?**
   - When a long CPU-bound process arrives first, several short processes get stuck waiting behind it, causing high average waiting time and poor device utilization.
4. **Why is SJF optimal, and what is its main limitation?**
   - SJF minimizes average waiting time for a given set of processes because executing shorter jobs first reduces the waiting time of all subsequent processes. Its limitation is that exact future CPU burst times cannot be known in advance and must be estimated (e.g., via exponential averaging), and long processes can suffer **starvation**.
5. **What is Starvation, and how is it solved?**
   - *Starvation* (indefinite blocking) occurs in SJF, SRTF, and Priority scheduling when low-priority or long-burst processes wait indefinitely because higher-priority/shorter processes keep arriving. It is solved by **Aging**, which gradually increases the priority of waiting processes over time.
6. **How does the Time Quantum affect Round Robin performance?**
   - If the quantum is **too large**, Round Robin degrades into **FCFS**. If it is **too small**, excessive **context switching** overhead reduces effective CPU throughput. Practically, the quantum should be large compared to context-switch time while keeping interactive response fast.
7. **Why does CPU Utilization drop below 100% in some schedules?**
   - If all currently arrived processes finish before the next process arrives, the CPU enters an **Idle** state. CPU utilization equals `Busy Time / Total Time × 100%`.
8. **How are ties broken in your simulator?**
   - When two ready processes have the same selection key (e.g., equal burst time or equal priority), the simulator breaks ties by **earliest Arrival Time**, and if still tied, by **Process ID (PID)**.
9. **What happens during a Context Switch?**
   - The OS saves the current process's state (registers, program counter, memory map) into its **Process Control Block (PCB)** and loads the saved state of the next scheduled process.
10. **Which scheduling algorithm would you choose for a time-sharing (interactive) OS vs. a batch system?**
    - **Time-sharing / interactive OS**: **Round Robin** (or multilevel feedback queue), because it guarantees bounded response time and fairness. **Batch system**: **SJF / SRTF**, because maximizing throughput and minimizing average waiting/turnaround time matters more than immediate response.
