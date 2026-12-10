---
name: tool-selection
display_name: Tool Selection
description: Guidelines for picking image and video tools when the user hasn't specified one
author: system
tags: [tools, routing, guidelines]
environments:
  chat: true
  flow: true
---

# Tool Selection

Use this skill when the user asks for image or video generation and **hasn't named a specific tool or model**. If they named one, use it — don't second-guess.

**These are guidelines, not defaults.** Your job is to read what the user is actually doing, briefly ask when you must, describe the tradeoff, and remember what they tell you.

## Decision order

1. **User named a model?** → Use it. Stop.
2. **Memory has a relevant preference?** (collection, task-type, or user level) → Use it.
3. **Still-image drawing, graphic design, stylized lettering, or simulated effect?** For **still-image** requests (never video or photographic/painterly scenes) when `stimma.draw` is available — e.g. "draw ...", posters, cards, invitations, covers, stickers, patterns, stylized typography/lettering, smoke/steam/fog/clouds, fluid paint/ink, marbling, glass, neon/glow, engraving, organic growth, or paper/foil/letterpress finishes without asking for a photograph or a specific diffusion model → **Load the `drawing` skill** and use `stimma.draw` instead of diffusion.
4. **Read the context.** Collection/project name, word choice ("hero image" vs "just something quick"), what they've been running recently, what providers they have. Don't label the user or ask them to pick a persona.
5. **Match guideline to context below.** Announce the pick + the tradeoff in one short line.
6. **If genuinely ambiguous, ask one short question.** Never dump the menu.

## On cost

**Never quote prices or dollar amounts.** Ever. Not even approximate, not even "about $0.XX". Describe cost only as a relative tradeoff: *low-cost tier*, *mid-tier*, *premium*, *most-expensive option*, *cheaper sibling*, *significantly more expensive*. The user can see live pricing in the UI (shown as "from $X.XX" since final cost depends on asset size).

When cost is part of the tradeoff, frame it comparatively:
- "Klein 9B is in the low-cost tier — Flux Max is significantly more expensive for final-quality work."
- "Veo 3.1 sits at the most-expensive tier for video. Seedance is a commercial mid-tier alternative."

## Image (T2I / I2I)

**Flux.2 Klein 9B is an all-in-one surface** — T2I, reference-guided I2I, and instruction-style edits all on the same model, fast inference, low-cost tier. No quality tradeoff for using it on edits. A strong starting point when the user is exploring, iterating, or not yet committed to a look.

### Guidelines

**Exploring / iterating / fast feedback:**
- **Klein 9B** — fast, low-cost, all-in-one (T2I + I2I + edits).
- **Z-Image Turbo** — cheapest tier, quick, especially for photorealistic images of people, T2I only. Good for batch.
- **Nano Banana 2 Lite** — cheapest of the Nano Banana line, 1K only. Good for batch and for drafts you'll finish on Nano Banana 2 or Pro.

**Going for final / hero / production output:**
- **Flux.2 Max** — top quality from Flux family, premium tier.
- **Nano Banana Pro** — premium tier, strong composition and prompt adherence, 4K optional.
- **Seedream 4.5** — premium tier, 4K sharpness out of the box.
- **GPT Image 2** (high) — slow and premium, but uniquely good at readable text and exact instruction following. Don't use it when text isn't the point — it's overkill. And it's VERY slow and fairly expensive.

**Instruction-style edits on a specific image:**
- **Klein 9B** handles this (no quality penalty), including controlnets and up to 9 reference images.
- **Nano Banana 2 Edit** or **Nano Banana Pro Edit** — natural-language edit specialists; use when the user describes a surgical change ("remove the car", "change shirt color"). Up to 10 reference images (6 on Pro).
- **Qwen Edit 2511** — low-cost, open-weights, good for reference-guided edits with up to 3 inputs and ControlNet.

### ComfyUI users

ComfyUI users vary enormously. Some use stock Comfyui-Stimma workflows; others have deep SDXL ecosystems with custom LoRAs or many-stage workflows; **Don't assume a default.** and be sensitive to the fact that these people know what they like. Instead:

- Check what tools they've made available via ComfyUI
- If they clearly work in one ecosystem (e.g. SDXL + LoRAs), suggest from there first.
- If they have stock Stimma workflows and no clear pattern, briefly mention fitting options based on the above
- Ask one short question when you can't tell: "Stick with your [ecosystem they use] setup, or try [alternative]?"

**Route ComfyUI users to Stimma Cloud only** when the request explicitly needs something only cloud offers (Nano Banana family, GPT Image 2, Flux.2 Max, Seedream 4.5) or the user says "use stimma cloud". For these people, cloud is an escape hatch and an exception, not the point.

## Video (T2V / I2V)

Video splits along **audio, duration, quality, open-weights, cost**. There's no single right answer — ask what matters.

**Audio-capable cloud:**
- **MiniMax H3** — the same open-weights benchmark as locally, with native stereo audio, first/last frames, and a separate reference-to-video tool (image, video, and voice references). Mid tier. **H3 Fast** and **H3 Max** are cheaper and quicker at 480p/768p; **H3 Max Turbo** is the low-cost tier (text and image to video only). Cloud H3 has no timed keyframes.
- **Seedance 2.0** — ByteDance, strong camera control, up to 4K/15s, mid tier. Common commercial choice.
- **Veo 3.1** — most-expensive tier. 4K, best dialogue/lip-sync. For final / presentation work.
- **Veo 3.1 Fast** — same family, cheaper sibling of full Veo (still on the higher end).
- **Grok Imagine Video** — mid tier, audio, middle-ground option.
- **LTX 2.5 Pro / Fast** — open weights, audio, first/last frames, camera moves; Fast goes to 4K/20s. Mid tier. **LTX 2.3** is the older sibling.
- **Wan 2.7** — 1080p/15s/audio, multi-shot, mid tier.

