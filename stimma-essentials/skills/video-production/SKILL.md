---
name: video-production
display_name: Video Production
description: "Producing finished video from separately generated clips: continuations and long takes, loops, talking heads, multi-shot sequences, and joining generated clips with seamkit."
author: system
tags: [video, loop, continuation, extend, long take, transition, seams, talking head, editing]
environments:
  chat: true
  flow: false
provides: [seamkit]
---

# Video Production

A single generation is easy. Making several generated clips play as one is where video
work goes wrong. This skill covers making the clips and joining them so the joins don't
show. It is about clips generated separately: pieces of one continuous video (split to fit
a tool and put back together) rejoin frame-exactly with no seam work, which the Long Video
skill does.

Use **Tool Selection** to pick a model family. Each video tool's own instructions
record what it can do and how it misbehaves (pin types, maximum length and frame
rate, crops, audio limits). Read them before planning around a tool.

## What goes wrong at a join

Every join between two generated clips can carry any of these:

- **Exposure and color offset.** Each run lands at its own exposure, usually a
  small gain change shared across all three channels. It shows as a pulse at the
  seam even when everything else matches.
- **A repeated frame.** A clip pinned to a frame starts or ends on a copy of it.
  Splice it in as-is and the frame plays twice, which reads as a hitch.
- **A head that pops.** The first frame of an image-to-video clip is often the
  reference image itself, crisper than the frames after it. It pops for one frame.
- **A motion jump.** A still pin fixes position, not speed. Two clips can meet on
  the same frame and still visibly change speed or direction.
- **An audio jump.** Loudness, room tone and ambience change between runs, and a
  hard splice clicks.
- **A slow start.** Image-to-video often opens with a lull while motion builds
  from the still. Loop or join across a lull and the rhythm breaks.

`seamkit` fixes the exposure offset, repeated frames, popping heads and audio
mechanically, and measures motion. Motion is fixed by choosing which part of
each clip to use, by how you pin, and by where you put the join.

## Working rules

**Prompt what changes, not what a pin shows.** A start image or a pinned frame or
clip already sets how everything looks. Write the motion, the camera (say "static
shot" when it should hold) and what must stay; never describe the people, clothes,
place or light it shows. A second description that differs even slightly makes the
model jump or cut to reconcile the two. A cut or jump right after a pin almost always
means the prompt conflicts with the pin: fix the prompt before blaming the tool.

**Cuts are free.** If the story allows a cut, cut. A cut needs no matching at all.
Cuts written into one prompt (shot syntax in MiniMax H3) are better still: the model
keeps the look consistent across them. Use a continuous join only when the shot must
be continuous.

**Make joins with the model that made the footage.** A bridge or continuation from a
different model, especially an older one, looks different from the footage around it
and stands out. For H3 footage, bridge and continue with H3 keyframes. For footage the
user shot, prefer a cut.

**Put joins where there's motion.** A join disappears under a fast action or something
crossing the frame, and shows in slow, static moments. When you can only pin stills,
join where motion momentarily stops: a held pose, the turn of a swing.

**Work at the tool's frame rate, within its maximum length.** Every clip in a join
must share one frame rate.

## Continue a clip, or build a long take

Local MiniMax H3 Text to Video, pinning the previous segment's last 39 frames (1.625
seconds at 24 fps) with sound at 0. Prompt only what happens next and how the camera
behaves; never pass the first segment's start image, since the pin already carries the
look. Check where the previous segment's motion fades (`seamkit.motion`) and continue
from before a slow ending.

A pinned library video supplies its stored generation state automatically when the
tool can use it; keep using the ordinary media ID and keyframe arguments. Assemble with
`seamkit.join(stimma, segments, out="long.mp4", preserve_state=True)`, giving each
continuation's `overlap` in frames. This removes the overlap without matching,
crossfading or mixing.

Each continuation starts from the last one's output, so identity, exposure and
saturation drift a little with every hop.

## Loop a clip

Choose the loop window first: leave out a few frames at each end (2–4 at 24 fps), and
if `seamkit.motion` says the clip settles late or fades early, start or end the window
there. Generate a bridge from the window's end back to its start with local MiniMax H3,
pinning the window's last second (with sound) at 0 and its first second at the end.
Join with `loop=True`: the locked source with `trim_head` / `trim_tail` for the window,
then the bridge, with `overlap` set to the pinned frame count on both segments (the
bridge's covers the first join, the source's covers the wrap).

## Talking head and dialogue

If the user asked to see the script, put all of it in `ask_user`'s `content` and generate
nothing until they answer. If they said to go straight through, show it and carry on.

Choose the voice for the person on screen: gender, age, accent and manner. A speech
tool's default voice is just the first in its list and is often wrong for the character.
You can't hear the result, so go by the voice's description, then make one line in that
voice and let the user hear it before generating the rest or any video that lip-syncs
to it, unless they said to go straight through.

Split the script at sentence boundaries, generate one line per segment, and **cut**
between segments: change the angle, or cut to B-roll. Keep the voice consistent with a
voice reference on every segment (`input_audios` on H3 Reference to Video), plus the
same face reference images. If the user supplies the voiceover, fix its timing before
generating any video.

## Multi-shot sequence

Write the cuts into one generation when the shots fit its length. Across separate
generations, keep identity with the same reference images and voice, and join with
`cut=True`. Run seamkit anyway, so every clip is encoded once, consistently.

