"""tempo.py: how long is one beat of the music?

Why
    The timing tolerances were chosen in seconds, for one song. A dance to a slower or faster
    song needs them in BEATS: "a third of a beat late" means the same thing in any song. To
    turn seconds into beats, the tool has to know how long a beat is.

How
    A beat is where notes tend to start. The function below takes the "how much new sound
    starts here" curve that the music line-up already uses, and asks: if I slide this curve
    along itself, after how many seconds does it fit itself best? Drum hits repeat every beat,
    so the best fit comes one beat along. (This sliding-along-itself is called autocorrelation.)

Limits
    Only beats between SLOWEST and FASTEST are looked for. A song at 170 beats a minute also
    fits itself at 85, so half or double the true figure is possible near the ends of the
    range. Where the curve does not fit itself best at some point inside the range (silence, a
    steady hum, a beat slower or faster than the range), no beat is reported. Noise with no
    beat at all can still give a figure, so a figure is to be trusted only when several
    recordings of the same song agree. Nothing in the grader uses this yet: it is a measurement.
"""
import numpy as np

from .compare import _spectrogram

SLOWEST, FASTEST = 80, 180        # beats per minute


def beat_seconds(audio, sr):
    """Length of one beat in seconds, and how well the sound fits itself one beat along (0 to 1).

    A low second number means no clear beat. A high one does not prove there is one.
    Returns (None, 0.0) if there is no sound, or no beat between SLOWEST and FASTEST can be found.
    """
    if audio is None or len(audio) < sr:
        return None, 0.0
    _, onset, rate = _spectrogram(np.asarray(audio, float), sr)           # rate: curve points per second
    z = onset - onset.mean()
    if not np.any(np.abs(z) > 1e-9):
        return None, 0.0                                                   # silence: nothing ever starts
    fit = np.correlate(z, z, mode="full")[len(z) - 1:]                     # fit[k]: how well the curve fits itself k points along
    fit = fit / np.arange(len(z), 0, -1)                                   # shorter overlaps must not count for less
    fit = fit / fit[0]
    lo, hi = int(np.floor(rate * 60 / FASTEST)), min(int(np.ceil(rate * 60 / SLOWEST)), len(fit) - 2)
    if hi <= lo:
        return None, 0.0                                                   # too short to hold two beats
    k = lo + int(np.argmax(fit[lo:hi + 1]))
    y0, y1, y2 = fit[k - 1], fit[k], fit[k + 1]
    if not (y1 > y0 and y1 >= y2) or y1 <= 0:
        return None, 0.0                                                   # the best fit is at an edge of the range: no peak inside it
    shift = 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2)                           # the top of the peak, between points: at most half a point
    return float((k + np.clip(shift, -0.5, 0.5)) / rate), float(min(1.0, y1))


def in_beats(seconds, beat):
    """A length of time as a share of a beat."""
    return seconds / beat
