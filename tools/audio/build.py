#!/usr/bin/env python3
"""Renders the sounds of the game and writes the table that the audio manager reads.

  tools/common/heavy.sh python3 tools/audio/build.py [pattern ...]     e.g.  'ui.*' 'dino.velociraptor.*'
  python3 tools/audio/build.py --table                                 only data/audio/sounds.tres
  ... --jobs 3                                                         processes (default 2)
"""
import fnmatch
import importlib
import os
import pkgutil
import subprocess
import sys
import zlib
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", str(Path(__file__).resolve().parents[2] / ".scratch" / "numba"))
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402

from lib import measure  # noqa: E402
from lib.dsp import SR, fades  # noqa: E402
from lib.registry import SOUNDS  # noqa: E402

OUT = ROOT / "assets" / "audio"
TABLE = ROOT / "data" / "audio" / "sounds.tres"


def load_recipes():
    import recipes
    for m in pkgutil.iter_modules(recipes.__path__):
        importlib.import_module("recipes." + m.name)


def path_of(s, take):
    name = s.id.replace(".", "_")
    return OUT / s.id.split(".")[0] / (f"{name}_{take + 1}.ogg" if s.takes > 1 else f"{name}.ogg")


def soften(x, crest=15.0):
    """Bends single needles down until the loudest moment is not more than `crest` dB above the body of the sound."""
    for _ in range(4):
        body = 10 ** ((measure.loudness_short(x, 0.06) + crest) / 20)
        if np.max(np.abs(x)) <= body:
            break
        x = np.tanh(x / body) * body
    return x


def finish(x, s):
    """Loudness, headroom, soft ends."""
    x = np.asarray(x, dtype=float)
    x = x - np.mean(x, axis=-1, keepdims=True)
    if not s.loop and s.bus != "Music":
        x = soften(x)
    now = measure.loudness(x) if s.loop or s.bus == "Music" else measure.loudness_short(x)
    x = x * 10 ** ((s.level - now) / 20)
    x = measure.limit(x, -1.5)
    return x if s.loop else fades(x, 0.0015, 0.012)


def encode(x, path, quality):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = np.atleast_2d(x).T.astype(np.float32)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", str(data.shape[1]), "-i", "-", "-map_metadata", "-1",
                    "-fflags", "+bitexact", "-flags:a", "+bitexact", "-c:a", "libvorbis", "-q:a", str(quality), str(path)], input=data.tobytes(), check=True)


def render(job):
    id, take = job
    if not SOUNDS:
        load_recipes()
    s = SOUNDS[id]
    rng = np.random.default_rng(zlib.crc32(f"{id}/{take}".encode()))
    x = finish(s.make(rng, take), s)
    assert np.all(np.isfinite(x)), id
    encode(x, path_of(s, take), s.quality)
    note = f"{id:42s} {take + 1}  {x.shape[-1] / SR:6.2f} s  {measure.loudness(x) if s.loop else measure.loudness_short(x):6.1f} LU  peak {measure.peak_db(x):5.1f}  crest {measure.crest_db(x):4.1f}  centre {measure.centroid(x):5.0f} Hz"
    return note + (f"  seam {measure.seam(x):4.1f}" if s.loop else "")


def gd(value):
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str):
        return '"%s"' % value
    if isinstance(value, (list, tuple)):
        return "[" + ", ".join(gd(v) for v in value) + "]"
    return repr(value)


def write_table():
    lines = []
    for id in sorted(SOUNDS):
        s = SOUNDS[id]
        files = [path_of(s, i) for i in range(s.takes)]
        files = ["res://" + str(f.relative_to(ROOT)) for f in files if f.exists()]
        if not files:
            continue
        row = {"files": files, "bus": s.bus, "volume": s.volume, "pitch": s.pitch, "loop": s.loop, "size": s.size, "range": s.range,
               "voices": s.voices, "priority": s.priority, "gap": s.gap}
        lines.append('"%s": {%s}' % (id, ", ".join(f'"{k}": {gd(v)}' for k, v in row.items())))
    TABLE.parent.mkdir(parents=True, exist_ok=True)
    TABLE.write_text('[gd_resource type="Resource" script_class="SoundTable" load_steps=2 format=3]\n\n'
                     '[ext_resource type="Script" path="res://scripts/audio/sound_table.gd" id="1"]\n\n[resource]\nscript = ExtResource("1")\nentries = {\n'
                     + ",\n".join(lines) + "\n}\n")
    print(f"table: {len(lines)} sounds")


def main():
    args = sys.argv[1:]
    jobs = 2
    if "--jobs" in args:
        i = args.index("--jobs")
        jobs = int(args[i + 1])
        del args[i:i + 2]
    load_recipes()
    if "--table" not in args:
        patterns = args or ["*"]
        work = [(s.id, t) for s in SOUNDS.values() for t in range(s.takes) if any(fnmatch.fnmatch(s.id, p) for p in patterns)]
        with ProcessPoolExecutor(jobs) as pool:
            for done in as_completed([pool.submit(render, w) for w in work]):
                print(done.result(), flush=True)
    write_table()


if __name__ == "__main__":
    main()
