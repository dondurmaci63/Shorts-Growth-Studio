"""Channel branding on finished videos: logo watermark in the corner and a short end card.

Uses the ffmpeg that comes with the video engine (or one on PATH). If anything goes
wrong the original video is kept, so branding can never break an upload.
"""
from __future__ import annotations

import logging
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import requests

from . import config, languages

log = logging.getLogger("shortsbot")
OUTRO_SECONDS = 2.5
_NO_WINDOW = (0x08000000 | 0x00004000) if sys.platform == "win32" else 0  # no console, below normal priority


def find_ffmpeg(cfg: dict) -> str | None:
    folder = (cfg.get("moneyprinter", {}).get("folder") or "").strip()
    if folder:
        root = Path(folder)
        for pattern in (".venv/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg*",
                        ".venv/lib/python*/site-packages/imageio_ffmpeg/binaries/ffmpeg*",
                        "venv/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg*",
                        "lib/ffmpeg/ffmpeg*", "ffmpeg*.exe"):
            for p in sorted(root.glob(pattern)):
                if p.is_file() and not p.name.endswith((".txt", ".md")):
                    return str(p)
    return shutil.which("ffmpeg")


def font_for(cfg: dict, ch: dict) -> Path | None:
    folder = (cfg.get("moneyprinter", {}).get("folder") or "").strip()
    name = languages.lang(ch.get("content_language", "en"))["font"]
    if folder and (Path(folder) / "resource" / "fonts" / name).exists():
        return Path(folder) / "resource" / "fonts" / name
    return None


def logo_path(ch: dict, thumbnail_url: str = "") -> Path | None:
    """The channel's own logo file (brand kit) or its YouTube picture, downloaded once a week."""
    own = Path(ch.get("brand_logo") or "")
    if ch.get("brand_logo") and own.is_file() and own.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
        return own
    dest = config.channel_dir(ch["id"]) / "logo.jpg"
    fresh = dest.exists() and time.time() - dest.stat().st_mtime < 7 * 86400
    if thumbnail_url and not fresh:
        try:
            r = requests.get(thumbnail_url, timeout=20)
            if r.status_code == 200 and len(r.content) > 500:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(r.content)
        except requests.RequestException as e:
            log.info("Channel logo download failed: %s", e)
    return dest if dest.exists() else None


def duration(ffmpeg: str, video: Path) -> float:
    p = subprocess.run([ffmpeg, "-hide_banner", "-i", str(video)], capture_output=True, text=True,
                       creationflags=_NO_WINDOW, timeout=60)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", p.stderr)
    if not m:
        return 0.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def build_filter(dur: float, has_logo: bool, watermark: bool, outro: bool, has_font: bool,
                 threads: int = 2, logo: str = "[1:v]", color: str = "0xFFD54F") -> str:
    """ffmpeg filter graph. All files are referenced by short relative names (no Windows ':')."""
    start = max(0.0, dur - OUTRO_SECONDS)
    chains, last = [], "[0:v]"
    if outro:
        chains.append(f"{last}drawbox=x=0:y=ih*0.36:w=iw:h=ih*0.28:color=black@0.6:t=fill:"
                      f"enable='gte(t,{start:.2f})'[v1]")
        last = "[v1]"
    if has_logo:
        round_mask = "geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='if(lte(hypot(X-W/2,Y-H/2),W/2-1),255,0)'"
        splits = (1 if watermark else 0) + (1 if outro else 0)
        if splits:
            chains.append(f"{logo}scale=240:240,format=rgba,{round_mask},split={splits}"
                          + ("[lw]" if watermark else "") + ("[lo]" if outro else ""))
        if watermark:
            chains.append("[lw]scale=110:110,colorchannelmixer=aa=0.8[lw2]")
            chains.append(f"{last}[lw2]overlay=W-w-40:70:enable='lt(t,{start:.2f})'[v2]")
            last = "[v2]"
        if outro:
            chains.append(f"{last}[lo]overlay=(W-w)/2:H*0.38:enable='gte(t,{start:.2f})'[v3]")
            last = "[v3]"
    if outro and has_font:
        common = f"fontfile='brand_font{{ext}}':fontcolor={{color}}:x=(w-text_w)/2:enable='gte(t,{start:.2f})'"
        chains.append(f"{last}drawtext=textfile='brand_name.txt':fontsize=66:y=h*0.53:"
                      + common.format(ext="{ext}", color="white") + "[v4]")
        chains.append("[v4]drawtext=textfile='brand_sub.txt':fontsize=54:y=h*0.59:"
                      + common.format(ext="{ext}", color=color) + "[v5]")
        last = "[v5]"
    if last == "[0:v]":
        return ""
    chains[-1] = chains[-1].rsplit("[", 1)[0] + "[vout]"
    return ";\n".join(chains)


