import tkinter as tk
import winsound
import threading

WORK_TIME = 25 * 60
SHORT_BREAK = 5 * 60
LONG_BREAK = 15 * 60
POMODOROS_BEFORE_LONG = 4

COLORS = {
    "work": "#E74C3C",
    "short_break": "#27AE60",
    "long_break": "#2980B9",
    "bg": "#F5F0EB",
    "canvas_bg": "#F5F0EB",
    "ring_bg": "#DDD5CB",
    "text": "#3D322B",
    "btn_start": "#E74C3C",
    "btn_pause": "#F39C12",
    "btn_reset": "#95A5A6",
    "btn_text": "#FFFFFF",
    "dot_done": "#E74C3C",
    "dot_todo": "#DDD5CB",
}


class PomodoroTimer:
    def __init__(self):
        self.window = tk.Tk()
        self.window.title("Pomodoro Timer")
        self.window.configure(bg=COLORS["bg"])
        self.window.resizable(False, False)

        window_width = 360
        window_height = 480
        screen_w = self.window.winfo_screenwidth()
        screen_h = self.window.winfo_screenheight()
        x = (screen_w - window_width) // 2
        y = (screen_h - window_height) // 2
        self.window.geometry(f"{window_width}x{window_height}+{x}+{y}")

        self.state = "idle"
        self.mode = "work"
        self.remaining = WORK_TIME
        self.pomodoro_count = 0
        self.flash_toggle = False
        self.timer_id = None

        self._build_ui()
        self._update_display()
        self.window.protocol("WM_DELETE_WINDOW", self._on_close)
        self.window.mainloop()

    def _build_ui(self):
        tk.Label(
            self.window,
            text="Pomodoro",
            font=("Segoe UI", 18, "bold"),
            fg=COLORS["text"],
            bg=COLORS["bg"],
        ).pack(pady=(20, 0))

        self.canvas = tk.Canvas(
            self.window,
            width=300,
            height=280,
            bg=COLORS["canvas_bg"],
            highlightthickness=0,
        )
        self.canvas.pack(pady=(8, 0))

        self.mode_label = tk.Label(
            self.window,
            text="",
            font=("Segoe UI", 12),
            fg=COLORS["work"],
            bg=COLORS["bg"],
        )
        self.mode_label.pack(pady=(4, 0))

        btn_frame = tk.Frame(self.window, bg=COLORS["bg"])
        btn_frame.pack(pady=(12, 0))

        self.start_btn = tk.Button(
            btn_frame,
            text="Start",
            font=("Segoe UI", 11, "bold"),
            bg=COLORS["btn_start"],
            fg=COLORS["btn_text"],
            activebackground="#C0392B",
            activeforeground="white",
            relief="flat",
            padx=20,
            pady=6,
            cursor="hand2",
            command=self._start,
        )
        self.start_btn.pack(side="left", padx=4)

        self.pause_btn = tk.Button(
            btn_frame,
            text="Pause",
            font=("Segoe UI", 11, "bold"),
            bg=COLORS["btn_pause"],
            fg=COLORS["btn_text"],
            activebackground="#D68910",
            activeforeground="white",
            relief="flat",
            padx=20,
            pady=6,
            cursor="hand2",
            command=self._pause,
            state="disabled",
        )
        self.pause_btn.pack(side="left", padx=4)

        self.reset_btn = tk.Button(
            btn_frame,
            text="Reset",
            font=("Segoe UI", 11, "bold"),
            bg=COLORS["btn_reset"],
            fg=COLORS["btn_text"],
            activebackground="#7F8C8D",
            activeforeground="white",
            relief="flat",
            padx=20,
            pady=6,
            cursor="hand2",
            command=self._reset,
        )
        self.reset_btn.pack(side="left", padx=4)

        bottom_frame = tk.Frame(self.window, bg=COLORS["bg"])
        bottom_frame.pack(fill="x", padx=24, pady=(16, 0))

        self.always_on_top_var = tk.BooleanVar(value=True)
        tk.Checkbutton(
            bottom_frame,
            text="Always On Top",
            variable=self.always_on_top_var,
            bg=COLORS["bg"],
            fg=COLORS["text"],
            selectcolor=COLORS["bg"],
            activebackground=COLORS["bg"],
            font=("Segoe UI", 9),
            command=self._toggle_on_top,
        ).pack(side="left")

        self.always_on_top_var.set(True)
        self.window.attributes("-topmost", True)

        self.dots_frame = tk.Frame(bottom_frame, bg=COLORS["bg"])
        self.dots_frame.pack(side="right")
        self._draw_dots()

    def _draw_dots(self):
        for w in self.dots_frame.winfo_children():
            w.destroy()
        for i in range(POMODOROS_BEFORE_LONG):
            color = COLORS["dot_done"] if i < self.pomodoro_count % POMODOROS_BEFORE_LONG else COLORS["dot_todo"]
            c = tk.Canvas(
                self.dots_frame,
                width=14,
                height=14,
                bg=COLORS["bg"],
                highlightthickness=0,
            )
            c.create_oval(2, 2, 12, 12, fill=color, outline="")
            c.pack(side="left", padx=2)

    def _update_display(self):
        self.canvas.delete("all")

        cx, cy, r = 150, 135, 110
        total = {
            "work": WORK_TIME,
            "short_break": SHORT_BREAK,
            "long_break": LONG_BREAK,
        }[self.mode]

        self.canvas.create_oval(
            cx - r, cy - r, cx + r, cy + r,
            outline=COLORS["ring_bg"],
            width=10,
        )

        angle = (self.remaining / total) * 360
        color = {
            "work": COLORS["work"],
            "short_break": COLORS["short_break"],
            "long_break": COLORS["long_break"],
        }[self.mode]

        if angle > 0:
            self.canvas.create_arc(
                cx - r, cy - r, cx + r, cy + r,
                start=90,
                extent=-angle,
                outline=color,
                width=10,
                style="arc",
            )

        mins, secs = divmod(self.remaining, 60)
        text_color = COLORS["text"]
        if self.remaining <= 5 and self.state == "running":
            if self.flash_toggle:
                text_color = COLORS["work"]

        self.canvas.create_text(
            cx, cy,
            text=f"{mins:02d}:{secs:02d}",
            font=("Segoe UI", 42, "bold"),
            fill=text_color,
        )

        if self.state == "paused":
            self.canvas.create_text(
                cx, cy + 45,
                text="PAUSED",
                font=("Segoe UI", 12, "bold"),
                fill=COLORS["btn_pause"],
            )

        mode_text = {
            "work": "Focus Time",
            "short_break": "Short Break",
            "long_break": "Long Break",
        }[self.mode]
        self.mode_label.config(text=mode_text, fg=color)

    def _start(self):
        if self.state == "idle":
            self.state = "running"
            self._set_buttons(running=True)
            self._tick()
        elif self.state == "paused":
            self.state = "running"
            self._set_buttons(running=True)
            self._tick()

    def _pause(self):
        if self.state == "running":
            self.state = "paused"
            if self.timer_id:
                self.window.after_cancel(self.timer_id)
                self.timer_id = None
            self._set_buttons(running=False)
            self._update_display()

    def _reset(self):
        if self.timer_id:
            self.window.after_cancel(self.timer_id)
            self.timer_id = None
        self.state = "idle"
        self.remaining = {
            "work": WORK_TIME,
            "short_break": SHORT_BREAK,
            "long_break": LONG_BREAK,
        }[self.mode]
        self.flash_toggle = False
        self._set_buttons(running=False)
        self._update_display()

    def _set_buttons(self, running):
        if running:
            self.start_btn.config(state="disabled")
            self.pause_btn.config(state="normal")
            self.reset_btn.config(state="normal")
        else:
            self.start_btn.config(state="normal")
            self.pause_btn.config(state="disabled")
            self.reset_btn.config(state="normal")

    def _tick(self):
        if self.state != "running":
            return

        if self.remaining > 0:
            self.remaining -= 1

            if self.remaining <= 5:
                self.flash_toggle = not self.flash_toggle

            self._update_display()
            self.timer_id = self.window.after(1000, self._tick)
        else:
            self._time_up()

    def _time_up(self):
        self.flash_toggle = False
        self._update_display()
        self._notify()

        if self.mode == "work":
            self.pomodoro_count += 1
            self._draw_dots()
            if self.pomodoro_count % POMODOROS_BEFORE_LONG == 0:
                self.mode = "long_break"
                self.remaining = LONG_BREAK
            else:
                self.mode = "short_break"
                self.remaining = SHORT_BREAK
        else:
            self.mode = "work"
            self.remaining = WORK_TIME

        self.state = "idle"
        self._set_buttons(running=False)
        self._update_display()

    def _notify(self):
        threading.Thread(target=self._play_sound, daemon=True).start()

        try:
            self.window.deiconify()
            self.window.lift()
            self.window.focus_force()
            if self.always_on_top_var.get():
                self.window.attributes("-topmost", False)
                self.window.attributes("-topmost", True)
        except Exception:
            pass

    def _play_sound(self):
        for _ in range(3):
            winsound.Beep(880, 200)
            winsound.Beep(1100, 300)

    def _toggle_on_top(self):
        self.window.attributes("-topmost", self.always_on_top_var.get())

    def _on_close(self):
        if self.timer_id:
            self.window.after_cancel(self.timer_id)
        self.window.destroy()


if __name__ == "__main__":
    PomodoroTimer()
