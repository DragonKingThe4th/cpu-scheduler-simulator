"""Tkinter graphical user interface for the CPU Scheduling Simulator."""

import csv
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Dict, List, Optional

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from gantt import create_comparison_figure, create_gantt_figure
from process import Process, parse_process_inputs, validate_quantum
from scheduler import ALGORITHM_NAMES, calculate_metrics, compare_all, run_algorithm

THEME = {
    "bg": "#eef2ff",
    "card_bg": "#ffffff",
    "card_border": "#c7d2fe",
    "header_bg": "#1e1b4b",
    "header_fg": "#ffffff",
    "header_sub": "#a5b4fc",
    "table_head_bg": "#312e81",
    "table_head_fg": "#ffffff",
    "row_even": "#ffffff",
    "row_odd": "#eef2ff",
    "text": "#1e293b",
    "muted": "#64748b",
}


class SchedulerApp:
    """Main Tkinter application window for simulating CPU scheduling algorithms."""

    def __init__(self, root: tk.Tk) -> None:
        """Initialize the GUI layout, state variables, and widgets."""
        self.root = root
        self.root.title("CPU Scheduling Simulator - Operating Systems Mini Project")
        self.root.geometry("1160x820")
        self.root.minsize(980, 700)
        self.root.configure(bg=THEME["bg"])

        self.processes: List[Process] = []
        self.last_results: List[Process] = []
        self.last_metrics: Optional[Dict[str, float]] = None
        self.last_algorithm: str = ""
        self.last_comparison: List[Dict[str, object]] = []
        self.last_best_algorithm: str = ""

        self.gantt_canvas: Optional[FigureCanvasTkAgg] = None
        self.compare_canvas: Optional[FigureCanvasTkAgg] = None
        self.metric_value_vars: Dict[str, tk.StringVar] = {}

        self._configure_styles()
        self._build_layout()
        self._on_algorithm_changed()

    def _configure_styles(self) -> None:
        """Configure colorful ttk styles for notebooks, tables, and frames."""
        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")

        style.configure("App.TFrame", background=THEME["bg"])
        style.configure("Card.TFrame", background=THEME["card_bg"])

        style.configure(
            "Treeview",
            background=THEME["row_even"],
            foreground=THEME["text"],
            fieldbackground=THEME["row_even"],
            rowheight=26,
            font=("Segoe UI", 9),
            borderwidth=0,
        )
        style.configure(
            "Treeview.Heading",
            background=THEME["table_head_bg"],
            foreground=THEME["table_head_fg"],
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            padding=(6, 5),
        )
        style.map(
            "Treeview.Heading",
            background=[("active", "#4338ca")],
        )
        style.map(
            "Treeview",
            background=[("selected", "#2563eb")],
            foreground=[("selected", "#ffffff")],
        )

        style.configure(
            "TNotebook",
            background=THEME["bg"],
            borderwidth=0,
        )
        style.configure(
            "TNotebook.Tab",
            background="#c7d2fe",
            foreground="#1e1b4b",
            font=("Segoe UI", 10, "bold"),
            padding=(16, 7),
            borderwidth=0,
        )
        style.map(
            "TNotebook.Tab",
            background=[("selected", "#2563eb"), ("active", "#818cf8")],
            foreground=[("selected", "#ffffff"), ("active", "#ffffff")],
        )

        style.configure(
            "TCombobox",
            fieldbackground="#ffffff",
            background="#e0e7ff",
            foreground=THEME["text"],
            padding=4,
        )

    def _make_button(
        self,
        parent: tk.Widget,
        text: str,
        command,
        bg: str,
        hover_bg: str,
        fg: str = "#ffffff",
        width: Optional[int] = None,
    ) -> tk.Button:
        """Create a flat, colorful button with hover color feedback."""
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg=fg,
            activebackground=hover_bg,
            activeforeground=fg,
            relief=tk.FLAT,
            bd=0,
            padx=12,
            pady=6,
            font=("Segoe UI", 9, "bold"),
            cursor="hand2",
        )
        if width is not None:
            btn.configure(width=width)
        btn.bind("<Enter>", lambda _e: btn.configure(bg=hover_bg))
        btn.bind("<Leave>", lambda _e: btn.configure(bg=bg))
        return btn

    def _make_card(self, parent: tk.Widget, title: str, accent: str) -> tk.Frame:
        """Create a white card container with a colored top accent bar and title."""
        outer = tk.Frame(
            parent,
            bg=THEME["card_bg"],
            highlightbackground=THEME["card_border"],
            highlightthickness=1,
        )
        strip = tk.Frame(outer, bg=accent, height=4)
        strip.pack(fill=tk.X)

        title_lbl = tk.Label(
            outer,
            text=title,
            bg=THEME["card_bg"],
            fg=accent,
            font=("Segoe UI", 10, "bold"),
            anchor=tk.W,
            padx=10,
            pady=5,
        )
        title_lbl.pack(fill=tk.X)

        body = tk.Frame(outer, bg=THEME["card_bg"], padx=10, pady=8)
        body.pack(fill=tk.BOTH, expand=True)
        outer._body = body  # type: ignore[attr-defined]
        return outer

    def _build_layout(self) -> None:
        """Build the colorful top header, input/control cards, and output tabs."""
        header_bar = tk.Frame(self.root, bg=THEME["header_bg"], padx=18, pady=12)
        header_bar.pack(fill=tk.X)

        tk.Label(
            header_bar,
            text="CPU Scheduling Simulator",
            bg=THEME["header_bg"],
            fg=THEME["header_fg"],
            font=("Segoe UI", 16, "bold"),
        ).pack(side=tk.LEFT)

        tk.Label(
            header_bar,
            text="Operating Systems  |  Process Management",
            bg="#312e81",
            fg=THEME["header_sub"],
            font=("Segoe UI", 9, "bold"),
            padx=10,
            pady=4,
        ).pack(side=tk.RIGHT)

        main_frame = tk.Frame(self.root, bg=THEME["bg"], padx=14, pady=12)
        main_frame.pack(fill=tk.BOTH, expand=True)

        top_pane = tk.Frame(main_frame, bg=THEME["bg"])
        top_pane.pack(fill=tk.X, pady=(0, 12))

        self._build_input_section(top_pane)
        self._build_control_section(top_pane)

        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        self.single_tab = tk.Frame(self.notebook, bg=THEME["bg"], padx=4, pady=8)
        self.compare_tab = tk.Frame(self.notebook, bg=THEME["bg"], padx=4, pady=8)
        self.notebook.add(self.single_tab, text="Gantt Chart & Results")
        self.notebook.add(self.compare_tab, text="Compare All Algorithms")

        self._build_single_tab()
        self._build_compare_tab()

    def _build_input_section(self, parent: tk.Frame) -> None:
        """Create process input fields and the zebra-striped process table."""
        card = self._make_card(parent, "Process Input", accent="#2563eb")
        card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 12))
        body = card._body  # type: ignore[attr-defined]

        form_row = tk.Frame(body, bg=THEME["card_bg"])
        form_row.pack(fill=tk.X, pady=(0, 8))

        self.pid_var = tk.StringVar(value="P1")
        self.arrival_var = tk.StringVar(value="0")
        self.burst_var = tk.StringVar(value="1")
        self.priority_var = tk.StringVar(value="1")

        fields = [
            ("PID:", self.pid_var, 7),
            ("Arrival:", self.arrival_var, 7),
            ("Burst:", self.burst_var, 7),
            ("Priority (lower=higher):", self.priority_var, 7),
        ]
        for label_text, var, width in fields:
            tk.Label(
                form_row,
                text=label_text,
                bg=THEME["card_bg"],
                fg=THEME["text"],
                font=("Segoe UI", 9, "bold"),
            ).pack(side=tk.LEFT, padx=(0, 4))
            entry = tk.Entry(
                form_row,
                textvariable=var,
                width=width,
                bg="#f8fafc",
                fg=THEME["text"],
                relief=tk.SOLID,
                bd=1,
                font=("Segoe UI", 9),
            )
            entry.pack(side=tk.LEFT, padx=(0, 10), ipady=3)

        self._make_button(
            form_row,
            "Add Process",
            self.add_process,
            bg="#10b981",
            hover_bg="#059669",
        ).pack(side=tk.LEFT, padx=(0, 6))
        self._make_button(
            form_row,
            "Remove Selected",
            self.remove_selected,
            bg="#f43f5e",
            hover_bg="#e11d48",
        ).pack(side=tk.LEFT)

        table_wrap = tk.Frame(body, bg=THEME["card_bg"])
        table_wrap.pack(fill=tk.BOTH, expand=True)

        columns = ("pid", "arrival", "burst", "priority")
        self.input_tree = ttk.Treeview(
            table_wrap,
            columns=columns,
            show="headings",
            height=5,
            selectmode="extended",
        )
        self.input_tree.tag_configure("even", background=THEME["row_even"])
        self.input_tree.tag_configure("odd", background=THEME["row_odd"])

        for col, heading in [
            ("pid", "PID"),
            ("arrival", "Arrival Time"),
            ("burst", "Burst Time"),
            ("priority", "Priority"),
        ]:
            self.input_tree.heading(col, text=heading)
            self.input_tree.column(col, width=100, anchor=tk.CENTER)

        scrollbar = ttk.Scrollbar(
            table_wrap, orient=tk.VERTICAL, command=self.input_tree.yview
        )
        self.input_tree.configure(yscrollcommand=scrollbar.set)
        self.input_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    def _build_control_section(self, parent: tk.Frame) -> None:
        """Create algorithm selector, conditional quantum input, and action buttons."""
        card = self._make_card(parent, "Simulation Controls", accent="#7c3aed")
        card.pack(side=tk.RIGHT, fill=tk.Y)
        body = card._body  # type: ignore[attr-defined]

        algo_row = tk.Frame(body, bg=THEME["card_bg"])
        algo_row.pack(fill=tk.X, pady=(0, 8))
        tk.Label(
            algo_row,
            text="Algorithm:",
            bg=THEME["card_bg"],
            fg=THEME["text"],
            font=("Segoe UI", 9, "bold"),
        ).pack(side=tk.LEFT, padx=(0, 6))

        self.algorithm_var = tk.StringVar(value=ALGORITHM_NAMES[0])
        self.algo_dropdown = ttk.Combobox(
            algo_row,
            textvariable=self.algorithm_var,
            values=ALGORITHM_NAMES,
            state="readonly",
            width=24,
        )
        self.algo_dropdown.pack(side=tk.LEFT)
        self.algo_dropdown.bind("<<ComboboxSelected>>", self._on_algorithm_changed)

        # Quantum row is shown only when Round Robin is selected.
        self.quantum_row = tk.Frame(body, bg=THEME["card_bg"])
        self.quantum_var = tk.StringVar(value="2")
        tk.Label(
            self.quantum_row,
            text="Time Quantum:",
            bg=THEME["card_bg"],
            fg="#7c3aed",
            font=("Segoe UI", 9, "bold"),
        ).pack(side=tk.LEFT, padx=(0, 6))
        tk.Entry(
            self.quantum_row,
            textvariable=self.quantum_var,
            width=10,
            bg="#f5f3ff",
            fg=THEME["text"],
            relief=tk.SOLID,
            bd=1,
            font=("Segoe UI", 9, "bold"),
        ).pack(side=tk.LEFT, ipady=2)

        btn_grid = tk.Frame(body, bg=THEME["card_bg"])
        btn_grid.pack(fill=tk.X, pady=(4, 0))

        self._make_button(
            btn_grid, "Run", self.run_simulation, bg="#2563eb", hover_bg="#1d4ed8", width=16
        ).grid(row=0, column=0, padx=4, pady=4, sticky=tk.EW)

        self._make_button(
            btn_grid,
            "Compare All",
            self.run_compare_all,
            bg="#7c3aed",
            hover_bg="#6d28d9",
            width=16,
        ).grid(row=0, column=1, padx=4, pady=4, sticky=tk.EW)

        self._make_button(
            btn_grid,
            "Load Sample Data",
            self.load_sample_data,
            bg="#f59e0b",
            hover_bg="#d97706",
            fg="#111827",
            width=16,
        ).grid(row=1, column=0, padx=4, pady=4, sticky=tk.EW)

        self._make_button(
            btn_grid, "Clear", self.clear_all, bg="#64748b", hover_bg="#475569", width=16
        ).grid(row=1, column=1, padx=4, pady=4, sticky=tk.EW)

        self._make_button(
            btn_grid,
            "Export Results to CSV",
            self.export_to_csv,
            bg="#0d9488",
            hover_bg="#0f766e",
        ).grid(row=2, column=0, columnspan=2, padx=4, pady=(6, 0), sticky=tk.EW)

    def _build_single_tab(self) -> None:
        """Build the Gantt chart card, results table card, and KPI metric cards."""
        gantt_card = self._make_card(self.single_tab, "Gantt Chart", accent="#0891b2")
        gantt_card.pack(fill=tk.X, pady=(0, 10))
        self.gantt_container = gantt_card._body  # type: ignore[attr-defined]

        self.gantt_placeholder = tk.Label(
            self.gantt_container,
            text="Add processes (or click 'Load Sample Data') and press 'Run' to view the Gantt chart.",
            bg="#f8fafc",
            fg=THEME["muted"],
            font=("Segoe UI", 10),
            pady=24,
        )
        self.gantt_placeholder.pack(fill=tk.X)

        results_card = self._make_card(self.single_tab, "Process Results", accent="#2563eb")
        results_card.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        results_body = results_card._body  # type: ignore[attr-defined]

        cols = ("pid", "at", "bt", "prio", "ct", "tat", "wt", "rt")
        self.results_tree = ttk.Treeview(
            results_body, columns=cols, show="headings", height=6
        )
        self.results_tree.tag_configure("even", background=THEME["row_even"])
        self.results_tree.tag_configure("odd", background=THEME["row_odd"])

        headings = {
            "pid": "PID",
            "at": "AT",
            "bt": "BT",
            "prio": "Priority",
            "ct": "CT",
            "tat": "TAT",
            "wt": "WT",
            "rt": "RT",
        }
        for col, text in headings.items():
            self.results_tree.heading(col, text=text)
            self.results_tree.column(col, width=90, anchor=tk.CENTER)

        res_scroll = ttk.Scrollbar(
            results_body, orient=tk.VERTICAL, command=self.results_tree.yview
        )
        self.results_tree.configure(yscrollcommand=res_scroll.set)
        self.results_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        res_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # Colorful KPI summary cards at the bottom.
        metrics_row = tk.Frame(self.single_tab, bg=THEME["bg"])
        metrics_row.pack(fill=tk.X)

        kpi_specs = [
            ("avg_wt", "AVG WAITING TIME", "#dbeafe", "#2563eb", "#1e3a8a"),
            ("avg_tat", "AVG TURNAROUND", "#dcfce7", "#16a34a", "#14532d"),
            ("avg_rt", "AVG RESPONSE", "#f3e8ff", "#9333ea", "#581c87"),
            ("cpu_utilization", "CPU UTILIZATION", "#fef3c7", "#d97706", "#78350f"),
            ("throughput", "THROUGHPUT", "#cffafe", "#0891b2", "#164e63"),
        ]
        for key, label_text, bg_col, border_col, fg_col in kpi_specs:
            self._create_kpi_card(
                metrics_row, key, label_text, bg_col, border_col, fg_col
            )

    def _create_kpi_card(
        self,
        parent: tk.Frame,
        key: str,
        label_text: str,
        bg_color: str,
        border_color: str,
        fg_color: str,
    ) -> None:
        """Create a tinted KPI card displaying one summary metric."""
        card = tk.Frame(
            parent,
            bg=bg_color,
            highlightbackground=border_color,
            highlightthickness=1,
            padx=12,
            pady=6,
        )
        card.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=4)

        tk.Label(
            card,
            text=label_text,
            bg=bg_color,
            fg=fg_color,
            font=("Segoe UI", 8, "bold"),
        ).pack(anchor=tk.W)

        var = tk.StringVar(value="--")
        self.metric_value_vars[key] = var
        tk.Label(
            card,
            textvariable=var,
            bg=bg_color,
            fg=fg_color,
            font=("Segoe UI", 12, "bold"),
        ).pack(anchor=tk.W)

    def _build_compare_tab(self) -> None:
        """Build the comparison bar chart card and best-algorithm highlight banner."""
        self.best_algo_var = tk.StringVar(
            value="Click 'Compare All' to evaluate all 6 algorithms on the current processes."
        )
        banner = tk.Frame(
            self.compare_tab,
            bg="#dcfce7",
            highlightbackground="#16a34a",
            highlightthickness=1,
            padx=12,
            pady=8,
        )
        banner.pack(fill=tk.X, pady=(0, 10))
        tk.Label(
            banner,
            textvariable=self.best_algo_var,
            bg="#dcfce7",
            fg="#14532d",
            font=("Segoe UI", 11, "bold"),
        ).pack(anchor=tk.W)

        compare_card = self._make_card(
            self.compare_tab, "Average WT & Average TAT Comparison", accent="#7c3aed"
        )
        compare_card.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        self.compare_chart_frame = compare_card._body  # type: ignore[attr-defined]

        self.compare_placeholder = tk.Label(
            self.compare_chart_frame,
            text="No comparison chart generated yet.",
            bg="#f8fafc",
            fg=THEME["muted"],
            font=("Segoe UI", 10),
            pady=30,
        )
        self.compare_placeholder.pack(fill=tk.X)

        comp_table_card = self._make_card(
            self.compare_tab, "Algorithm Summary Table", accent="#0d9488"
        )
        comp_table_card.pack(fill=tk.X)
        comp_table_body = comp_table_card._body  # type: ignore[attr-defined]

        cols = ("algo", "avg_wt", "avg_tat", "avg_rt", "util", "throughput")
        self.compare_tree = ttk.Treeview(
            comp_table_body, columns=cols, show="headings", height=6
        )
        self.compare_tree.tag_configure("even", background=THEME["row_even"])
        self.compare_tree.tag_configure("odd", background=THEME["row_odd"])

        for col, title, width in [
            ("algo", "Algorithm", 210),
            ("avg_wt", "Avg WT", 100),
            ("avg_tat", "Avg TAT", 100),
            ("avg_rt", "Avg RT", 100),
            ("util", "CPU Util %", 110),
            ("throughput", "Throughput", 110),
        ]:
            self.compare_tree.heading(col, text=title)
            self.compare_tree.column(col, width=width, anchor=tk.CENTER)
        self.compare_tree.pack(fill=tk.X)

    def _on_algorithm_changed(self, _event: Optional[tk.Event] = None) -> None:
        """Show the time quantum input only when Round Robin is selected."""
        if self.algorithm_var.get() == "Round Robin":
            self.quantum_row.pack(fill=tk.X, pady=(0, 8))
        else:
            self.quantum_row.pack_forget()

    def _refresh_input_table(self) -> None:
        """Synchronize the input Treeview with self.processes using alternating colors."""
        for item in self.input_tree.get_children():
            self.input_tree.delete(item)
        for idx, proc in enumerate(self.processes):
            tag = "even" if idx % 2 == 0 else "odd"
            self.input_tree.insert(
                "",
                tk.END,
                values=(proc.pid, proc.arrival_time, proc.burst_time, proc.priority),
                tags=(tag,),
            )

    def _suggest_next_pid(self) -> None:
        """Set the PID input box to the next sequential default like P5."""
        self.pid_var.set(f"P{len(self.processes) + 1}")

    def add_process(self) -> None:
        """Validate input fields and append a new process to the input list."""
        try:
            proc = parse_process_inputs(
                self.pid_var.get(),
                self.arrival_var.get(),
                self.burst_var.get(),
                self.priority_var.get(),
            )
            if any(existing.pid == proc.pid for existing in self.processes):
                raise ValueError(f"Duplicate PID '{proc.pid}'. Use a unique PID.")
        except ValueError as err:
            messagebox.showerror("Invalid Input", str(err))
            return

        self.processes.append(proc)
        self._refresh_input_table()
        self._suggest_next_pid()

    def remove_selected(self) -> None:
        """Remove selected rows from the input process table."""
        selected = self.input_tree.selection()
        if not selected:
            messagebox.showinfo("No Selection", "Select one or more processes to remove.")
            return

        selected_pids = {
            str(self.input_tree.item(item_id, "values")[0]) for item_id in selected
        }
        self.processes = [p for p in self.processes if p.pid not in selected_pids]
        self._refresh_input_table()
        self._suggest_next_pid()

    def load_sample_data(self) -> None:
        """Load the standard textbook example into the process table."""
        self.processes = [
            Process("P1", arrival_time=0, burst_time=5, priority=2),
            Process("P2", arrival_time=1, burst_time=3, priority=1),
            Process("P3", arrival_time=2, burst_time=8, priority=4),
            Process("P4", arrival_time=3, burst_time=6, priority=3),
        ]
        self._refresh_input_table()
        self._suggest_next_pid()

    def clear_all(self) -> None:
        """Reset all input processes, result tables, metrics, and charts."""
        self.processes.clear()
        self.last_results.clear()
        self.last_metrics = None
        self.last_algorithm = ""
        self.last_comparison.clear()
        self.last_best_algorithm = ""

        self._refresh_input_table()
        self._suggest_next_pid()

        for item in self.results_tree.get_children():
            self.results_tree.delete(item)
        for item in self.compare_tree.get_children():
            self.compare_tree.delete(item)

        for var in self.metric_value_vars.values():
            var.set("--")
        self.best_algo_var.set(
            "Click 'Compare All' to evaluate all 6 algorithms on the current processes."
        )

        if self.gantt_canvas is not None:
            self.gantt_canvas.get_tk_widget().destroy()
            self.gantt_canvas = None
        if not self.gantt_placeholder.winfo_ismapped():
            self.gantt_placeholder.pack(fill=tk.X)

        if self.compare_canvas is not None:
            self.compare_canvas.get_tk_widget().destroy()
            self.compare_canvas = None
        if not self.compare_placeholder.winfo_ismapped():
            self.compare_placeholder.pack(fill=tk.X)

    def _embed_gantt_chart(self, timeline, title: str) -> None:
        """Render and embed the Matplotlib Gantt chart into the single-run tab."""
        if self.gantt_placeholder.winfo_ismapped():
            self.gantt_placeholder.pack_forget()
        if self.gantt_canvas is not None:
            self.gantt_canvas.get_tk_widget().destroy()

        fig = create_gantt_figure(timeline, title=title)
        self.gantt_canvas = FigureCanvasTkAgg(fig, master=self.gantt_container)
        self.gantt_canvas.draw()
        self.gantt_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def _embed_comparison_chart(
        self, comparison_results: List[Dict[str, object]], best_algorithm: str
    ) -> None:
        """Render and embed the comparison bar chart into the Compare All tab."""
        if self.compare_placeholder.winfo_ismapped():
            self.compare_placeholder.pack_forget()
        if self.compare_canvas is not None:
            self.compare_canvas.get_tk_widget().destroy()

        fig = create_comparison_figure(comparison_results, best_algorithm)
        self.compare_canvas = FigureCanvasTkAgg(fig, master=self.compare_chart_frame)
        self.compare_canvas.draw()
        self.compare_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def run_simulation(self) -> None:
        """Execute the selected algorithm and display Gantt chart, table, and averages."""
        algo_name = self.algorithm_var.get()
        quantum: Optional[int] = None
        try:
            if algo_name == "Round Robin":
                quantum = validate_quantum(self.quantum_var.get())
            timeline, updated_procs = run_algorithm(
                algo_name, self.processes, quantum=quantum
            )
            metrics = calculate_metrics(timeline, updated_procs)
        except ValueError as err:
            messagebox.showerror("Simulation Error", str(err))
            return

        self.last_results = updated_procs
        self.last_metrics = metrics
        self.last_algorithm = (
            f"Round Robin (Q={quantum})" if algo_name == "Round Robin" else algo_name
        )

        self._embed_gantt_chart(timeline, title=f"Gantt Chart - {self.last_algorithm}")

        for item in self.results_tree.get_children():
            self.results_tree.delete(item)
        for idx, proc in enumerate(updated_procs):
            tag = "even" if idx % 2 == 0 else "odd"
            self.results_tree.insert(
                "",
                tk.END,
                values=(
                    proc.pid,
                    proc.arrival_time,
                    proc.burst_time,
                    proc.priority,
                    proc.completion_time,
                    proc.turnaround_time,
                    proc.waiting_time,
                    proc.response_time,
                ),
                tags=(tag,),
            )

        self.metric_value_vars["avg_wt"].set(f"{metrics['avg_wt']:.2f}")
        self.metric_value_vars["avg_tat"].set(f"{metrics['avg_tat']:.2f}")
        self.metric_value_vars["avg_rt"].set(f"{metrics['avg_rt']:.2f}")
        self.metric_value_vars["cpu_utilization"].set(
            f"{metrics['cpu_utilization']:.2f}%"
        )
        self.metric_value_vars["throughput"].set(f"{metrics['throughput']:.4f} /unit")
        self.notebook.select(self.single_tab)

    def run_compare_all(self) -> None:
        """Run all 6 algorithms, plot Avg WT & Avg TAT, and highlight the best one."""
        try:
            quantum = validate_quantum(self.quantum_var.get())
            results, best_algo = compare_all(self.processes, quantum=quantum)
        except ValueError as err:
            messagebox.showerror("Comparison Error", str(err))
            return

        self.last_comparison = results
        self.last_best_algorithm = best_algo

        best_entry = next(r for r in results if r["algorithm"] == best_algo)
        best_metrics = best_entry["metrics"]
        self.best_algo_var.set(
            f"Best Algorithm: {best_algo}  "
            f"(Avg WT = {best_metrics['avg_wt']:.2f}, "  # type: ignore[index]
            f"Avg TAT = {best_metrics['avg_tat']:.2f})"  # type: ignore[index]
        )

        self._embed_comparison_chart(results, best_algo)

        for item in self.compare_tree.get_children():
            self.compare_tree.delete(item)
        for idx, entry in enumerate(results):
            m = entry["metrics"]
            tag = "even" if idx % 2 == 0 else "odd"
            self.compare_tree.insert(
                "",
                tk.END,
                values=(
                    entry["algorithm"],
                    f"{m['avg_wt']:.2f}",  # type: ignore[index]
                    f"{m['avg_tat']:.2f}",  # type: ignore[index]
                    f"{m['avg_rt']:.2f}",  # type: ignore[index]
                    f"{m['cpu_utilization']:.2f}%",  # type: ignore[index]
                    f"{m['throughput']:.4f}",  # type: ignore[index]
                ),
                tags=(tag,),
            )

        self.notebook.select(self.compare_tab)

    def export_to_csv(self) -> None:
        """Export the active simulation or comparison results to a CSV file."""
        active_tab = self.notebook.select()
        export_comparison = (
            active_tab == str(self.compare_tab) and bool(self.last_comparison)
        ) or (not self.last_results and bool(self.last_comparison))

        if not export_comparison and (not self.last_results or self.last_metrics is None):
            messagebox.showinfo(
                "Nothing to Export",
                "Run an algorithm or 'Compare All' first before exporting results.",
            )
            return

        default_name = (
            "cpu_scheduling_comparison.csv"
            if export_comparison
            else "cpu_scheduling_results.csv"
        )
        file_path = filedialog.asksaveasfilename(
            title="Export Results to CSV",
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            initialfile=default_name,
        )
        if not file_path:
            return

        with open(file_path, mode="w", newline="", encoding="utf-8") as csv_file:
            writer = csv.writer(csv_file)
            if export_comparison:
                writer.writerow(["Best Algorithm", self.last_best_algorithm])
                writer.writerow([])
                writer.writerow(
                    [
                        "Algorithm",
                        "Avg WT",
                        "Avg TAT",
                        "Avg RT",
                        "CPU Utilization (%)",
                        "Throughput",
                    ]
                )
                for entry in self.last_comparison:
                    m = entry["metrics"]
                    writer.writerow(
                        [
                            entry["algorithm"],
                            f"{m['avg_wt']:.2f}",  # type: ignore[index]
                            f"{m['avg_tat']:.2f}",  # type: ignore[index]
                            f"{m['avg_rt']:.2f}",  # type: ignore[index]
                            f"{m['cpu_utilization']:.2f}",  # type: ignore[index]
                            f"{m['throughput']:.4f}",  # type: ignore[index]
                        ]
                    )
            else:
                writer.writerow(["Algorithm", self.last_algorithm])
                writer.writerow([])
                writer.writerow(
                    [
                        "PID",
                        "Arrival Time",
                        "Burst Time",
                        "Priority",
                        "Completion Time",
                        "Turnaround Time",
                        "Waiting Time",
                        "Response Time",
                    ]
                )
                for proc in self.last_results:
                    writer.writerow(
                        [
                            proc.pid,
                            proc.arrival_time,
                            proc.burst_time,
                            proc.priority,
                            proc.completion_time,
                            proc.turnaround_time,
                            proc.waiting_time,
                            proc.response_time,
                        ]
                    )

                assert self.last_metrics is not None
                writer.writerow([])
                writer.writerow(["Metric", "Value"])
                writer.writerow(["Average Waiting Time", f"{self.last_metrics['avg_wt']:.2f}"])
                writer.writerow(
                    ["Average Turnaround Time", f"{self.last_metrics['avg_tat']:.2f}"]
                )
                writer.writerow(
                    ["Average Response Time", f"{self.last_metrics['avg_rt']:.2f}"]
                )
                writer.writerow(
                    [
                        "CPU Utilization (%)",
                        f"{self.last_metrics['cpu_utilization']:.2f}",
                    ]
                )
                writer.writerow(["Throughput", f"{self.last_metrics['throughput']:.4f}"])

        messagebox.showinfo("Export Successful", f"Results saved to:\n{file_path}")


def launch_app() -> None:
    """Create the Tkinter root window and start the GUI event loop."""
    root = tk.Tk()
    SchedulerApp(root)
    root.mainloop()