def prepare(cfg: dict, ch: dict, work: Path, channel_title: str = "", thumbnail_url: str = "") -> dict:
    """Copy the logo, font and text files the branding filter needs into `work`."""
    outro = bool(ch.get("outro", True))
    logo = logo_path(ch, thumbnail_url)
    font = font_for(cfg, ch)
    tmp: list[Path] = []
    has_logo = bool(logo)
    logo_name = "brand_logo.jpg"
    if has_logo:
        logo_name = "brand_logo" + (logo.suffix.lower() if logo.suffix.lower() in (".png", ".webp") else ".jpg")
        shutil.copy2(logo, work / logo_name)
        tmp.append(work / logo_name)
    name = channel_title or ch.get("youtube_title") or ch.get("name", "")
    has_font = bool(font) and outro
    ext = font.suffix if font else ".ttf"
    if has_font:
        shutil.copy2(font, work / f"brand_font{ext}")
        (work / "brand_name.txt").write_text(name[:40], encoding="utf-8")
        sub = languages.SUBSCRIBE.get(ch.get("content_language", "en"), languages.SUBSCRIBE["en"])
        (work / "brand_sub.txt").write_text(sub, encoding="utf-8")
        tmp += [work / f"brand_font{ext}", work / "brand_name.txt", work / "brand_sub.txt"]
    return {"has_logo": has_logo, "has_font": has_font, "ext": ext, "tmp": tmp, "logo_name": logo_name,
            "color": "0x" + (ch["brand_color"] if re.fullmatch(r"#[0-9a-fA-F]{6}", ch.get("brand_color") or "")
                             else "#FFD54F").lstrip("#").upper()}


def apply(cfg: dict, ch: dict, video: Path, channel_title: str = "", thumbnail_url: str = "") -> bool:
    """Brand the video in place. Returns True if it was changed."""
    watermark, outro = bool(ch.get("watermark", True)), bool(ch.get("outro", True))
    if not (watermark or outro):
        return False
    ffmpeg = find_ffmpeg(cfg)
    if not ffmpeg:
        log.info("Branding skipped: ffmpeg not found")
        return False
    work = video.parent
    tmp_files = []
    try:
        dur = duration(ffmpeg, video)
        if dur < 4:
            return False
        prep = prepare(cfg, ch, work, channel_title, thumbnail_url)
        tmp_files += prep["tmp"]
        has_logo, has_font, ext = prep["has_logo"], prep["has_font"], prep["ext"]
        out = work / (video.stem + ".brand.mp4")
        tmp_files.append(out)
        threads = str(max(1, min(16, int(cfg.get("moneyprinter", {}).get("threads", 2) or 2))))
        # Second try without text, in case this ffmpeg build has no font support.
        for with_text in ([True, False] if has_font else [False]):
            graph = build_filter(dur, has_logo, watermark, outro, with_text,
                                 color=prep["color"]).replace("{ext}", ext)
            if not graph:
                return False
            cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", video.name]
            if has_logo:
                cmd += ["-loop", "1", "-i", prep["logo_name"]]
            cmd += ["-filter_complex", graph.replace("\n", ""), "-map", "[vout]", "-map", "0:a?",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
                    "-threads", threads, "-c:a", "copy", "-shortest", "-movflags", "+faststart", out.name]
            p = subprocess.run(cmd, cwd=str(work), capture_output=True, text=True, timeout=900,
                               creationflags=_NO_WINDOW)
            if p.returncode == 0 and out.exists() and out.stat().st_size >= 10_000:
                break
            log.warning("Branding attempt failed: %s", (p.stderr or "")[-400:])
        else:
            log.warning("Branding failed, keeping the original video")
            return False
        if abs(duration(ffmpeg, out) - dur) > 1.0:
            log.warning("Branding changed the video length, keeping the original")
            return False
        out.replace(video)
        tmp_files.remove(out)
        return True
    except (OSError, subprocess.SubprocessError) as e:
        log.warning("Branding skipped: %s", e)
        return False
    finally:
        for f in tmp_files:
            try:
                f.unlink(missing_ok=True)
            except OSError:
                pass
