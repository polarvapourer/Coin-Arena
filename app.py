# @Author: Ibrahim Bashir
# @Date: 19 December 2026
# @Version: 1.0.0
# Coin Arena: a tiny randomised experiment for two local Ollama models.

import csv
import json
import queue
import random
import sys
import threading
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import messagebox, ttk

from ollama_client import OllamaError, ask_model, installed_models
from stats import accuracy, assign_models, bootstrap_gap

# Where bundled files live. A PyInstaller .exe unpacks them into sys._MEIPASS.
BUNDLE_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
# Where the program itself lives. Your own questions.json and results go here.
HOME_DIR = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).parent

DEFAULT_A = "qwen3.5:4b"
DEFAULT_B = "qwen2.5-coder:3b"


def load_questions():
    # Use questions.json next to the program if present, else the bundled copy.
    for folder in (HOME_DIR, BUNDLE_DIR):
        path = folder / "questions.json"
        if path.exists():
            with open(path, encoding="utf-8") as handle:
                return json.load(handle)
    raise FileNotFoundError("questions.json was not found next to the program.")


class CoinArena(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Coin Arena")
        self.geometry("760x620")
        self.minsize(640, 560)
        try:
            self.iconbitmap(str(BUNDLE_DIR / "assets" / "coinarena.ico"))
        except tk.TclError:
            pass  # No icon file? The window still works.

        self.events = queue.Queue()   # messages from the background thread
        self.questions = []
        self.assignment = []          # which model gets each question (hidden while marking)
        self.rows = []                # one record per answered question
        self.index = 0
        self.current_answer = ""
        self.busy = False

        self.build_screen()
        self.load_model_names()
        self.after(50, self.poll_events)

    # ---------- screen ----------
    def build_screen(self):
        pad = {"padx": 12, "pady": 6}

        setup = ttk.LabelFrame(self, text="1. Choose two models")
        setup.pack(fill="x", **pad)
        ttk.Label(setup, text="Model A").grid(row=0, column=0, padx=8, pady=8, sticky="w")
        self.model_a = ttk.Combobox(setup, width=26)
        self.model_a.grid(row=0, column=1, padx=8)
        ttk.Label(setup, text="Model B").grid(row=0, column=2, padx=8, sticky="w")
        self.model_b = ttk.Combobox(setup, width=26)
        self.model_b.grid(row=0, column=3, padx=8)
        self.start_button = ttk.Button(setup, text="Start experiment", command=self.start)
        self.start_button.grid(row=0, column=4, padx=8)

        work = ttk.LabelFrame(self, text="2. Ask, read, then mark")
        work.pack(fill="both", expand=True, **pad)
        self.progress = ttk.Label(work, text="Press Start experiment.", font=("Segoe UI", 10, "bold"))
        self.progress.pack(anchor="w", padx=8, pady=(8, 2))
        self.question_label = ttk.Label(work, text="", wraplength=700, font=("Segoe UI", 13))
        self.question_label.pack(anchor="w", padx=8, pady=4)

        self.output = tk.Text(work, height=14, wrap="word", font=("Segoe UI", 11),
                              state="disabled", padx=8, pady=8)
        self.output.pack(fill="both", expand=True, padx=8, pady=4)

        buttons = ttk.Frame(work)
        buttons.pack(fill="x", padx=8, pady=8)
        self.ask_button = ttk.Button(buttons, text="Ask the model", command=self.ask, state="disabled")
        self.ask_button.pack(side="left")
        self.right_button = ttk.Button(buttons, text="Correct", command=lambda: self.mark(1), state="disabled")
        self.right_button.pack(side="right", padx=(8, 0))
        self.wrong_button = ttk.Button(buttons, text="Wrong", command=lambda: self.mark(0), state="disabled")
        self.wrong_button.pack(side="right")

        self.status = ttk.Label(self, text="Ready.", anchor="w")
        self.status.pack(fill="x", padx=12, pady=(0, 8))

    def show_text(self, text, append=False):
        self.output.configure(state="normal")
        if not append:
            self.output.delete("1.0", "end")
        self.output.insert("end", text)
        self.output.see("end")
        self.output.configure(state="disabled")

    def load_model_names(self):
        try:
            names = installed_models()
        except OllamaError as problem:
            names = [DEFAULT_A, DEFAULT_B]
            self.status.configure(text=str(problem))
        self.model_a["values"] = names
        self.model_b["values"] = names
        self.model_a.set(DEFAULT_A)
        self.model_b.set(DEFAULT_B)

    # ---------- experiment ----------
    def start(self):
        a, b = self.model_a.get().strip(), self.model_b.get().strip()
        if not a or not b or a == b:
            messagebox.showinfo("Coin Arena", "Pick two different models first.")
            return
        try:
            self.questions = load_questions()
        except (FileNotFoundError, json.JSONDecodeError) as problem:
            messagebox.showerror("Coin Arena", "Could not read questions.json:\n" + str(problem))
            return
        # The coin flips happen once, up front, before any answer is seen.
        self.assignment = assign_models(len(self.questions), a, b, random.Random())
        self.rows = []
        self.index = 0
        self.model_a.configure(state="disabled")
        self.model_b.configure(state="disabled")
        self.start_button.configure(state="disabled")
        self.show_question()

    def show_question(self):
        item = self.questions[self.index]
        self.progress.configure(text="Question " + str(self.index + 1) + " of " + str(len(self.questions)))
        self.question_label.configure(text=item["question"])
        self.show_text("")
        self.current_answer = ""
        self.ask_button.configure(state="normal")
        self.right_button.configure(state="disabled")
        self.wrong_button.configure(state="disabled")
        self.status.configure(text="The model is hidden on purpose, so you mark without bias.")

    def ask(self):
        self.ask_button.configure(state="disabled")
        self.status.configure(text="Waiting for the model. On a CPU this can take a minute.")
        model = self.assignment[self.index]
        question = self.questions[self.index]["question"]
        # A background thread keeps the window responsive while the model works.
        threading.Thread(target=self.worker, args=(model, question), daemon=True).start()

    def worker(self, model, question):
        try:
            answer = ask_model(model, question, lambda piece: self.events.put(("text", piece)))
            self.events.put(("done", answer))
        except OllamaError as problem:
            self.events.put(("error", str(problem)))

    def poll_events(self):
        # Runs on the main thread: it is the only place that touches the screen.
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "text":
                    self.show_text(value, append=True)
                elif kind == "done":
                    self.current_answer = value
                    reference = self.questions[self.index]["answer"]
                    self.show_text("\n\nYour reference answer: " + reference, append=True)
                    self.right_button.configure(state="normal")
                    self.wrong_button.configure(state="normal")
                    self.status.configure(text="Mark the answer yourself: Correct or Wrong.")
                else:
                    self.status.configure(text=value)
                    self.ask_button.configure(state="normal")
        except queue.Empty:
            pass
        self.after(50, self.poll_events)

    def mark(self, correct):
        self.rows.append({
            "question": self.questions[self.index]["question"],
            "model": self.assignment[self.index],
            "answer": self.current_answer,
            "correct": correct,
        })
        self.index += 1
        if self.index < len(self.questions):
            self.show_question()
        else:
            self.finish()

    def finish(self):
        a, b = self.model_a.get().strip(), self.model_b.get().strip()
        marks_a = [row["correct"] for row in self.rows if row["model"] == a]
        marks_b = [row["correct"] for row in self.rows if row["model"] == b]

        lines = ["Results (models revealed)", ""]
        for name, marks in ((a, marks_a), (b, marks_b)):
            if marks:
                lines.append(name + ": " + str(sum(marks)) + " correct out of " + str(len(marks))
                             + " (" + format(accuracy(marks), ".0%") + ")")
            else:
                lines.append(name + ": the coin never picked it, so it answered nothing.")
        lines.append("")
        try:
            gap, low, high = bootstrap_gap(marks_a, marks_b)
            lines.append("Gap (A minus B): " + format(gap * 100, "+.0f") + " percentage points")
            lines.append("95% bootstrap interval: " + format(low * 100, "+.0f") + " to "
                         + format(high * 100, "+.0f") + " points")
            if low <= 0 <= high:
                lines.append("The interval includes zero, so these questions cannot tell the models apart.")
            else:
                lines.append("The interval excludes zero, but remember how few questions this is.")
        except ValueError as problem:
            lines.append(str(problem) + " Run it again; the coin is random.")

        self.save_csv()
        lines.append("")
        lines.append("Saved to the results folder next to the program.")
        self.show_text("\n".join(lines))
        self.progress.configure(text="Finished")
        self.question_label.configure(text="")
        self.ask_button.configure(state="disabled")
        self.right_button.configure(state="disabled")
        self.wrong_button.configure(state="disabled")
        self.model_a.configure(state="normal")
        self.model_b.configure(state="normal")
        self.start_button.configure(state="normal")
        self.status.configure(text="Press Start experiment to run again.")

    def save_csv(self):
        folder = HOME_DIR / "results"
        folder.mkdir(exist_ok=True)
        name = "run-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".csv"
        with open(folder / name, "w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=["question", "model", "answer", "correct"])
            writer.writeheader()
            writer.writerows(self.rows)


if __name__ == "__main__":
    CoinArena().mainloop()
