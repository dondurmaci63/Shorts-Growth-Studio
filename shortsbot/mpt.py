"""Client for a running MoneyPrinterTurbo server (video rendering)."""

from __future__ import annotations

import logging
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Callable
from urllib.parse import urljoin

import requests

from . import languages

log = logging.getLogger("shortsbot")


class MoneyPrinter:
    def __init__(self, cfg: dict):
        m = cfg["moneyprinter"]
        self.cfg = m
        self.base = m["url"].rstrip("/") + "/"
        self.headers = {"x-api-key": m["api_key"]} if m.get("api_key") else {}
        self._proc: subprocess.Popen | None = None
        self.last_used = 0.0

    # -------------------------------------------------------------- server
    def is_up(self) -> bool:
        try:
            requests.get(urljoin(self.base, "docs"), timeout=5)
            return True
        except requests.RequestException:
            return False

    def harden_config(self) -> None:
        """Only this computer may reach the engine; quieter logging (less disk use)."""
        folder = self.cfg.get("folder")
        if not folder:
            return
        cfg_path, example = Path(folder) / "config.toml", Path(folder) / "config.example.toml"
        try:
            if not cfg_path.exists():
                if not example.exists():
                    return
                cfg_path.write_text(example.read_text(encoding="utf-8"), encoding="utf-8")
            text = cfg_path.read_text(encoding="utf-8")
            new = re.sub(r'(?m)^listen_host\s*=.*$', 'listen_host = "127.0.0.1"', text, count=1)
            new = re.sub(r'(?m)^log_level\s*=\s*"DEBUG"', 'log_level = "WARNING"', new, count=1)
            if new != text:
                cfg_path.write_text(new, encoding="utf-8")
        except OSError as e:
            log.warning("Could not adjust MoneyPrinterTurbo config: %s", e)

    @property
    def started_by_us(self) -> bool:
        return bool(self._proc and self._proc.poll() is None)

    def start_server(self) -> bool:
        """Start MoneyPrinterTurbo from its folder (if configured)."""
        folder = self.cfg.get("folder")
        if not folder or not (Path(folder) / "main.py").exists():
            return False
        if self.is_up():
            return True
        self.harden_config()
        # CREATE_NO_WINDOW | BELOW_NORMAL_PRIORITY_CLASS: no console, PC stays responsive.
        flags = (0x08000000 | 0x00004000) if sys.platform == "win32" else 0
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
            log.info("Stopping MoneyPrinterTurbo")
            self._proc.terminate()
            try:
                self._proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                self._proc.kill()
        self._proc = None

    def ensure_up(self) -> None:
        self.last_used = time.time()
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
            if self.started_by_us:  # restart to load them
                self.stop_server()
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
    def import_music(self, src: Path) -> str | None:
        """Copy one of the user's own (licensed) music files where the engine may read it."""
        folder = self.cfg.get("folder")
        if not folder:
            return None
        import hashlib
        import shutil
        dest_dir = Path(folder) / "storage" / "bgm"
        try:
            dest_dir.mkdir(parents=True, exist_ok=True)
            digest = hashlib.sha1(f"{src.resolve()}|{src.stat().st_size}".encode()).hexdigest()[:12]
            dest = dest_dir / f"sgs-{digest}{src.suffix.lower()}"
            if not dest.exists():
                shutil.copy2(src, dest)
            return str(dest)
        except OSError as e:
            log.warning("Could not use music file %s: %s", src.name, e)
            return None

    def prune_local(self, days: int = 2) -> int:
        """Remove our copies in the engine's local_videos folder after a few days."""
        folder = (self.cfg.get("folder") or "").strip()
        if not folder:
            return 0
        n, cutoff = 0, time.time() - days * 86400
        for p in (Path(folder) / "storage" / "local_videos").glob("sgs_*"):
            try:
                if p.stat().st_mtime < cutoff:
                    p.unlink()
                    n += 1
            except OSError:
                continue
        return n

    def local_materials(self, files: list[str]) -> list[str]:
        """Copy (hard-link when possible) clips into the engine's local_videos folder."""
        import os
        import shutil
        folder = (self.cfg.get("folder") or "").strip()
        if not files or not folder:
            return []
        dest = Path(folder) / "storage" / "local_videos"
        try:
            dest.mkdir(parents=True, exist_ok=True)
        except OSError:
            return []
        out = []
        for f in files:
            src = Path(f)
            target = dest / f"sgs_{src.name}"
            try:
                if not target.exists():
                    try:
                        os.link(src, target)  # no extra disk space
                    except OSError:
                        shutil.copy2(src, target)
                out.append(target.name)  # the engine resolves names inside its local_videos folder
            except OSError:
                continue
        return out

    def make_video(self, subject: str, script: str, terms: list[str], ch: dict, stock_source: str,
                   max_minutes: int = 30, on_progress: Callable[[int], None] | None = None,
                   music: dict | None = None, plain: bool = False, materials: list[str] | None = None,
                   aspect: str = "9:16") -> dict:
        """plain=True (1.3 editor): no captions and no music, the app's editor adds its own.

        materials (1.4): clips the app downloaded itself (exact licence record); they are handed to the
        engine as local files. aspect "16:9" makes a landscape (long) video.
        """
        lng = languages.lang(ch.get("content_language", "en"))
        body = {
            "video_subject": subject,
            "video_script": script,
            "video_language": lng["mpt"],
            "video_aspect": aspect,
            "video_concat_mode": "sequential" if ch.get("match_visuals", True) else "random",
            # 1.2: one clip per sentence, in the order of the script (search terms come ordered)
            "match_materials_to_script": bool(ch.get("match_visuals", True)),
            "video_count": 1,
            "video_source": stock_source or "pixabay",
            "video_clip_duration": int(ch.get("video_clip_duration", 3)),
            "voice_name": languages.channel_voice(ch),
            "voice_rate": languages.channel_rate(ch),
            "voice_volume": 1.0,
            "bgm_type": "",  # no music unless the channel chose a safe source (see Engine._music_for)
            "bgm_volume": float(ch.get("bgm_volume", 0.15)),
            "subtitle_enabled": True,
            "subtitle_position": ch.get("subtitle_position", "center"),
            # short: 2-4 word captions (the script is written in short phrases) · word: one word at a time
            "subtitle_display_mode": "word_by_word" if ch.get("captions") == "word" else "sentence",
            "subtitle_animation": "pop_spring",
            "font_name": lng["font"],
            "font_size": (int(ch.get("font_size", 66)) if ch.get("captions") == "word"
                          else min(int(ch.get("font_size", 66)), 70)),
            "text_fore_color": "#FFFFFF",
            "stroke_color": "#000000",
            "stroke_width": 2.0,
            "n_threads": max(1, min(16, int(self.cfg.get("threads", 2) or 2))),
        }
        if plain:
            body["subtitle_enabled"] = False
            music = None
        if music:
            body.update(music)
        if not body.get("bgm_type"):
            body["bgm_volume"] = 0.0
        if terms:
            body["video_terms"] = terms
        local = self.local_materials(materials or [])
        if local:
            body["video_source"] = "local"
            body["video_materials"] = [{"provider": "local", "url": p, "duration": 0} for p in local]
        task_id = self._post("api/v1/videos", body)["task_id"]
        log.info("Rendering video (task %s)", task_id)
        deadline = time.time() + int(max_minutes) * 60
        last = -1
        while time.time() < deadline:
            time.sleep(5)
            self.last_used = time.time()
            task = self._get(f"api/v1/tasks/{task_id}")
            progress = int(task.get("progress") or 0)
            if progress != last:
                last = progress
                if on_progress:
                    on_progress(progress)
            if task.get("state") == 1 and task.get("videos"):
                task.setdefault("task_id", task_id)
                return task
            if task.get("state") == -1:
                raise RuntimeError(
                    f"Rendering failed at {task.get('failed_stage')}: {task.get('error')}")
        raise RuntimeError("Rendering timed out")

    def preview_voice(self, ch: dict, text: str, dest: Path, max_seconds: int = 120) -> Path:
        """Speak a sample line with the channel's voice (for the "preview voice" button)."""
        lng = languages.lang(ch.get("content_language", "en"))
        body = {"video_script": text, "video_language": lng["mpt"], "voice_name": languages.channel_voice(ch),
                "voice_rate": languages.channel_rate(ch), "voice_volume": 1.0, "bgm_type": "", "bgm_volume": 0.0}
        task_id = self._post("api/v1/audio", body)["task_id"]
        deadline = time.time() + max_seconds
        while time.time() < deadline:
            time.sleep(1.5)
            self.last_used = time.time()
            task = self._get(f"api/v1/tasks/{task_id}")
            if task.get("state") == -1:
                raise RuntimeError(f"Voice preview failed: {task.get('error')}")
            audio = task.get("audio_file")
            if task.get("state") == 1 and audio:
                dest.parent.mkdir(parents=True, exist_ok=True)
                if Path(audio).exists():  # the engine runs on this PC: copy the file directly
                    shutil.copy2(audio, dest)
                else:
                    name = Path(str(audio).replace("\\", "/")).name
                    self.download(f"tasks/{task_id}/{name}", dest)
                return dest
        raise RuntimeError("Voice preview timed out")

    def narration(self, ch: dict, script: str, dest_dir: Path, max_seconds: int = 300) -> tuple[Path, str]:
        """The voice-over and its subtitle timings (same voice and speed as the video)."""
        lng = languages.lang(ch.get("content_language", "en"))
        body = {"video_script": script, "video_language": lng["mpt"], "voice_name": languages.channel_voice(ch),
                "voice_rate": languages.channel_rate(ch), "voice_volume": 1.0, "bgm_type": "", "bgm_volume": 0.0,
                "subtitle_enabled": True}
        task_id = self._post("api/v1/subtitle", body)["task_id"]
        deadline = time.time() + max_seconds
        while time.time() < deadline:
            time.sleep(2)
            self.last_used = time.time()
            task = self._get(f"api/v1/tasks/{task_id}")
            if task.get("state") == -1:
                raise RuntimeError(f"Voice-over failed: {task.get('error')}")
            srt = task.get("subtitle_path")
            if task.get("state") == 1 and srt:
                dest_dir.mkdir(parents=True, exist_ok=True)
                audio = dest_dir / "narration.mp3"
                sub = dest_dir / "narration.srt"
                self._fetch(task_id, srt, sub)
                self._fetch(task_id, task.get("audio_file") or "audio.mp3", audio)
                return audio, sub.read_text(encoding="utf-8", errors="replace")
        raise RuntimeError("Voice-over timed out")

    def _fetch(self, task_id: str, ref: str, dest: Path) -> Path:
        """Copy a task file: directly when the engine runs on this PC, else over HTTP."""
        if Path(ref).is_file():
            shutil.copy2(ref, dest)
            return dest
        name = Path(str(ref).replace("\\", "/")).name
        return self.download(f"tasks/{task_id}/{name}", dest)

    def download(self, url: str, dest: Path) -> Path:
        full = url if url.startswith("http") else urljoin(self.base, url.lstrip("/"))
        dest.parent.mkdir(parents=True, exist_ok=True)
        with requests.get(full, headers=self.headers, stream=True, timeout=300) as r:
            r.raise_for_status()
            with dest.open("wb") as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)
        return dest
