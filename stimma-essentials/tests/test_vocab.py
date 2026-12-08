"""The pack's vocabulary loads with the app's own loader, strictly, and its manifest is current."""
from pathlib import Path

VOCAB = Path(__file__).resolve().parents[1] / "vocab"


def test_vocab_loads_strictly_and_its_manifest_is_current():
    from prompt_programs.vocab import load
    from prompt_programs.vocab_source import SCHEMA, read_manifest, tree_sha

    m = read_manifest(VOCAB)
    assert m is not None and m["schema"] <= SCHEMA and m["release"] >= 1
    assert m["tree_sha"] == tree_sha(VOCAB), "run `stimma vocab release` after editing the vocabulary"
    v = load((VOCAB,))
    assert v.leaves and v.kinds and v.tables
