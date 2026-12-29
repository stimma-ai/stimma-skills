---
name: prompt-engineering
display_name: Prompt Engineering
description: "Guide for writing effective image and video prompts, how prompts reach each kind of model, choosing enhancement or manual authorship, and following model-specific input formats"
author: system
tags: [prompt, writing, guide, fundamentals, prose]
environments:
  chat: true
  flow: true
  tool: true
---

# Prompt Engineering

**Two regimes, opposite rules.** Text-to-image models want a prose *description* of the image to create. Image-to-image edit models want an imperative *command* describing the change — the source image already supplies the description. "Write what's in the picture" is the text-to-image regime; see "Image-to-Image Prompts" before writing any edit prompt.

## Models With Their Own Prompt Format

Read the tool's `prompt_format` guidance ("Prompt format: …" in its stub). It distinguishes a required input format from a recommended writing style. Enhancement defaults are a separate choice: omitting `enhance_prompt` uses the tool's default, `True` requests a model-aware rewrite, and `False` sends your prompt exactly as written.

- **Required format:** Use enhancement to construct it, or read the tool's format reference and author it yourself when you need precise control. For MiniMax H3, `.stimma/prompt-formats/minimax-h3.md` documents the audiovisual fields, shot and cut timing, and input alignment. Use enhancement when the format is unfamiliar and its reference is unavailable. Turning enhancement off leaves those requirements in place.
- **Recommended style:** Choose enhancement when its rewrite helps the task. Preserve your wording when exact control, close variations, or a known-good prompt is more useful.
- **Inspect what was sent:** Rewritten prompts, and varied ones, are available as `.sent_prompt` in code. Judge whether they preserve the intended content and structure before deciding how to iterate.

The general writing advice below applies within the selected model's input requirements.

## Prompts are sent as written

Unless it is enhanced, every character of your prompt reaches the model. Braces, brackets, angle brackets and lines starting with `#` have no special meaning, so use them only when the model reads them:

- Speech models take delivery directions in square brackets, such as `[whispering]` or `[sighs]`. Follow the tool's own instructions, and keep the tags: they shape the performance and aren't spoken.
- Music models read section tags such as `[Verse]` and `[Chorus]`.
- Image models would show or misread them. Write plain sentences.

To pick between options yourself, choose in code (`random.choice`) and send the finished prompt.

`vary=True` is the exception. On tools that offer it, the parts to vary are marked in the prompt; see the **variations** skill.

`media_info` and library results give `prompt`, the text the model received. Reuse that one, with `enhance_prompt=False` so it isn't rewritten again. `written_prompt` appears when a person typed something different, and may hold choices and saved lists that only work with `vary=True`.

