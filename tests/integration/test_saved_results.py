"""D104: the table of the saved results in Postgres."""

import pytest

from labpilot.store import (
    ArtifactRecord,
    ChunkRecord,
    read_saved,
    read_saved_like,
    write_artifact,
    write_saved,
)

pytestmark = pytest.mark.database

V = (1.0, 0.0, 0.0)


def stored(db, side, *, parts=3, words=20, name=None):
    artifact_id = f"{side}-saved"
    write_artifact(
        db,
        ArtifactRecord(
            id=artifact_id,
            name=name or f"{side}.py",
            side=side,
            embedding_model="codestral-embed",
            dim=3,
        ),
        [
            ChunkRecord(
                chunk_index=i,
                text=" ".join(["word"] * words),
                header=f"[{side}.py - part {i}]",
                source=f"{side}.py",
                start_line=i,
                end_line=i,
                vector=V,
            )
            for i in range(parts)
        ],
    )
    return artifact_id


def test_a_saved_result_comes_back_and_a_second_save_replaces_it(db):
    b = stored(db, "B")

    write_saved(db, "bugs:x", "msgpack", b"first", artifacts=(b,))
    write_saved(db, "bugs:x", "msgpack", b"second", artifacts=(b,))

    assert read_saved(db, "bugs:x") == ("msgpack", b"second")
    assert read_saved(db, "nothing saved here") is None


def test_saved_results_go_with_their_artifacts(db):
    a = stored(db, "A")
    b = stored(db, "B")
    write_saved(db, "differences:x", "msgpack", b"pair", artifacts=(a, b))

    write_saved(db, "claims:x", "msgpack", b"one", artifacts=(a,))
    # Storing B again (same id, rows written again) drops what its old rows said.
    stored(db, "B")

    assert read_saved(db, "differences:x") is None
    assert read_saved(db, "claims:x") == ("msgpack", b"one")

    # And the same for A, the first artifact of a saved row.
    stored(db, "A")

    assert read_saved(db, "claims:x") is None


def test_a_saved_result_needs_one_or_two_artifacts(db):
    with pytest.raises(ValueError):
        write_saved(db, "k", "msgpack", b"x", artifacts=())


def test_rows_are_read_by_the_start_of_their_key_the_newest_first(db):
    a, b = stored(db, "A"), stored(db, "B")
    for key in ("look:A+B:compare:v3:1", "look:A+B:compare:v3:2", "look:A_B:x"):
        write_saved(db, key, "msgpack", key.encode(), artifacts=(a, b))
    write_saved(db, "summary:A", "msgpack", b"no", artifacts=(a,))
    found = [payload for _, payload in read_saved_like(db, "look:A+B:")]
    assert found == [b"look:A+B:compare:v3:2", b"look:A+B:compare:v3:1"]
    # "_" is a wildcard of LIKE: a key with one must not match another key.
    assert [p for _, p in read_saved_like(db, "look:A_B")] == [b"look:A_B:x"]