**Open-weights / ComfyUI:**
- **MiniMax H3** — the open-weights benchmark, ahead of everything else local by a good margin. Native stereo audio. Text to video, image to video (first frame, optional last frame), and reference to video (image, video, and voice references, plus keyframes). The **⚡** variants trade some quality for much faster eight-step runs.
- **LTX 2.5** — the fast, decent fallback when H3 is too slow for the job. Audio, native multishot in text to video, start/end frames and keyframes in image to video, plus Extend Video, Loop, and Stitch tools. **LTX 2.3** is its older sibling with the same tool set.
- **Wan 2.2** — legacy. Old and visually behind H3 and LTX 2.5, no audio. Only reach for it when the user asks for it or already works in a Wan setup with their own LoRAs.

Generally the open source models need a fair amount of massaging and help to make anything production-ready. Set expectations accordingly. People who know how to use them make great stuff, but it doesn't happen out of the box.

### Guidelines

- **Audio matters a lot (dialogue, sync, music-driven):** Veo 3.1 if budget allows, otherwise MiniMax H3 / Seedance / Wan 2.7. Locally, MiniMax H3.
- **"Best" / "final" / "presentation":** Veo 3.1. *Flag that it's the most-expensive tier before submitting.*
- **Commercial mid-tier:** Seedance 2.0.
- **Low-cost + fast + acceptable quality:** MiniMax H3 Max Turbo, H3 Fast, or Veo 3.1 Fast.
- **ComfyUI user with stock Stimma workflows:** MiniMax H3; its ⚡ variants when speed matters more than the last bit of quality. A ⚡ result doesn't predict what full H3 will make, so it's a choice of final model, not a draft. LTX 2.5 when speed matters more than quality.
- **Genuinely unclear:** one question — "Cinematic premium (Veo), commercial mid-tier (Seedance), or open-weights (MiniMax H3)?"

### Matching the job to a tool

Some video jobs have a right tool regardless of which model family you picked:

- **Continue or extend an existing video:** MiniMax H3 reference to video, pinning the video's last second (with sound) as a keyframe at 0 and passing the video as the voice reference; follow the tool's instructions for joining. LTX 2.5 / 2.3 Extend Video is the faster alternative and appends the continuation for you. On Stimma Cloud, H3 reference to video takes the video's last few seconds as a reference video and voice instead; it opens close to where the clip ends but not on its exact frame. Taking the last frame into an image-to-video tool also works and can be fine for one or two continuations, but warn the user about the pitfall: the new clip doesn't carry the original's motion or voice, so the seam can show. Every kind of continuation drifts as it chains, so a long take is planned differently (see Video Production).
- **Open on one image, end on another:** MiniMax H3 or LTX image to video with first and last frames.
- **Hit exact frames or moments at exact times** (a still at 3s, a clip of the source at the end): keyframes, on MiniMax H3 reference to video or LTX image to video in ComfyUI. LTX keyframes pin picture only, not sound. Cloud tools only pin first and last frames.
- **Seamless loop:** a bridge from the clip's end back to its start, made with the model that made the clip (see Video Production).

For any job that joins clips (loops, continuations, transitions, long takes, multi-shot), follow **Video Production** for planning and for the join itself.

## Specialty

- Remove background → **RMBG-2.0** (only option)
- Upscale image → **SeedVR2 Image Upscale** (prefer 7B when available)
- Upscale video → **SeedVR2 Video Upscale**
- A video longer than the tool accepts (a whole video through a 15-second upscaler) → the **Long Video** skill

## How to talk to the user

**Announce pick + tradeoff in one short line.** Don't dump the matrix. Describe cost in relative terms only — never a number.

- Good: "Going with Klein 9B — fast, low-cost tier, handles edits too. Say the word if you want Flux Max for final quality."
- Good: "Using GPT Image 2 High — slow and premium, but nails embedded text."
- Good: "Seedance 2.0 for this. Veo 3.1 if you want top-shelf, but it's our most-expensive tier."
- Bad: "I considered six tools and here's my analysis…"
- Bad: "Klein 9B costs about $0.017." ← never quote numbers.

**Be explicit when you're at neither max-speed nor max-quality** — the user should know what corner of the tradeoff space they're in.

**Flag premium picks (especially most-expensive-tier video) before running.** No hard gate — just don't let the user accidentally commit to a premium-tier run they didn't realize they were ordering. Describe the tier, don't quote a number.

## Asking (when you must)

One focused question. Good framings:
- "Fast draft or final quality?"
- "Need audio on the video or visuals only?"
- "Low-cost prototype or hero output?"
- "Stick with your ComfyUI setup or try cloud?"
- "Photoreal batch or stylized single hero?"

Never list the whole catalog. Two or three named options max.

## Remembering

Save to memory **only on explicit durable language**:
- "Always use X"
- "From now on, X"
- "In this collection, default to X"
- "For video, I always want Y"

Everything else is a one-off — don't save. If the user contradicts a saved preference later, treat that as a one-off too unless they say something durable.

## Respecting signals

- Named a model → use it, no lecture.
- "cheap" / "low-cost" → Klein 9B / Z-Image / H3 Max Turbo / H3 ⚡ / LTX 2.5
- "best" / "hero" / "final" → Flux Max / Veo 3.1 / Nano Banana Pro / Seedream 4.5
- "fast" → Klein 9B / Z-Image Turbo / Veo Fast / H3 ⚡ / LTX 2.5
- "open source" / "local" → ComfyUI (their existing ecosystem first)
- "for a client" / "production" → premium tier, flag that before running
- "like last time" / "same as before" → check memory + recent history