**One image or many.** For one deliberate image, commit to each detail and leave `vary` off. When the user wants many different images from one idea ("20 different looks", "a cast of 12", "mood board"), write the parts that should differ as choices (`<young man>` or `{a|b|c}`) and pass `vary=True` on every call: the prompt is read once, each image gets its own choices, and they are made to fit together. Each result lists what it got (`.choices`, `.draw_seed`); hold some with `keep_choices` and repeat them with `draw_seed`. The **variations** skill covers these moves. (In Tool View's prompt bar the same moves are the prompt menu's: `set_prompting` with mode `vary`, `set_choice`, and `generate` with a `draw_seed`.) Who or what the subject is (a person's face and build, a product, a character) stays as plain text, never a choice, unless the user asks for different people.

## Write what's in the picture

Write full sentences about things someone could point at in the frame. Tag-based models
(SD 1.5, SDXL and their anime descendants) are the exception: their tool's guidance asks for tags.

**Keywords**: `man, gray beard, workshop, night, detailed, atmospheric`
**Padded**: `A tall man with a gray beard stands thoughtfully in a rustic workshop at night, bathed in the warm glow of a single bulb. Dust motes drift through the air, evoking a sense of quiet craftsmanship.`
**Good**: `A photo of a tall man with a gray beard planing a length of oak at a workbench in a workshop at night. He wears a canvas apron over a flannel shirt. Chisels hang on a pegboard behind him. Shavings cover the bench under a single hanging bulb.`

- **Add things, not mood.** A useful detail is an object, a material, an action, a position, a color.
  Sentences about atmosphere, feeling or quality add nothing the model can draw, and stock phrases
  (dust motes, golden light, warm glow, soft light streaming in, shallow depth of field, bokeh, cinematic,
  ethereal, cozy, a sense of) make every picture look the same. Get a feeling from what's in the scene.
- **Leave the look to the user.** Use the medium, era, lens, light, palette and mood they gave, in their
  words. Where they gave none, say once what kind of picture it is ("a photo of", "a watercolor of") and
  don't add lighting, camera effects or a grade of your own. When the user asks you to art-direct,
  choose a look for this subject and say what it is.
- **Order**: the kind of picture and the subject, what they're doing, then what's around them. Lead with
  the place when the place is the subject.
- **People**: write what the user said about them and what the shot needs, in concrete terms. For a recurring
  character, keep the same description every time.
- **Be decisive.** "Standing or sitting" gives a blend. Commit to one, or write `{standing|sitting}` so one is
  picked per image (see "Prompt Syntax").
- **Say what you want, not what you don't.** Many models have no negative prompt: "an empty street", not
  "no cars".
- **Name viewpoints, not equipment.** "Seen from below" and "looking at the viewer" work; "camera" and
  "studio lights" can turn up in the picture.
- **Say each thing once, and stop.** Three concrete additions beat a long prompt with filler. When the
  request already has what the picture needs, send it nearly as it is.

## Making Changes to Existing Prompts

Every detail exists in a web of relationships (clothing↔setting, lighting↔time of day, framing↔visible elements). When changing one thing, trace every connected thread and update holistically. Remove orphaned details. Test: could someone reading the revised prompt, with no knowledge of the original, find anything contradictory?

## Image-to-Image Prompts

**Imperative language**: Write commands describing the transformation, not captions of the final result. Start with action verbs: "Change", "Replace", "Add", "Remove". Only describe what changes. Re-describing the source image is the classic failure — a caption tells the model to *generate that description from scratch*, and it invents a new subject instead of editing yours.

**Bad**: `A cheerful cartoon girl with brown hair and a red backpack, standing alone on a pure white background`
**Good**: `Remove all other people. Replace the background with plain white. Keep the girl's pose, expression, clothing, and art style unchanged.`

**Explicitly preserve**: State what to hold constant (pose, facial features, expression, camera framing) — models drift without preservation instructions.

**Verb intensity**: Use the mildest verb that fits. "Change/Replace/Swap" for targeted edits, "Add/Place" for additions, "Remove/Delete" for removal, "Render in the style of" for style shifts. "Transform/Reimagine" gives maximum creative license — use sparingly.

**Name subjects**: No pronouns. "Change the woman with short black hair's outfit" not "Change her outfit."

**Edit iteratively**: Complex changes produce better results as sequential single-purpose edits than one compound prompt.

## Multi-Image Composition

Pass all source images as `input_images`. Write a compositional caption (not imperative commands) describing arrangement in the final scene. Input images provide appearance; the prompt provides arrangement and setting.

For a new Ideogram 4.6 scene, set `references_only=True` when the tool offers it.
Choose width and height, pass only the real references, and name their roles.
For example, “Tight two-shot of the characters from image 1 and image 2 in
the courtyard from image 3. Their faces fill the frame, with the blue tiled
fountain just visible between them.” Never prepend a blank canvas. For an edit,
leave the switch off and put the image to change first.

## Inpainting

Exception to the imperative rule: when a mask defines the edit region, prompt should caption the replacement content, not command placement. "A vintage wooden rocking chair with a red velvet cushion" — not "Place a rocking chair here."

## Image-to-Video Prompts

The start image supplies how everything looks, and the prompt supplies what happens. Write what changes and the constraints on it, never what the image already shows. A description of the people, their clothes, the place or the light that differs even slightly from the image gives the model two versions of the scene to reconcile, and it does that with a jump or a cut, often within the first second. The same goes for any frame or clip pinned on a video's timeline.

- **Hold the camera still by default.** Unless the user asks for camera movement, write a static shot that keeps the start image's framing ("static shot, framing unchanged, no zoom or pull-back"). An unstated camera tends to move. When the user wants a move, name it exactly ("slow push-in").
- **Refer to the subject, don't describe it.** Write "the woman" or "the woman in the image", not her hair, outfit or build. If something must stay as shown, say that it stays ("still in the same outfit"), not what it looks like.
- **Frame relative to the subject, as in the start image.** "Close on the subject, framed as in the start image" keeps the subject large. Framing described through the setting lets the shot drift wide and shrinks the subject.
- **Restate the framing as the action unfolds.** One framing line at the start fades as the motion builds. Close motion sentences with where the subject sits in the frame ("…turns, still filling the frame").
- **Describe only what's new.** Name a new object, person or change of light when it enters, because the image can't show it yet.
- **Word each video in a set differently.** Several clips written from one template with swapped nouns drift toward each other. Phrase each one's motion and description in its own words.
