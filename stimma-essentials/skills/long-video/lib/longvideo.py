"""Run a video tool over a video longer than the tool accepts, and rejoin the pieces frame-exactly.

The video is cut into overlapping pieces that each fit the tool. After checking the first result,
the remaining pieces run in parallel. Each result is trimmed to its own share of the source, so no frame
is lost or repeated. The pieces are rejoined with ``stimma.join_video``. The source's own sound goes back on at the end.
"""
import asyncio
import hashlib
import json
import uuid
from fractions import Fraction
from pathlib import Path


async def _frames_and_rate(stimma, path):
    """Exact video frame count, frame rate and audio presence of a file."""
    r = await stimma.ffprobe("-v", "error", "-count_packets", "-show_streams", "-of", "json", str(path), check=False)
    if r.returncode:
        raise ValueError(f"could not probe {path}: {r.stderr}")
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


async def _encode(stimma, path, *args):
    """Write ``path`` with ffmpeg, publishing it only once the encode has finished."""
    partial = path.with_name(f"partial_{uuid.uuid4().hex}_{path.name}")
    try:
        await stimma.ffmpeg("-v", "error", "-y", *args, "-c:v", "libx264", "-crf", "12", "-preset", "veryfast",
                            "-pix_fmt", "yuv420p", str(partial), timeout=3600)
        partial.replace(path)
    finally:
        partial.unlink(missing_ok=True)


async def run(stimma, tool, video, *, max_frames, tail_loss=0, fps=None, out="long.mp4",
              input_name="input_videos", workdir="long-video", **params):
    """Run ``tool`` over all of ``video`` and return a report with the joined file in ``out``.

    ``tool`` is the catalog function (e.g. ``kandinsky6_vsr``). ``max_frames``, ``tail_loss`` (how
    many trailing frames the tool may drop) and ``fps`` (the frame rate the tool works at; the
    source is converted to it first) come from the tool's description. ``params`` go to every
    call unchanged. Results are kept in ``workdir``, so calling it again only redoes pieces that
    are missing.
    """
    source = Path(video)
    stat = source.stat()
    key = hashlib.sha256(json.dumps([str(source), stat.st_size, stat.st_mtime_ns, max_frames, tail_loss,
                                     str(fps), getattr(tool, "__name__", str(tool)), input_name,
                                     sorted((k, repr(v)) for k, v in params.items())]).encode()).hexdigest()[:16]
    work = Path(workdir) / key
    work.mkdir(parents=True, exist_ok=True)

    frames, rate, has_audio = await _frames_and_rate(stimma, source)
    cut_from = source
    if fps and rate != Fraction(str(fps)):
        # The tool would retime the clip itself, which breaks the frame math.
        cut_from = work / "source.mp4"
        if not cut_from.exists():
            await _encode(stimma, cut_from, "-i", str(source), "-an", "-vf", f"fps={fps}")
        frames, rate, _ = await _frames_and_rate(stimma, cut_from)

    pieces = plan(frames, max_frames, tail_loss)
    state_file = work / "state.json"
    state = json.loads(state_file.read_text()) if state_file.exists() else {"results": {}}

    async def encode_piece(p):
        p["path"] = work / f"piece_{p['index']:03d}.mp4"
        if p["path"].exists():
            return
        vf = f"trim=start_frame={p['start']}:end_frame={p['start'] + p['frames']},setpts=PTS-STARTPTS"
        if p["pad"]:
            vf += f",tpad=stop_mode=clone:stop={p['pad']}"
        await _encode(stimma, p["path"], "-i", str(cut_from), "-an", "-vf", vf)

    async def validate(p, result):
        got, got_rate, _ = await _frames_and_rate(stimma, result["path"])
        if got < p["keep"]:
            raise ValueError(f"piece {p['index']} came back with {got} frames but {p['keep']} are needed; "
                             f"the tool drops more than tail_loss={tail_loss} frames. Rerun with a larger tail_loss.")
        if got_rate != rate:
            raise ValueError(f"piece {p['index']} came back at {float(got_rate):g} fps, not {float(rate):g}; "
                             "pass the rate the tool works at as fps")
        p["returned"] = got
        return result

    # Bound local FFmpeg work even when resuming many cached pieces.
    local = asyncio.Lock()

    async def one(p):
        key = str(p["index"])
        async with local:
            cached = state["results"].get(key)
            if cached and Path(cached["path"]).exists():
                try:
                    return await validate(p, cached)
                except ValueError:
                    # Old runs saved results before checking their timing.
                    del state["results"][key]
                    state_file.write_text(json.dumps(state, indent=2))

            await encode_piece(p)
        r = await tool(**{input_name: [str(p["path"])]}, **params)
        async with local:
            result = await validate(p, {"media_id": getattr(r, "media_id", None), "path": str(r.path)})
        state["results"][key] = result
        state_file.write_text(json.dumps(state, indent=2))
        return result

    # Fail before cutting or submitting the rest if the tool retimes or truncates.
    first = await one(pieces[0])
    outcomes = await asyncio.gather(*(one(p) for p in pieces[1:]), return_exceptions=True)
    failed = [(p["index"], o) for p, o in zip(pieces[1:], outcomes) if isinstance(o, BaseException)]
    if failed:
        raise RuntimeError(f"{len(failed)} of {len(pieces)} pieces failed; call run again with the same "
                           "arguments to redo only those. " + "; ".join(f"piece {i}: {e}" for i, e in failed))

    segments = []
    for p, result in zip(pieces, [first, *outcomes]):
        segment = {"media_id": result["media_id"]} if result["media_id"] is not None else {"path": result["path"]}
        segments.append({**segment, "trim_tail": p["returned"] - p["keep"]})

    joined = work / "joined.mp4"
    report = await stimma.join_video(segments, out=str(joined))
    if report["frames"] != frames:
        raise ValueError(f"joined video has {report['frames']} frames, the source has {frames}")

    # The picture sets the length: sound that runs short is padded with silence, never the reverse.
    sound_in = ["-i", str(source)] if has_audio else []
    sound_out = ["-map", "1:a:0", "-af", "apad", "-c:a", "aac", "-b:a", "192k"] if has_audio else []
    await stimma.ffmpeg("-v", "error", "-y", "-i", str(joined), *sound_in, "-map", "0:v:0", *sound_out,
                        "-c:v", "copy", "-t", str(float(frames / rate)), "-movflags", "+faststart", str(out),
                        timeout=3600)
    delivered, _, _ = await _frames_and_rate(stimma, out)
    if delivered != frames:
        raise ValueError(f"{out} has {delivered} frames, the source has {frames}")

    return {"out": str(out), "frames": frames, "fps": float(rate), "sound": has_audio,
            "pieces": [{k: p[k] for k in ("index", "start", "frames", "keep", "returned")} for p in pieces]}
