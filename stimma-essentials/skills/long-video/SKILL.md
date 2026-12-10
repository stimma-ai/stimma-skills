---
name: long-video
display_name: Long Video
description: "Running a video tool on a whole video that is longer than the tool accepts, such as upscaling a full-length video when the upscaler only takes about 15 seconds. Splits it into pieces that fit, runs them all, and rejoins them frame-exactly with the original sound."
author: system
tags: [video, upscale, long video, whole video, split, chunks, frame limit]
environments:
  chat: true
  flow: false
provides: [longvideo]
---

# Long Video

Many video tools take only a few seconds of input. An upscaler that reads the first 361 frames
returns about 15 seconds of a six-minute video. To process the whole video, run `longvideo.run`.
It is mechanical: it needs no planning, no transitions and no seam work, because every piece
comes from one continuous video.

```python
import longvideo
from stimma.tools.upscale_video import kandinsky6_vsr

report = await longvideo.run(stimma, kandinsky6_vsr, "clip.mp4",
                             max_frames=361, tail_loss=7, max_fps=24,
                             out="clip_4x.mp4", scale_factor=4)
stimma.show(report["out"], role="final", title="clip, upscaled 4x")
```

- Read the tool's description for its limits and pass them on:
  - `max_frames`: how many frames it processes.
  - `tail_loss`: how many trailing frames it may drop.
  - `max_fps`: the rate it reduces faster clips to.
  
  Getting `tail_loss` wrong is the one way this goes bad: too low, and the run stops with a
  clear error before joining.
- Every other keyword goes to each tool call unchanged. A tool whose video input isn't called
  `input_videos` takes `input_name=`.
- Run it with `background=true`. All pieces are queued at once and spread across the GPUs.
  Pieces that already finished are kept in `long-video/`, so calling it again after a failure
  only redoes what is missing.
- The result has exactly the source's frame count, at the source's frame rate (or `max_fps`),
  with the source's sound.
