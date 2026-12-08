# The Stimma vocabulary

These lists exist to make image prompts better. When a prompt leaves a detail open (her hair,
the light, the room), Fluent can fill it from a list of phrases that image models render well,
instead of inventing one.

- **What you said stays.** Lists only vary what the prompt leaves open. A stated detail is kept
  as written.
- **Phrases that render.** A value earns its place by producing a recognizable result in current
  image models. Words models ignore or misdraw are cut, however accurate they are.
- **One idea per value.** Appearance (skin, hair, eyes, build), clothing and setting are separate
  lists, so they combine freely.
- **A descent word means a look.** A nationality or heritage asks for that heritage's typical
  appearance, and nothing more: not costume, setting or role.
- **Plain, current words.** Values use the names people use for themselves today.
- **Tiers are editorial.** "Typical", "plausible" and "unusual" describe images, not populations.

The values were written by models under our direction and reviewed by us.

## Working on it

This folder is the source of truth. The Stimma app bundles a pinned snapshot of it, and a
profile uses its installed copy of this pack instead whenever that copy is complete and its
release is not older than the snapshot's.

1. `stimma stimpacks dev` points a dev app at this checkout; edits here are live.
2. Test: `<stimma>/backend/.venv/bin/python -m pytest tests/test_vocab.py` from the pack.
3. `stimma vocab release <path to this folder>` checks the tree, bumps `release` and stamps
   `tree_sha` in `manifest.json`. Commit.
4. `stimmacloud stimpacks publish stimma-essentials dev`, check, then `prod`.
5. In the app repo, `stimma vocab sync <path to this folder>` and commit the snapshot.

The file format is described in the app's `docs/STIMPACK_AUTHORING.md`.
