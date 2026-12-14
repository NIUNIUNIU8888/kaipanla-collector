# -*- coding: utf-8 -*-
"""开盘啦桌面端自动采集核心。仅模拟已登录客户端中的正常人工操作。"""
from __future__ import annotations

import csv
import json
import os
import sys
import time
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Callable, Optional

import pyautogui
import pygetwindow as gw
from PIL import Image, ImageChops
import pytesseract

APP_NAME = "开盘啦市场情绪采集器"
APP_VERSION = "1.0.0"
REFERENCE_WIDTH = 530
REFERENCE_HEIGHT = 978

# 坐标以用户提供的开盘啦窗口截图为基准，程序会按窗口尺寸缩放。
# 如果你的 APP 窗口布局与截图不一致，需要在后续版本中校准坐标。
COORDS = {
    "home_market_sentiment": (170, 168),
    "sentiment_more_limitup": (480, 375),
    "list_back": (30, 72),
    "previous_day": (310, 145),
    "tab_y": 202,
    "tabs_x": {"一板": 52, "二板": 160, "三板": 270, "四板": 375, "更高": 480},
    "scroll_x": 420,
    "scroll_y": 820,
}

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.25


class CollectionStopped(Exception):
    """由用户点击停止按钮触发。"""


@dataclass
class AppWindow:
    left: int
    top: int
    width: int
    height: int


