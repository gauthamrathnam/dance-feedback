"""The measurement of the beat (dancefb/tempo.py).

These tests used to sit in test_pairing.py, beside the tests of a second way of pairing poses
with stops. That pairing was removed on 11 December 2026 with the every-limb grader it served.
"""
import numpy as np
import pytest

from helpers import load_dance
from dancefb import tempo


@pytest.fixture(scope="module")
def dance():
    return load_dance("dance1")


# ---- the beat ------------------------------------------------------------------------------
def clicks(beat, sr=22050, seconds=10):
    """A click track: a short burst of noise on every beat."""
    audio = np.zeros(int(sr * seconds))
    rng = np.random.default_rng(0)
    for start in np.arange(0.1, seconds - 0.1, beat):
        i = int(start * sr)
        audio[i:i + 400] += rng.normal(0, 1, 400)
    return audio


def test_the_beat_of_a_click_track_is_measured():
    seconds, clear = tempo.beat_seconds(clicks(0.5), 22050)    # 120 beats a minute
    assert seconds == pytest.approx(0.5, abs=0.01)
    assert 0.5 < clear <= 1.0


def test_a_beat_that_falls_between_two_points_of_the_curve_is_measured():
    seconds, _ = tempo.beat_seconds(clicks(0.47), 22050)
    assert seconds == pytest.approx(0.47, abs=0.005)


@pytest.mark.parametrize("audio", [np.zeros(5 * 22050), np.ones(5 * 22050), clicks(1.0)], ids=["silence", "a steady hum", "60 beats a minute"])
def test_where_no_beat_can_be_found_none_is_reported(audio):
    """Found by an independent review: these used to come out as a beat of 0.33 s, -1.99 s and -4.49 s."""
    assert tempo.beat_seconds(audio, 22050) == (None, 0.0)


def test_noise_never_gives_a_beat_outside_the_range():
    for seed in range(8):
        rng = np.random.default_rng(seed)
        swell = 1 + np.sin(np.linspace(0, rng.uniform(3, 40), 6 * 22050))
        seconds, clear = tempo.beat_seconds(rng.normal(0, 1, 6 * 22050) * swell, 22050)
        assert 0.0 <= clear <= 1.0
        assert seconds is None or 60 / tempo.FASTEST - 0.01 <= seconds <= 60 / tempo.SLOWEST + 0.01


def test_the_beat_of_dance1_is_the_same_from_every_recording(dance):
    tracks = [dance.reference_track()] + [dance.learner_track(who.id) for who in dance.learners]
    beats = [tempo.beat_seconds(track.audio, track.sr)[0] for track in tracks]
    assert np.median(beats) == pytest.approx(0.451, abs=0.005)           # 133 beats a minute
    assert max(beats) - min(beats) < 0.02


def test_no_sound_gives_no_beat():
    assert tempo.beat_seconds(None, 22050) == (None, 0.0)
