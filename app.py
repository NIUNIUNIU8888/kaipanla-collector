# -*- coding: utf-8 -*-
"""开盘啦市场情绪采集器 - Windows GUI 入口。"""
from __future__ import annotations

import os
import re
import sys
import threading
import tkinter as tk
from datetime import date
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from collector_core import APP_NAME, APP_VERSION, CollectionStopped, KaipanlaCollector


def default_output() -> str:
    docs = Path.home() / "Documents"
    if not docs.exists():
        docs = Path.home()
    return str(docs / "开盘啦采集结果")


class CollectorApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(f"{APP_NAME} V{APP_VERSION}")
        self.root.geometry("720x590")
        self.root.minsize(680, 540)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.stop_event = threading.Event()
        self.worker: threading.Thread | None = None
        self.output_var = tk.StringVar(value=default_output())
        self.start_date_var = tk.StringVar(value=date.today().isoformat())
        self.days_var = tk.StringVar(value="1")
        self.window_title_var = tk.StringVar(value="开盘啦")
        self.start_at_sentiment_var = tk.BooleanVar(value=False)
        self.status_var = tk.StringVar(value="等待开始")
        self._build_ui()

    def _build_ui(self) -> None:
        outer = ttk.Frame(self.root, padding=18)
        outer.pack(fill="both", expand=True)

        title = ttk.Label(outer, text="开盘啦市场情绪采集器", font=("Microsoft YaHei UI", 18, "bold"))
        title.pack(anchor="w")
        ttk.Label(outer, text=f"Windows 桌面自动化采集工具  V{APP_VERSION}", foreground="#666666").pack(anchor="w", pady=(2, 14))

        form = ttk.LabelFrame(outer, text="采集设置", padding=12)
        form.pack(fill="x")
        form.columnconfigure(1, weight=1)

        ttk.Label(form, text="APP 当前显示日期").grid(row=0, column=0, sticky="w", padx=(0, 10), pady=7)
        ttk.Entry(form, textvariable=self.start_date_var, width=18).grid(row=0, column=1, sticky="w", pady=7)
        ttk.Label(form, text="格式：YYYY-MM-DD；必须与 APP 页面日期一致", foreground="#666666").grid(row=0, column=2, sticky="w", padx=10)

        ttk.Label(form, text="向前采集天数").grid(row=1, column=0, sticky="w", padx=(0, 10), pady=7)
        ttk.Spinbox(form, from_=1, to=500, textvariable=self.days_var, width=8).grid(row=1, column=1, sticky="w", pady=7)
        ttk.Label(form, text="按 APP 日期左侧箭头逐日回溯", foreground="#666666").grid(row=1, column=2, sticky="w", padx=10)

        ttk.Label(form, text="APP 窗口标题关键词").grid(row=2, column=0, sticky="w", padx=(0, 10), pady=7)
        ttk.Entry(form, textvariable=self.window_title_var, width=22).grid(row=2, column=1, sticky="w", pady=7)

        ttk.Label(form, text="保存目录").grid(row=3, column=0, sticky="w", padx=(0, 10), pady=7)
        ttk.Entry(form, textvariable=self.output_var).grid(row=3, column=1, sticky="ew", pady=7)
        ttk.Button(form, text="选择…", command=self.choose_output).grid(row=3, column=2, sticky="w", padx=10)

        ttk.Checkbutton(form, text="开始时已经在“市场情绪”页面（不从首页点击入口）", variable=self.start_at_sentiment_var).grid(
            row=4, column=1, columnspan=2, sticky="w", pady=(8, 2)
        )

        note = ttk.LabelFrame(outer, text="运行前请确认", padding=12)
        note.pack(fill="x", pady=(12, 10))
        notes = [
            "1. 已打开并登录开盘啦电脑客户端，窗口不要最小化。",
            "2. 手动把 APP 日期切换到上方填写的日期；程序不会自动猜日期。",
            "3. 建议先采集 1 天。采集期间不要操作鼠标或键盘。",
            "4. 鼠标移到屏幕左上角可触发紧急停止；也可点击下方“停止”。",
        ]
        for line in notes:
            ttk.Label(note, text=line).pack(anchor="w", pady=2)

        actions = ttk.Frame(outer)
        actions.pack(fill="x", pady=(2, 8))
        self.start_button = ttk.Button(actions, text="开始采集", command=self.start_collection)
        self.start_button.pack(side="left")
        self.stop_button = ttk.Button(actions, text="停止", command=self.stop_collection, state="disabled")
        self.stop_button.pack(side="left", padx=8)
        ttk.Button(actions, text="打开结果目录", command=self.open_output).pack(side="left")
        ttk.Label(actions, textvariable=self.status_var, foreground="#1b6e31").pack(side="right")

        log_frame = ttk.LabelFrame(outer, text="运行日志", padding=8)
        log_frame.pack(fill="both", expand=True)
        self.log_box = tk.Text(log_frame, height=12, wrap="word", state="disabled", font=("Consolas", 9))
        scrollbar = ttk.Scrollbar(log_frame, orient="vertical", command=self.log_box.yview)
        self.log_box.configure(yscrollcommand=scrollbar.set)
        self.log_box.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self._append_log("就绪。请先打开并登录开盘啦客户端。")

    def _append_log(self, message: str) -> None:
        self.log_box.configure(state="normal")
        self.log_box.insert("end", message + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def log_from_worker(self, message: str) -> None:
        self.root.after(0, self._append_log, message)

    def choose_output(self) -> None:
        selected = filedialog.askdirectory(initialdir=self.output_var.get() or str(Path.home()))
        if selected:
            self.output_var.set(selected)

    def open_output(self) -> None:
        path = Path(self.output_var.get()).expanduser()
        path.mkdir(parents=True, exist_ok=True)
        try:
            os.startfile(str(path))
        except Exception as exc:
            messagebox.showerror("无法打开目录", str(exc))

    def start_collection(self) -> None:
        if self.worker and self.worker.is_alive():
            return
        raw_date = self.start_date_var.get().strip()
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw_date):
            messagebox.showerror("日期格式错误", "请使用 YYYY-MM-DD 格式，例如 2026-12-14。")
            return
        try:
            date.fromisoformat(raw_date)
            days = int(self.days_var.get())
            if days < 1 or days > 500:
                raise ValueError
        except ValueError:
            messagebox.showerror("采集参数错误", "日期无效，或采集天数不在 1 到 500 之间。")
            return
        if not self.output_var.get().strip():
            messagebox.showerror("缺少保存目录", "请选择数据保存目录。")
            return

        self.stop_event.clear()
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self.status_var.set("采集中…")
        self._append_log("=" * 48)
        self._append_log("开始新任务。窗口将最小化，自动操作开盘啦。")
        self.root.iconify()
        self.worker = threading.Thread(
            target=self._worker_main,
            args=(raw_date, days, self.output_var.get().strip(), self.window_title_var.get().strip(), self.start_at_sentiment_var.get()),
            daemon=True,
        )
        self.worker.start()

    def _worker_main(self, start_date: str, days: int, output: str, window_title: str, start_at_sentiment: bool) -> None:
        try:
            collector = KaipanlaCollector(
                start_date=start_date,
                days=days,
                output=output,
                window_title=window_title or "开盘啦",
                start_at_sentiment=start_at_sentiment,
                log_callback=self.log_from_worker,
                stop_event=self.stop_event,
            )
            manifest = collector.run()
            self.root.after(0, self._finish, "完成", f"采集完成：{manifest['completed_days']} 天。\n结果目录：{output}")
        except CollectionStopped as exc:
            self.log_from_worker(str(exc))
            self.root.after(0, self._finish, "已停止", "采集已停止。已经保存的截图和文本仍保留。")
        except Exception as exc:
            self.log_from_worker(f"错误：{exc}")
            self.root.after(0, self._finish, "失败", str(exc))

    def _finish(self, status: str, message: str) -> None:
        self.status_var.set(status)
        self.start_button.configure(state="normal")
        self.stop_button.configure(state="disabled")
        self.root.deiconify()
        self.root.lift()
        self._append_log(message)
        if status == "失败":
            messagebox.showerror("采集失败", message)
        elif status == "完成":
            messagebox.showinfo("采集完成", message)

    def stop_collection(self) -> None:
        self.stop_event.set()
        self.status_var.set("正在停止…")
        self._append_log("已请求停止，将在当前操作结束后停止。")

    def on_close(self) -> None:
        if self.worker and self.worker.is_alive():
            if messagebox.askyesno("退出程序", "采集仍在运行。是否先请求停止并退出？"):
                self.stop_event.set()
                self.root.after(800, self.root.destroy)
        else:
            self.root.destroy()


def main() -> None:
    # 避免 Windows 显示缩放影响 PyAutoGUI 的屏幕坐标。
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass
    root = tk.Tk()
    try:
        style = ttk.Style(root)
        if "vista" in style.theme_names():
            style.theme_use("vista")
    except Exception:
        pass
    CollectorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
