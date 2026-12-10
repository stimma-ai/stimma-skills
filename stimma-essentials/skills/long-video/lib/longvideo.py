"""Run a video tool over a video longer than the tool accepts, and rejoin the pieces frame-exactly.

The video is cut into overlapping pieces that each fit the tool. Every piece runs at once. Each
result is trimmed to its own share of the source, so no frame is lost or repeated, and the pieces
are rejoined with ``stimma.join_video``. The source's own sound goes back on at the end.
"""
import asyncio
import hashlib
import json
from fractions import Fraction
from pathlib import Path


async def _frames_and_rate(stimma, path):
    """Exact video frame count, frame rate and audio presence of a file."""
    r = await stimma.ffprobe("-v", "error", "-count_packets", "-show_streams", "-of", "json", str(path))
    streams = json.loads(r.stdout)["streams"]
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    if video is None:
        raise ValueError(f"{path} has no video stream")
    rate = Fraction(video.get("avg_frame_rate") or "0/1")
    if rate <= 0:
        rate = Fraction(video.get("r_frame_rate") or "0/1")
    frames = int(video.get("nb_read_packets") or video.get("nb_frames") or 0)
    if frames <= 0:
        raise ValueError(f"could not count the frames of {path}")
    return frames, rate, any(s.get("codec_type") == "audio" for s in streams)


def plan(total_frames, max_frames, tail_loss=0):
    """The pieces: [{index, start, frames, keep, pad}] covering every source frame exactly once.

    Each piece is at most ``max_frames`` long and starts where the previous piece's kept frames
    end. ``keep`` is how many of its frames go into the result; the frames after them are slack
    for the tool to drop. A piece too short to carry that slack (the last one, usually) is padded
    with ``pad`` copies of its final frame, so the tool's tail loss never reaches kept footage.
    """
    keep = max_frames - tail_loss
    if keep < 1:
        raise ValueError("max_frames must be larger than tail_loss")
    pieces, start = [], 0
    while start < total_frames:
        left = total_frames - start
        frames, kept = min(max_frames, left), min(keep, left)
        # Pad a short piece with copies of its last frame so the tool's tail loss stays in slack.
        pieces.append({"index": len(pieces), "start": start, "frames": frames, "keep": kept,
                       "pad": max(0, kept + tail_loss - frames)})
        start += keep
    return pieces


async def run(stimma, tool, video, *, max_frames, tail_loss=0, max_fps=None, out="long.mp4",
              input_name="input_videos", workdir="long-video", retries=2, **params):
    """Run ``tool`` over all of ``video`` and return a report with the joined file in ``out``.

    ``tool`` is the catalog function (e.g. ``kandinsky6_vsr``). ``max_frames``, ``tail_loss`` (how
    many trailing frames the tool may drop) and ``max_fps`` (the rate it reduces faster clips to)
    come from the tool's description. ``params`` go to every call unchanged. Results are kept in
    ``workdir``, so running the same call again only redoes pieces that are missing.
    """
    work = Path(workdir)
    (work / "pieces").mkdir(parents=True, exist_ok=True)
    source = Path(video)
    frames, rate, has_audio = await _frames_and_rate(stimma, source)

    if max_fps and rate > Fraction(str(max_fps)):
        # The tool would drop frames to reach this rate itself, which breaks the piece math.
        resampled = work / "source.mp4"
        if not resampled.exists():
            await stimma.ffmpeg("-v", "error", "-y", "-i", str(source), "-an", "-vf", f"fps={max_fps}",
                                "-c:v", "libx264", "-crf", "12", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                                str(resampled), timeout=3600)
        frames, rate, _ = await _frames_and_rate(stimma, resampled)
        cut_from = resampled
    else:
        cut_from = source

    pieces = plan(frames, max_frames, tail_loss)
    stat = source.stat()
    key = hashlib.sha256(json.dumps([str(source), stat.st_size, stat.st_mtime_ns, max_frames, tail_loss,
                                     str(max_fps), getattr(tool, "__name__", str(tool)), input_name,
                                     sorted((k, repr(v)) for k, v in params.items())]).encode()).hexdigest()[:16]
    state_file = work / "state.json"
    state = json.loads(state_file.read_text()) if state_file.exists() else {}
    if state.get("key") != key:
        state = {"key": key, "results": {}}

    for p in pieces:
        p["path"] = str(work / "pieces" / f"{key}_{p['index']:03d}.mp4")
        if Path(p["path"]).exists():
            continue
        vf = f"trim=start_frame={p['start']}:end_frame={p['start'] + p['frames']},setpts=PTS-STARTPTS"
        if p["pad"]:
            vf += f",tpad=stop_mode=clone:stop={p['pad']}"
        await stimma.ffmpeg("-v", "error", "-y", "-i", str(cut_from), "-an", "-vf", vf,
                            "-c:v", "libx264", "-crf", "12", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                            p["path"], timeout=3600)

    async def one(p):
        r = await tool(**{input_name: [p["path"]]}, **params)
        state["results"][str(p["index"])] = {"media_id": getattr(r, "media_id", None), "path": str(r.path)}
        state_file.write_text(json.dumps(state, indent=2))

    for attempt in range(retries + 1):
        done = {i for i, r in state["results"].items() if r.get("path") and Path(r["path"]).exists()}
        todo = [p for p in pieces if str(p["index"]) not in done]
        if not todo:
            break
        outcomes = await asyncio.gather(*(one(p) for p in todo), return_exceptions=True)
        failed = [(p["index"], o) for p, o in zip(todo, outcomes) if isinstance(o, BaseException)]
        if failed and attempt == retries:
            raise RuntimeError("pieces failed after retries: " +
                               "; ".join(f"piece {i}: {e}" for i, e in failed))

    segments = []
    for p in pieces:
        result = state["results"][str(p["index"])]
        got, got_rate, _ = await _frames_and_rate(stimma, result["path"])
        if got < p["keep"]:
            raise ValueError(f"piece {p['index']} came back with {got} frames but {p['keep']} are needed; "
                             f"the tool drops more than tail_loss={tail_loss} frames. Rerun with a larger tail_loss.")
        if got_rate != rate:
            raise ValueError(f"piece {p['index']} came back at {float(got_rate):g} fps, not {float(rate):g}; "
                             "pass the rate the tool works at as max_fps")
        p["returned"] = got
        segment = {"media_id": result["media_id"]} if result["media_id"] is not None else {"path": result["path"]}
        segments.append({**segment, "trim_tail": got - p["keep"]})

    joined = work / f"{key}_joined.mp4"
    report = await stimma.join_video(segments, out=str(joined))
    if report["frames"] != frames:
        raise ValueError(f"joined video has {report['frames']} frames, the source has {frames}")

    if has_audio:
        await stimma.ffmpeg("-v", "error", "-y", "-i", str(joined), "-i", str(source), "-map", "0:v:0",
                            "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                            "-movflags", "+faststart", str(out), timeout=3600)
    else:
        await stimma.ffmpeg("-v", "error", "-y", "-i", str(joined), "-map", "0:v:0", "-c:v", "copy",
                            "-movflags", "+faststart", str(out), timeout=3600)

    return {"out": str(out), "frames": frames, "fps": float(rate), "sound": has_audio,
            "pieces": [{k: p[k] for k in ("index", "start", "frames", "keep", "returned")} for p in pieces]}