## seamkit

`import seamkit` in `run_code`. Every call is async, takes `stimma` first, and works
on workspace paths (`stimma.library.get(media_id)` gives a library item's path).
This index covers the common calls; the public docstrings describe further
controls and the limits of each measurement.

| call | returns |
|---|---|
| `join(stimma, segments, out=None, *, loop=False, match=True, audio="auto", pace=True, repair=True, fps=None, preserve_state=False, audio_xfade=0.06, audio_search=0.25)` | `{frames, fps, out, warnings, seams: [{between, before, moment, after, fit, at_frame, slow_frames_left_out}], segments: [{index, path, locked, frames_used, trim_head, trim_tail, actions}], audio_gains_db, sound}` |
| `check(stimma, segments_or_path, *, loop=False)` | the same report without writing: no `out` or `after` |
| `motion(stimma, path)` | `{duration, fps, per_second, settles_at, fades_at}` |
| `cuts(stimma, path, *, ignore_before=0, seams=None, min_confidence=0.5)` | `{duration, fps, checked_from, continuous, cuts: [{at, frame, confidence, at_seam}]}` |
| `drift(stimma, video_or_segments, *, reference=None, window=4.0, limits=None)` | `{ok, summary, worst, windows: [{start, end, flags, ...}]}` |
| `anchors(stimma, source, stills, *, limits=None, framing_tolerance=1.12)` | `{ok, summary, stills: [{path, aspect, framing_scale, comparable, flags, ...}]}` |
| `probe(stimma, path)` | `{width, height, fps, duration, color_range, color_space, has_audio}` |

Times are in seconds; `before` and `after` are `{median_delta_rgb, motion_step_ratio}`;
`moment` is `{jump, ratio, same}`; `sound` (with an `audio=` track) is
`{track, picture_s, track_s, note}`.

```python
import seamkit
report = await seamkit.join(stimma, [
    {"path": "source.mp4", "lock": True},
    "bridge.mp4",
], "loop.mp4", loop=True)
```

Each segment is a path, or a dict with:

- `lock: True` for footage that must not change (the user's clip, a loop's source).
  Unlocked segments get a gain and offset fitted at each end and ramped between;
  if nothing is locked, the first segment is the color reference. Only segments
  you didn't lock are retimed or repaired.
- `overlap: N` when this segment's first N frames show the same moments as the
  previous segment's last N (a pinned clip): they're crossfaded, picture and sound.
  For local H3, N is the pinned clip's frame count rounded to 17k+5 (about 1 second
  pins 22 frames). In a loop, `overlap` on the first segment means the bridge's tail
  repeats the first segment's head.
- `cut: True` when the join into this segment is a deliberate cut. Nothing is
  matched, trimmed or blended there.
- `trim_head` / `trim_tail` to drop frames yourself. Repeated pinned frames and
  popping head frames are dropped automatically.

Options: `loop=True` joins the end back to the start. `audio="auto"` joins each
segment's sound, matches loudness and switches at the quietest moment near each
seam, so speech isn't cut mid-word or doubled; `"loop"` loops the locked segments'
sound; `"none"` drops it. A path is the take's own sound track, for segments pinned
to its slices: every frame keeps its place on it (no automatic drops or pacing).
`pace=True` leaves out slow frames next to a hard seam and blends two across it;
`repair=True` replaces repeated frames with interpolated ones; `fps=` resamples as a
last resort. The output is H.264, BT.709, encoded once. `preserve_state=True` cuts
hard after each overlap and keeps stored state on the joined file, so the joins can
show; to extend a finished take, pin its last segment from the library instead.

`motion`'s `settles_at` and `fades_at` bound where a clip actually moves. `cuts`
finds hard cuts: pass the pinned length as `ignore_before` for a continuation and
your own join times as `seams`, so a cut you made is marked `at_seam`; a slow change
of shot can pass unflagged. `drift` compares each stretch of a take with its opening
(framing with `reference`, such as the start image); a planned change flags too, so
read flags against the plan.

### Read the report

Per seam, `median_delta_rgb` is the level difference and `motion_step_ratio` the
jump over a normal frame step; each segment lists its `actions`.

- **`moment.same` is false (a warning says "different moments"):** pacing and
  blending smooth the numbers, not what the eye sees. Regenerate the
  later clip with a stronger pin, or mark a wanted cut `cut=True`.
- **After:** deltas within 1–2 levels and a motion ratio under about 2 usually don't
  show. These are screening signals, not proof: play the take around each seam.
- **`motion_step_ratio` well above 2 after the join:** the motion jumps, and color
  can't fix that. Regenerate the bridge with a stronger pin, move the join, or cut.
- **`fit.kind` is `range-mismatch`, or `warnings` mention color range or matrix:** a
  file was converted wrongly somewhere. Fix the source file, not the correction.
- **"left the seam uncorrected":** the sides don't look like one shot. Mark a
  deliberate cut `cut=True`; otherwise the bridge missed its pin, so regenerate it.

Then `view_image` the frames either side of each seam: numbers catch exposure, eyes
catch everything else.

## Talking to the user

- Before a long render, state the plan in one short message: the segments, the tool,
  the lengths, which joins are cuts and which are continuous. Then run all of it.
- When it's done, describe the joins in plain words, not the numbers, unless they ask.
- If a join can't be made invisible, say why and offer a cut or a different join point.
