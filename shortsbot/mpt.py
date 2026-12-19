"""Client for a running MoneyPrinterTurbo server (video rendering)."""

from __future__ import annotations

import logging
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Callable
from urllib.parse import urljoin

from . import languages

import requests

log = logging.getLogger("shortsbot")


class MoneyPrinter:
    def __init__(self, cfg: dict):
        m = cfg["moneyprinter"]
        self.cfg = m
        self.base = m["url"].rstrip("/") + "/"
        self.headers = {"x-api-key": m["api_key"]} if m.get("api_key") else {}
        self._proc: subprocess.Popen | None = None

    # -------------------------------------------------------------- server
    def is_up(self) -> bool:
        try:
            requests.get(urljoin(self.base, "docs"), timeout=5)
            return True
        except requests.RequestException:
            return False

    def start_server(self) -> bool:
        """Start MoneyPrinterTurbo from its folder (if configured)."""
        folder = self.cfg.get("folder")
        if not folder or not (Path(folder) / "main.py").exists():
            return False
        if self.is_up():
            return True
        flags = 0x08000000 if sys.platform == "win32" else 0  # CREATE_NO_WINDOW
        log.info("Starting MoneyPrinterTurbo in %s", folder)
        self._proc = subprocess.Popen(
            [self.cfg.get("python") or "python", "main.py"],
            cwd=folder, creationflags=flags,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        for _ in range(60):
            time.sleep(2)
            if self.is_up():
                return True
        return False

    def stop_server(self) -> None:
        if self._proc and self._proc.poll() is None:
            self._proc.terminate()

    def ensure_up(self) -> None:
        if self.is_up():
            return
        if self.cfg.get("auto_start") and self.start_server():
            return
        raise RuntimeError(
            f"MoneyPrinterTurbo is not running at {self.base}. "
            "Start it (python main.py) or set its folder in Settings."
        )

    def write_material_keys(self, keys: dict[str, str]) -> bool:
        """Put stock-footage API keys (pexels/pixabay/coverr) into MoneyPrinterTurbo's config.toml."""
        folder = self.cfg.get("folder")
        keys = {k: v.strip() for k, v in keys.items() if v and v.strip()}
        if not keys or not folder:
            return False
        cfg_path = Path(folder) / "config.toml"
        example = Path(folder) / "config.example.toml"
        if not cfg_path.exists():
            if not example.exists():
                return False
            cfg_path.write_text(example.read_text(encoding="utf-8"), encoding="utf-8")
        text = new = cfg_path.read_text(encoding="utf-8")
        for provider, key in keys.items():
            name = f"{provider}_api_keys"
            safe = key.replace("\\", "").replace('"', "")
            line = f'{name} = ["{safe}"]'
            pattern = rf"(?m)^{name}\s*=.*$"
            if re.search(pattern, new):
                new = re.sub(pattern, lambda _: line, new, count=1)
            else:
                new = new.replace("[app]", "[app]\n" + line, 1)
        if new != text:
            cfg_path.write_text(new, encoding="utf-8")
            log.info("Stock video API keys saved to MoneyPrinterTurbo config.toml")
            if self._proc and self._proc.poll() is None:  # restart to load them
                self.stop_server()
                self._proc.wait(timeout=20)
                self.start_server()
        return True

    # ---------------------------------------------------------------- http
    def _post(self, path: str, body: dict, timeout: int = 300) -> dict:
        r = requests.post(urljoin(self.base, path), json=body, headers=self.headers, timeout=timeout)
        if r.status_code >= 400:
            raise RuntimeError(f"MoneyPrinterTurbo {path} -> {r.status_code}: {r.text[:400]}")
        return r.json().get("data") or {}

    def _get(self, path: str) -> dict:
        r = requests.get(urljoin(self.base, path), headers=self.headers, timeout=60)
        if r.status_code >= 400:
            raise RuntimeError(f"MoneyPrinterTurbo {path} -> {r.status_code}: {r.text[:400]}")
        return r.json().get("data") or {}

    # --------------------------------------------------------------- video
    def make_video(self, subject: str, script: str, terms: list[str], ch: dict, stock_source: str,
                   max_minutes: int = 30, on_progress: Callable[[int], None] | None = None) -> dict:
        lng = languages.lang(ch.get("content_language", "en"))
        body = {
            "video_subject": subject,
            "video_script": script,
            "video_language": lng["mpt"],
            "video_aspect": "9:16",
            "video_concat_mode": "random",
            "video_count": 1,
            "video_source": stock_source or "pixabay",
            "video_clip_duration": int(ch.get("video_clip_duration", 3)),
            "voice_name": ch.get("voice_name") or lng["voices"][0],
            "voice_rate": float(ch.get("voice_rate", 1.1)),
            "voice_volume": 1.0,
            "bgm_type": "random",
            "bgm_volume": float(ch.get("bgm_volume", 0.15)),
            "subtitle_enabled": True,
            "subtitle_position": ch.get("subtitle_position", "center"),
            "font_name": lng["font"],
            "font_size": int(ch.get("font_size", 75)),
            "text_fore_color": "#FFFFFF",
            "stroke_color": "#000000",
            "stroke_width": 2.0,
        }
        if terms:
            body["video_terms"] = terms
        task_id = self._post("api/v1/videos", body)["task_id"]
        log.info("Rendering video (task %s)", task_id)
        deadline = time.time() + int(max_minutes) * 60
        last = -1
        while time.time() < deadline:
            time.sleep(5)
            task = self._get(f"api/v1/tasks/{task_id}")
            progress = int(task.get("progress") or 0)
            if progress != last:
                last = progress
                if on_progress:
                    on_progress(progress)
            if task.get("state") == 1 and task.get("videos"):
                return task
            if task.get("state") == -1:
                raise RuntimeError(
                    f"Rendering failed at {task.get('failed_stage')}: {task.get('error')}")
        raise RuntimeError("Rendering timed out")

    def download(self, url: str, dest: Path) -> Path:
        full = url if url.startswith("http") else urljoin(self.base, url.lstrip("/"))
        dest.parent.mkdir(parents=True, exist_ok=True)
        with requests.get(full, headers=self.headers, stream=True, timeout=300) as r:
            r.raise_for_status()
            with dest.open("wb") as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)
        return dest
