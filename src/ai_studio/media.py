"""Video quality checks and editing with ffmpeg/ffprobe."""
from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

REVIEW_CHECKLIST = """# Human review - item {id}

Watch the full video at normal speed and once frame-by-frame around fast motion.

- [ ] Face matches the reference character (eyes, freckles, hair, face shape)
- [ ] Identity stays the same from first to last frame
- [ ] Hands and fingers look normal (count them)
- [ ] No body morphing, melting or impossible joints
- [ ] Clothing and background stay consistent
- [ ] Movement looks physically plausible and safe to copy
- [ ] Nothing sexualised, no real brand logos, no real people in the frame
- [ ] Caption includes the AI disclosure line
- [ ] Audio is royalty-free / licensed for this use

Approve with:  ai-studio approve {id}
Reject with:   ai-studio reject {id} --reason "..."
"""


def require_ffmpeg() -> None:
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            raise RuntimeError(f"{tool} not found. Install FFmpeg: https://ffmpeg.org/download.html")


def probe(path: str | Path) -> dict:
    require_ffmpeg()
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(path)],
        capture_output=True, text=True, check=True).stdout
    return json.loads(out)


@dataclass
class QCResult:
    passed: bool
    width: int = 0
    height: int = 0
    duration: float = 0.0
    has_audio: bool = False
    problems: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def quality_check(path: str | Path, min_s: float = 5, max_s: float = 90) -> QCResult:
    info = probe(path)
    video = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    if video is None:
        return QCResult(False, problems=["No video stream found."])
    w, h = int(video["width"]), int(video["height"])
    dur = float(info["format"].get("duration", 0))
    has_audio = any(s["codec_type"] == "audio" for s in info["streams"])
    r = QCResult(True, w, h, dur, has_audio)
    if abs(w / h - 9 / 16) > 0.02:
        r.warnings.append(f"Aspect ratio {w}x{h} is not 9:16 - `edit` will pad/crop it.")
    if h < 1280:
        r.warnings.append(f"Low resolution ({w}x{h}); 1080x1920 is recommended.")
    if dur < min_s:
        r.problems.append(f"Too short ({dur:.1f}s < {min_s}s).")
    if dur > max_s:
        r.warnings.append(f"Long clip ({dur:.1f}s); `edit` will trim to {max_s}s.")
    r.passed = not r.problems
    return r


def edit_reel(src: str | Path, dst: str | Path, width: int = 1080, height: int = 1920,
              max_seconds: float = 30, audio: str | Path | None = None, crf: int = 23) -> Path:
    """Fit to 9:16 (scale + crop), trim, optionally lay a royalty-free audio track with fades."""
    require_ffmpeg()
    dst = Path(dst)
    duration = min(float(probe(src)["format"]["duration"]), max_seconds)
    vf = (f"scale={width}:{height}:force_original_aspect_ratio=increase,"
          f"crop={width}:{height},fps=30,format=yuv420p")
    cmd = ["ffmpeg", "-y", "-i", str(src)]
    if audio:
        fade_out = max(duration - 1.0, 0)
        cmd += ["-i", str(audio), "-map", "0:v:0", "-map", "1:a:0",
                "-af", f"afade=t=in:d=0.5,afade=t=out:st={fade_out:.2f}:d=1",
                "-c:a", "aac", "-b:a", "192k"]
    else:
        cmd += ["-an"]
    cmd += ["-t", f"{duration:.2f}", "-vf", vf, "-c:v", "libx264", "-preset", "veryfast",
            "-crf", str(crf), "-movflags", "+faststart", str(dst)]
    subprocess.run(cmd, check=True, capture_output=True)
    return dst
