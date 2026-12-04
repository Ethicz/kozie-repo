"""Lift subtitles above the player controls while they are on screen.

Kodi draws subtitles at the bottom, right where the playback bar and buttons sit. While the
controls are up, Kozie raises Kodi's subtitle margin so new lines appear just above them (less
for the bar alone than for the full controls), and puts it back when they close. Kodi has no way to move a line that is already on screen, so a line
showing at the moment you pause stays where it is; the next one sits above the bar.

The viewer's own margin is saved before it is raised, so a crash or a power cut mid-video
can't leave subtitles stuck high: the service puts it back at start-up and after every video.
"""
from . import appearance, kodi
from .text import addon

SETTING = "subtitles.marginvertical"   # % of screen height between subtitles and the bottom edge
SAVED = "subs_margin_base"             # hidden setting: the viewer's margin while it is raised

# Just above what is on screen, measured on Kodi 21 at 1080p: the line clears the
# "Playing / Paused" label that sits over the bar, and goes no higher.
FULL_CONTROLS = "Window.IsVisible(videoosd)"
BAR_ONLY = "Window.IsVisible(seekbar)"
ABOVE_CONTROLS = 19.0   # buttons, bar and label
ABOVE_BAR = 13.5        # bar and label only (paused, seeking)
SUBTITLES_ON = "Player.HasVideo + VideoPlayer.SubtitlesEnabled"


def _saved():
    try:
        return float(addon().getSettingString(SAVED))
    except (ValueError, TypeError):
        return None


def is_lifted():
    return _saved() is not None


def target():
    """How high subtitles should sit right now, or None for the viewer's own margin."""
    if not kodi.cond(SUBTITLES_ON):
        return None
    if kodi.cond(FULL_CONTROLS):
        return ABOVE_CONTROLS
    if kodi.cond(BAR_ONLY):
        return ABOVE_BAR
    return None


def lift(height):
    """Raise the margin to height, saving the viewer's own first. Never lowers a margin that is
    already higher than height."""
    base = _saved()
    if base is None:
        base = appearance.get(SETTING)
        if not isinstance(base, (int, float)):
            return False
    if base >= height:
        return False
    if appearance.get(SETTING) == height:
        return False
    if not is_lifted():
        addon().setSettingString(SAVED, repr(float(base)))
    if appearance.put(SETTING, float(height)):
        return True
    if appearance.get(SETTING) == base:
        addon().setSettingString(SAVED, "")
    return False


def restore():
    """Put the viewer's margin back, if Kozie raised it. Safe to call at any time."""
    base = _saved()
    if base is None:
        return False
    if appearance.put(SETTING, base):
        addon().setSettingString(SAVED, "")
        return True
    return False


def tick():
    """One check while a video plays: just above the controls while they show, back after."""
    height = target()
    if height is not None:
        return lift(height)
    if is_lifted():
        return restore()
    return False


def follow_playback(player, monitor, step=0.25):
    """Run tick() until the video stops, then restore. Started from the service's player hook."""
    try:
        while player.isPlayingVideo() and not monitor.abortRequested():
            tick()
            if monitor.waitForAbort(step):
                break
    finally:
        restore()