class KaipanlaCollector:
    def __init__(
        self,
        *,
        start_date: str,
        days: int,
        output: str,
        window_title: str = "开盘啦",
        start_at_sentiment: bool = False,
        max_pages: int = 12,
        scroll_amount: int = 6,
        wait: float = 0.35,
        page_wait: float = 1.5,
        scroll_wait: float = 0.8,
        log_callback: Optional[Callable[[str], None]] = None,
        stop_event=None,
    ):
        self.start_date = date.fromisoformat(start_date)
        if days < 1 or days > 500:
            raise ValueError("采集天数必须在 1 到 500 之间。")
        self.days = days
        self.output = Path(output).expanduser().resolve()
        self.output.mkdir(parents=True, exist_ok=True)
        self.window_title = window_title
        self.start_at_sentiment = start_at_sentiment
        self.max_pages = max_pages
        self.scroll_amount = scroll_amount
        self.wait = wait
        self.page_wait = page_wait
        self.scroll_wait = scroll_wait
        self.log_callback = log_callback or print
        self.stop_event = stop_event
        self.window = self._find_window()
        self.ocr_ready, self.ocr_config = self._prepare_ocr()
        self.summary_records: list[dict] = []
        self.list_records: list[dict] = []

    def log(self, message: str) -> None:
        self.log_callback(message)

    def check_stop(self) -> None:
        if self.stop_event is not None and self.stop_event.is_set():
            raise CollectionStopped("已收到停止指令。")

    def pause(self, seconds: float) -> None:
        end = time.monotonic() + max(0, seconds)
        while time.monotonic() < end:
            self.check_stop()
            time.sleep(min(0.1, end - time.monotonic()))

    def _find_window(self) -> AppWindow:
        matches = [w for w in gw.getWindowsWithTitle(self.window_title) if w.width > 250 and w.height > 400]
        if not matches:
            titles = [t for t in gw.getAllTitles() if t.strip()]
            available = "、".join(titles[:12]) or "（未检测到窗口标题）"
            raise RuntimeError(
                f"没有找到标题包含“{self.window_title}”的窗口。\n"
                f"请先打开并登录开盘啦客户端。当前检测到的窗口：{available}"
            )
        w = max(matches, key=lambda x: x.width * x.height)
        if w.isMinimized:
            w.restore()
            self.pause(0.8)
        try:
            w.activate()
        except Exception:
            pass
        self.pause(0.5)
        return AppWindow(int(w.left), int(w.top), int(w.width), int(w.height))

    def _refresh_window(self) -> None:
        matches = [w for w in gw.getWindowsWithTitle(self.window_title) if w.width > 250 and w.height > 400]
        if matches:
            w = max(matches, key=lambda x: x.width * x.height)
            self.window = AppWindow(int(w.left), int(w.top), int(w.width), int(w.height))

    def _prepare_ocr(self) -> tuple[bool, str]:
        """优先使用随 EXE 打包的 Tesseract；开发调试时也兼容系统安装版。"""
        base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
        bundled_root = base / "tesseract"
        bundled_exe = bundled_root / "tesseract.exe"
        tessdata = bundled_root / "tessdata"
        if bundled_exe.exists():
            pytesseract.pytesseract.tesseract_cmd = str(bundled_exe)
            if tessdata.exists():
                config = f'--psm 6 --tessdata-dir "{tessdata}"'
            else:
                config = "--psm 6"
        else:
            config = "--psm 6"
            if os.name == "nt":
                candidates = [
                    Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Tesseract-OCR" / "tesseract.exe",
                    Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Tesseract-OCR" / "tesseract.exe",
                ]
                for candidate in candidates:
                    if candidate.exists():
                        pytesseract.pytesseract.tesseract_cmd = str(candidate)
                        break
        try:
            pytesseract.get_tesseract_version()
            langs = pytesseract.get_languages(config=config)
            if "chi_sim" not in langs:
                self.log("提示：未检测到简体中文语言包。本次关闭 OCR，仍会保存原始截图。")
                return False, config
            return True, config
        except Exception:
            self.log("未能启动 OCR 引擎；本次仍会保存截图，但不会生成 OCR 文字。")
            return False, config

    def click(self, x: int, y: int, clicks: int = 1) -> None:
        self.check_stop()
        self._refresh_window()
        sx = self.window.left + int(x * self.window.width / REFERENCE_WIDTH)
        sy = self.window.top + int(y * self.window.height / REFERENCE_HEIGHT)
        pyautogui.click(sx, sy, clicks=clicks, interval=0.12)
        self.pause(self.wait)

    def scroll_down(self, amount: Optional[int] = None) -> None:
        self.check_stop()
        self._refresh_window()
        sx = self.window.left + int(COORDS["scroll_x"] * self.window.width / REFERENCE_WIDTH)
        sy = self.window.top + int(COORDS["scroll_y"] * self.window.height / REFERENCE_HEIGHT)
        pyautogui.moveTo(sx, sy, duration=0.12)
        pyautogui.scroll(-(amount if amount is not None else self.scroll_amount))
        self.pause(self.scroll_wait)

    def scroll_to_top(self) -> None:
        self.check_stop()
        self._refresh_window()
        sx = self.window.left + int(COORDS["scroll_x"] * self.window.width / REFERENCE_WIDTH)
        sy = self.window.top + int(COORDS["scroll_y"] * self.window.height / REFERENCE_HEIGHT)
        pyautogui.moveTo(sx, sy, duration=0.1)
        pyautogui.scroll(40)
        self.pause(self.scroll_wait)

    def screenshot(self) -> Image.Image:
        self.check_stop()
        self._refresh_window()
        region = (self.window.left, self.window.top, self.window.width, self.window.height)
        return pyautogui.screenshot(region=region)

    def ocr(self, image: Image.Image) -> str:
        if not self.ocr_ready:
            return ""
        try:
            return pytesseract.image_to_string(image, lang="chi_sim+eng", config=self.ocr_config)
        except Exception as exc:
            return f"[OCR_ERROR] {exc}"

    @staticmethod
    def image_changed(a: Image.Image, b: Image.Image) -> bool:
        width, height = min(a.width, b.width), min(a.height, b.height)
        top = min(220, height - 1)
        aa = a.crop((0, top, width, height)).convert("L")
        bb = b.crop((0, top, width, height)).convert("L")
        hist = ImageChops.difference(aa, bb).histogram()
        changed_pixels = sum(i * count for i, count in enumerate(hist)) / 255
        total_pixels = max(1, width * (height - top))
        return changed_pixels / total_pixels > 0.003

    def save_capture(self, day_dir: Path, stem: str, image: Image.Image, metadata: dict) -> dict:
        image_path = day_dir / f"{stem}.png"
        text_path = day_dir / f"{stem}.txt"
        image.save(image_path)
        text = self.ocr(image)
        if self.ocr_ready:
            text_path.write_text(text, encoding="utf-8")
        return {
            **metadata,
            "image_file": str(image_path),
            "ocr_file": str(text_path) if self.ocr_ready else "",
            "ocr_text": text,
        }

    def capture_sentiment(self, day_dir: Path, date_text: str) -> dict:
        self.log(f"采集 {date_text} 市场情绪页面…")
        image = self.screenshot()
        return self.save_capture(day_dir, "01_market_sentiment", image, {
            "date": date_text, "page_type": "market_sentiment", "tab": "", "page_no": 1,
        })

    def capture_limitup_tabs(self, day_dir: Path, date_text: str) -> list[dict]:
        records: list[dict] = []
        self.click(*COORDS["sentiment_more_limitup"])
        self.pause(self.page_wait)

        for tab_name, x in COORDS["tabs_x"].items():
            self.check_stop()
            self.log(f"采集涨停列表：{tab_name}…")
            self.scroll_to_top()
            self.click(x, COORDS["tab_y"])
            self.pause(self.page_wait)
            previous: Optional[Image.Image] = None
            for page_no in range(1, self.max_pages + 1):
                self.check_stop()
                image = self.screenshot()
                stem = f"02_limitup_{tab_name}_p{page_no:02d}"
                rec = self.save_capture(day_dir, stem, image, {
                    "date": date_text, "page_type": "limitup_list", "tab": tab_name, "page_no": page_no,
                })
                if previous is not None and not self.image_changed(previous, image):
                    (day_dir / f"{stem}.png").unlink(missing_ok=True)
                    if self.ocr_ready:
                        (day_dir / f"{stem}.txt").unlink(missing_ok=True)
                    break
                records.append(rec)
                previous = image
                self.scroll_down()
        return records

    @staticmethod
    def write_csv(path: Path, records: list[dict]) -> None:
        fields = ["date", "page_type", "tab", "page_no", "image_file", "ocr_file", "ocr_text"]
        with path.open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(records)

    def run(self) -> dict:
        self.log("请勿操作开盘啦窗口；鼠标移至屏幕左上角可触发紧急停止。")
        self.log("5 秒后开始采集…")
        self.pause(5)
        if not self.start_at_sentiment:
            self.log("从首页进入“市场情绪”…")
            self.click(*COORDS["home_market_sentiment"])
            self.pause(self.page_wait)

        completed_days = 0
        for offset in range(self.days):
            self.check_stop()
            current = date.fromordinal(self.start_date.toordinal() - offset)
            date_text = current.isoformat()
            day_dir = self.output / date_text
            day_dir.mkdir(parents=True, exist_ok=True)
            self.log(f"\n[{offset + 1}/{self.days}] 采集日期：{date_text}")

            # 重要：启动前 APP 日期必须手动切换为 start_date；程序不会猜测或自动选择日期。
            summary = self.capture_sentiment(day_dir, date_text)
            self.summary_records.append(summary)
            self.write_csv(self.output / "market_sentiment_raw.csv", self.summary_records)

            rows = self.capture_limitup_tabs(day_dir, date_text)
            self.list_records.extend(rows)
            self.write_csv(self.output / "limitup_list_raw.csv", self.list_records)
            completed_days += 1

            self.click(*COORDS["list_back"])
            self.pause(self.page_wait)
            if offset < self.days - 1:
                self.click(*COORDS["previous_day"])
                self.pause(self.page_wait)

        manifest = {
            "app": APP_NAME,
            "version": APP_VERSION,
            "run_at": datetime.now().isoformat(timespec="seconds"),
            "start_date": self.start_date.isoformat(),
            "requested_days": self.days,
            "completed_days": completed_days,
            "ocr_enabled": self.ocr_ready,
            "summary_records": len(self.summary_records),
            "list_page_records": len(self.list_records),
            "note": "V1 保存页面截图和 OCR 原文；尚未将所有指标解析为经过验证的结构化数值。",
        }
        (self.output / "run_manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        self.log(f"采集结束。完成 {completed_days} 天；输出目录：{self.output}")
        return manifest
