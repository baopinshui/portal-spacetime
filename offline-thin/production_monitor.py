"""Read-only desktop monitor for the four production runs."""
import argparse
import json
import os
import time
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import ttk

from batch import PRODUCTION_DEFAULT


CASES = {
    "hard_center": "中心 · 硬材料",
    "rel_center": "中心 · 相对论材料",
    "soft_center": "中心 · 低速软材料",
    "rel_flip_edge_far": "外偏 1 米 · 相对论材料",
}
STATES = {"complete": "已完成", "running": "计算中", "paused": "已暂停", "queued": "排队中", "failed": "失败"}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def elapsed(seconds):
    hours, rest = divmod(max(0, int(seconds)), 3600)
    return f"{hours:02d}:{rest//60:02d}:{rest%60:02d}"


def show(folder):
    window = tk.Tk()
    window.title("零厚门计算进度")
    window.geometry("800x410")
    window.minsize(710, 385)
    window.option_add("*Font", "{Microsoft YaHei UI} 10")
    body = ttk.Frame(window, padding=20)
    body.pack(fill="both", expand=True)
    body.columnconfigure(2, weight=1)
    heading = ttk.Label(body, font=("Microsoft YaHei UI", 16, "bold"))
    heading.grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 12))
    for col, label in enumerate(("算例", "状态", "模拟进度", "门心固有时")):
        ttk.Label(body, text=label).grid(row=1, column=col, sticky="w", padx=(0, 16))
    widgets = {}
    for row, (case, label) in enumerate(CASES.items(), 2):
        ttk.Label(body, text=label).grid(row=row, column=0, sticky="w", pady=8, padx=(0, 16))
        state = ttk.Label(body, width=8)
        state.grid(row=row, column=1, sticky="w", padx=(0, 12))
        bar = ttk.Progressbar(body, maximum=100)
        bar.grid(row=row, column=2, sticky="ew", padx=(0, 16))
        value = ttk.Label(body, width=21)
        value.grid(row=row, column=3, sticky="w")
        widgets[case] = state, bar, value

    details = ttk.Label(body, wraplength=690)
    details.grid(row=6, column=0, columnspan=4, sticky="w", pady=(14, 8))
    refreshed = ttk.Label(body)
    refreshed.grid(row=7, column=0, columnspan=3, sticky="sw", pady=(10, 0))
    ttk.Button(body, text="打开结果目录", command=lambda: os.startfile(str(folder)) if folder.is_dir() else None
               ).grid(row=7, column=3, sticky="e", pady=(10, 0))

    def refresh():
        try:
            queue = read_json(folder/"batch-production.json")
            count = sum(queue.get(case, {}).get("state") == "complete" for case in CASES)
            title = f"零厚门计算进度 · 已完成 {count}/4"
            if any(queue.get(case, {}).get("state") == "paused" for case in CASES):
                title += " · 已暂停"
            window.title(title)
            heading.configure(text=title)
            notes = []
            for case, (state, bar, value) in widgets.items():
                job = queue.get(case, {})
                status = job.get("state")
                state.configure(text=STATES.get(status, "等待读取"))
                tau = 48 if status == "complete" else None
                if status in ("running","paused"):
                    progress_file = Path(job["output"])/"progress.json"
                    start = datetime.fromisoformat(job["updated"]).timestamp()
                    note = f"{CASES[case]}已暂停" if status=="paused" else f"{CASES[case]}已运行 {elapsed(time.time()-start)}"
                    try:
                        progress = read_json(progress_file)
                        tau = progress["tau"]
                        if progress.get("backend")=="cuda":
                            note += f"　CUDA · {progress['device']}"
                        stamp = datetime.fromtimestamp(progress_file.stat().st_mtime)
                        note += f"　最近上报 {stamp:%m-%d %H:%M:%S}"
                    except FileNotFoundError:
                        note += "　等待求解器首次上报"
                    notes.append(note)
                elif status == "failed":
                    notes.append(f"{CASES[case]}　{job.get('error') or '请查看本组 worker.log'}")
                fraction = 0 if tau is None else (tau+6)/54
                bar.configure(value=fraction*100)
                value.configure(text="—" if tau is None else f"{tau:g} / 48 s　({fraction:.1%})")
            details.configure(text="\n".join(notes) or ("四组计算均已完成" if count == 4 else "等待队列更新"))
            refreshed.configure(text=f"窗口刷新 {time.strftime('%H:%M:%S')}　·　每 2 秒读取")
        except (OSError, ValueError, KeyError) as exc:
            heading.configure(text="暂时无法读取进度")
            details.configure(text=f"{folder}\n{exc}")
            refreshed.configure(text="正在重试")
        window.after(2000, refresh)

    refresh()
    window.lift()
    window.mainloop()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=PRODUCTION_DEFAULT)
    show(parser.parse_args().output)
