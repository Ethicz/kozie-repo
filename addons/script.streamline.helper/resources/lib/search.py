"""The Search page's own keyboard (Kozie 2).

Each key on the page sends NotifyAll(Kozie,SearchKey_<key>). The service hands those here, and the
query is kept in two Home window properties: Kozie.Search.Query to show, Kozie.Search.QueryUrl to put
in the results row's address. A notification is quick (no script start per key press), so typing
keeps up with the remote.

Keys: a-z, 0-9, the words space, del, clear, and apos, dash, amp for ' - & (a builtin's
arguments can't carry those characters themselves).

Voice: holding OK on the Search page sends NotifyAll(Kozie,SearchVoice) (keymap
resources/keymaps/kozie_next_voice.xml). Kozie Helper opens Kodi's keyboard and starts Kodi's
speech-to-text in it (Android); what she says lands in the box, and Done searches for it.
"""
import os
import threading
from urllib.parse import quote_plus

import xbmc
import xbmcgui
import xbmcvfs

SENDER = "Kozie"
PREFIX = "SearchKey_"
QUERY = "Kozie.Search.Query"
QUERY_URL = "Kozie.Search.QueryUrl"
MAX_LEN = 60
LETTERS = set("abcdefghijklmnopqrstuvwxyz0123456789")
NAMED = {"apos": "'", "dash": "-", "amp": "&"}
VOICE = "SearchVoice"
TYPE = "SearchType"      # the search box: Kodi's full keyboard, no voice
NEXT_SKIN = "skin.streamline"  # Kozie 2
KOZIE_SKINS = (NEXT_SKIN, "skin.kozie.fuse")   # Kozie Fuse has the same Search page
VOICE_KEYMAP = "kozie_next_voice.xml"
KEYBOARD_WAIT = 40          # tenths of a second to wait for the keyboard to open


def apply(query, key):
    """The query after one key press. Unknown keys change nothing."""
    if key == "clear":
        return ""
    if key == "del":
        return query[:-1]
    if len(query) >= MAX_LEN:
        return query
    if key == "space":
        return query + " " if query and not query.endswith(" ") else query
    if key in LETTERS:
        return query + key
    if key in NAMED:
        return query + NAMED[key]
    return query


def spoken(text):
    """What she said, as a query: one space between words, lower case like the keys, not too long."""
    return " ".join((text or "").split()).lower()[:MAX_LEN]


def set_query(query):
    home = xbmcgui.Window(10000)
    home.setProperty(QUERY, query)
    home.setProperty(QUERY_URL, quote_plus(query.strip()))


def is_voice(sender, method):
    return sender == SENDER and method.split(".", 1)[-1] == VOICE


def is_type(sender, method):
    return sender == SENDER and method.split(".", 1)[-1] == TYPE


def _listen_when_open():
    """Start speech-to-text once the keyboard is on screen (the action only works there)."""
    monitor = xbmc.Monitor()
    for _ in range(KEYBOARD_WAIT):
        if xbmc.getCondVisibility("Window.IsActive(virtualkeyboard)"):
            xbmc.executebuiltin("Action(VoiceRecognizer)")
            return
        if monitor.waitForAbort(0.1):
            return


def voice_search(heading, listen=True):
    """Kodi's keyboard over the Search page, starting with what is typed so far; Done puts its
    text back on the page. listen: start speech-to-text as it opens (hold OK)."""
    if xbmc.getSkinDir() not in KOZIE_SKINS:
        return
    keyboard = xbmc.Keyboard(xbmcgui.Window(10000).getProperty(QUERY), heading)
    if listen:
        threading.Thread(target=_listen_when_open, daemon=True).start()
    keyboard.doModal()
    if keyboard.isConfirmed():
        set_query(spoken(keyboard.getText()))


def sync_voice_keymap(addon_path):
    """Install the hold-OK keymap while Kozie 2 is the skin; remove it otherwise.
    Returns True when the file changed (the caller reloads Kodi's keymaps)."""
    target_dir = xbmcvfs.translatePath("special://profile/keymaps/")
    target = os.path.join(target_dir, VOICE_KEYMAP)
    if xbmc.getSkinDir() not in KOZIE_SKINS:
        if os.path.exists(target):
            os.remove(target)
            return True
        return False
    with open(os.path.join(addon_path, "resources", "keymaps", VOICE_KEYMAP), "rb") as f:
        new = f.read()
    try:
        with open(target, "rb") as f:
            if f.read() == new:
                return False
    except OSError:
        pass
    if not xbmcvfs.exists(target_dir):
        xbmcvfs.mkdirs(target_dir)
    tmp = target + ".tmp"
    with open(tmp, "wb") as f:
        f.write(new)
    os.replace(tmp, target)
    return True


def key_from(sender, method):
    """'Other.SearchKey_a' from sender Kozie -> 'a'; anything else -> None."""
    if sender != SENDER:
        return None
    name = method.split(".", 1)[-1]
    return name[len(PREFIX):] if name.startswith(PREFIX) else None


def on_notification(sender, method, heading="", type_heading=""):
    if is_voice(sender, method) or is_type(sender, method):
        # Its own thread: the keyboard waits for her, and the service must keep listening.
        voice = is_voice(sender, method)
        threading.Thread(target=voice_search, args=(heading if voice else type_heading or heading, voice),
                         daemon=True).start()
        return True
    key = key_from(sender, method)
    if key is None:
        return False
    set_query(apply(xbmcgui.Window(10000).getProperty(QUERY), key))
    return True
