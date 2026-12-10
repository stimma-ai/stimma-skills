"""longvideo on a synthetic clip, with a fake tool that drops trailing frames like Kandinsky VSR."""
import asyncio
import json
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "long-video" / "lib"))
import longvideo  # noqa: E402

pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")

W, H = 64, 48


def run(*args):
    proc = subprocess.run([*map(str, args)], capture_output=True, text=True)
    if proc.returncode:
        raise RuntimeError(proc.stderr)
    return SimpleNamespace(stdout=proc.stdout, stderr=proc.stderr)


class FakeStimma:
    """The SDK calls longvideo uses, run in the current directory like run_code does."""

    async def ffmpeg(self, *args, **_):
        return await asyncio.to_thread(run, "ffmpeg", *args)

    async def ffprobe(self, *args, **_):
        return await asyncio.to_thread(run, "ffprobe", *args)

    async def join_video(self, segments, out="joined.mp4"):
        """Frame-exact trim and concat, like the real one, minus the library bookkeeping."""
        inputs, filters, total = [], [], 0
        for i, s in enumerate(segments):
            count = int(json.loads((await self.ffprobe(
                "-v", "error", "-count_packets", "-show_streams", "-of", "json", s["path"])).stdout
            )["streams"][0]["nb_read_packets"])
            end = count - s.get("trim_tail", 0)
            inputs += ["-i", s["path"]]
            filters.append(f"[{i}:v]trim=start_frame=0:end_frame={end},setpts=PTS-STARTPTS[v{i}]")
            total += end
        filters.append("".join(f"[v{i}]" for i in range(len(segments))) + f"concat=n={len(segments)}:v=1:a=0[v]")
        await self.ffmpeg("-v", "error", "-y", *inputs, "-filter_complex", ";".join(filters), "-map", "[v]",
                          "-c:v", "libx264", "-crf", "4", "-pix_fmt", "yuv444p", "-fps_mode:v", "passthrough", out)
        return {"out": out, "frames": total}


def level(i):
    """Each frame is one flat gray, unique within the test clip, so frame order can be read back."""
    return 16 + (i * 7) % 224


def write_source(path, frames, fps):
    raw = path.with_suffix(".gray")
    np.stack([np.full((H, W), level(i), np.uint8) for i in range(frames)]).tofile(raw)
    run("ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{W}x{H}",
        "-framerate", fps, "-i", raw, "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000",
        "-c:v", "libx264", "-crf", "0", "-pix_fmt", "yuv444p", "-c:a", "aac", "-shortest", path)


def read_levels(path):
    out = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                         capture_output=True, check=True).stdout
    w = int(json.loads(run("ffprobe", "-v", "error", "-show_streams", "-of", "json", path).stdout)["streams"][0]["width"])
    frames = np.frombuffer(out, np.uint8).reshape(-1, w * w * H // W)
    return [int(round(f.mean())) for f in frames]


def fake_upscaler(max_frames, drop):
    """Upscales 2x, reads at most max_frames, and drops drop(call) trailing frames."""
    calls = []

    async def kandinsky_like(*, input_videos, scale_factor=2):
        src = input_videos[0]
        out = f"up_{len(calls):03d}.mp4"
        n = int(json.loads(run("ffprobe", "-v", "error", "-count_packets", "-show_streams", "-of", "json",
                               src).stdout)["streams"][0]["nb_read_packets"])
        keep = min(n, max_frames) - drop(len(calls))
        calls.append(src)
        await asyncio.to_thread(run, "ffmpeg", "-v", "error", "-y", "-i", src, "-vf",
                                f"trim=end_frame={keep},scale={W * scale_factor}:{H * scale_factor}:flags=neighbor",
                                "-c:v", "libx264", "-crf", "0", "-pix_fmt", "yuv444p", out)
        return SimpleNamespace(path=out, media_id=None)

    kandinsky_like.calls = calls
    return kandinsky_like


def test_plan_covers_every_frame_once():
    for total in (1, 26, 27, 29, 30, 31, 55, 101, 8570):
        pieces = longvideo.plan(total, 30, 4)
        kept = [f for p in pieces for f in range(p["start"], p["start"] + p["keep"])]
        assert kept == list(range(total))
        assert all(p["frames"] + p["pad"] <= 30 for p in pieces)
        assert all(p["frames"] + p["pad"] - p["keep"] >= 4 for p in pieces)


async def test_whole_video_comes_back_in_order_with_sound(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    write_source(tmp_path / "src.mp4", 101, "24")
    tool = fake_upscaler(30, drop=lambda k: (0, 4, 2, 3)[k % 4])

    report = await longvideo.run(FakeStimma(), tool, "src.mp4", max_frames=30, tail_loss=4,
                                 fps=24, out="long.mp4", scale_factor=2)

    assert report["frames"] == 101
    assert len(tool.calls) == len(longvideo.plan(101, 30, 4))
    assert read_levels("long.mp4") == [level(i) for i in range(101)]
    streams = json.loads(run("ffprobe", "-v", "error", "-show_streams", "-of", "json", "long.mp4").stdout)["streams"]
    assert {s["codec_type"] for s in streams} == {"video", "audio"}
    assert next(s for s in streams if s["codec_type"] == "video")["width"] == W * 2

    # A second run reuses every finished piece.
    again = await longvideo.run(FakeStimma(), tool, "src.mp4", max_frames=30, tail_loss=4,
                                fps=24, out="long2.mp4", scale_factor=2)
    assert again["frames"] == 101
    assert len(tool.calls) == len(longvideo.plan(101, 30, 4))


async def test_faster_source_is_brought_to_the_tools_rate(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    write_source(tmp_path / "src.mp4", 90, "30")  # 3 s at 30 fps -> 72 frames at 24 fps
    tool = fake_upscaler(30, drop=lambda k: 4)

    report = await longvideo.run(FakeStimma(), tool, "src.mp4", max_frames=30, tail_loss=4,
                                 fps=24, out="long.mp4")

    assert report["fps"] == 24
    assert report["frames"] == 72


async def test_more_loss_than_declared_stops_before_joining(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    write_source(tmp_path / "src.mp4", 60, "24")
    tool = fake_upscaler(30, drop=lambda k: 6)

    with pytest.raises(ValueError, match="larger tail_loss"):
        await longvideo.run(FakeStimma(), tool, "src.mp4", max_frames=30, tail_loss=4, out="long.mp4")
    assert not Path("long.mp4").exists()


async def test_sound_that_runs_short_never_cuts_the_picture(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    write_source(tmp_path / "full.mp4", 96, "24")
    run("ffmpeg", "-v", "error", "-y", "-i", "full.mp4", "-c:v", "copy", "-af", "atrim=end=1", "-c:a", "aac", "src.mp4")
    tool = fake_upscaler(30, drop=lambda k: 3)

    report = await longvideo.run(FakeStimma(), tool, "src.mp4", max_frames=30, tail_loss=4, out="long.mp4")

    assert report["frames"] == 96
    assert read_levels("long.mp4") == [level(i) for i in range(96)]
