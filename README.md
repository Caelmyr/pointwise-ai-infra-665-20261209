# Cell Track

Cell Track reads closed particle tracks sampled in a periodic two-dimensional cell. It registers the original coordinates, previews neighboring cell images, and issues one unwrapped edition under a tape identifier. After publication, inspectors can read the actual track, issued reports, signed plane crossings, and exact physical summaries.

Run with CPython 3.11 and the standard library.

```sh
python3 -B -m celltrack < sample_data/conflict.jsonl
python3 -B -m celltrack < sample_data/slender.jsonl
python3 -B -m unittest discover -s tests -v
```

Feed one JSON request per line. The terminal flushes each reply and keeps tapes registered until EOF. To use the container, run `docker compose run --rm -T celltrack < sample_data/conflict.jsonl`.

`docs/PROTOCOL.md` lists requests and limits. `docs/COORDINATES.md` describes physical units and boundary ownership. `docs/PROJECT-DESIGN.md` maps responsibilities and regression checks.
