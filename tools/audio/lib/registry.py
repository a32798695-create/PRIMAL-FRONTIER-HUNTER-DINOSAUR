"""Every sound of the game is one entry: an id, a recipe and how the game plays it."""
from dataclasses import dataclass, field
from typing import Callable


@dataclass
class Sound:
    id: str
    make: Callable            # make(rng, take) -> mono array, or stereo with shape (2, n)
    takes: int = 1
    level: float = -18.0      # loudness of the file: loudest 200 ms, for loops the integrated loudness
    quality: float = 3.0      # Ogg Vorbis quality
    bus: str = "SFX"
    volume: float = 0.0       # mixing level in the game, dB
    pitch: float = 0.0        # random playback speed, +- share
    loop: bool = False
    size: float = 10.0        # metres at which a positional sound has its nominal level
    range: float = 60.0       # metres after which it is not played
    voices: int = 4           # how many may sound at once
    priority: int = 3         # 0 first to be dropped .. 9 never
    gap: float = 0.0          # seconds between two starts
    extra: dict = field(default_factory=dict)


SOUNDS: dict[str, Sound] = {}


def sound(id, **options):
    """Decorator: registers the function as the recipe of a sound."""
    def wrap(make):
        add(id, make, **options)
        return make
    return wrap


def add(id, make, **options):
    assert id not in SOUNDS, "twice: " + id
    SOUNDS[id] = Sound(id, make, **options)
