"""The Search page's own keyboard (Kozie Next).

Each key on the page sends NotifyAll(Kozie,SearchKey_<key>). The service hands those here, and the
query is kept in two Home window properties: Kozie.Search.Query to show, Kozie.Search.QueryUrl to put
in the results row's address. A notification is quick (no script start per key press), so typing
keeps up with the remote.

Keys: a-z, 0-9, the words space, del, clear, and apos, dash, amp for ' - & (a builtin's
arguments can't carry those characters themselves).
"""
from urllib.parse import quote_plus

import xbmcgui

SENDER = "Kozie"
PREFIX = "SearchKey_"
QUERY = "Kozie.Search.Query"
QUERY_URL = "Kozie.Search.QueryUrl"
MAX_LEN = 60
LETTERS = set("abcdefghijklmnopqrstuvwxyz0123456789")
NAMED = {"apos": "'", "dash": "-", "amp": "&"}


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


def key_from(sender, method):
    """'Other.SearchKey_a' from sender Kozie -> 'a'; anything else -> None."""
    if sender != SENDER:
        return None
    name = method.split(".", 1)[-1]
    return name[len(PREFIX):] if name.startswith(PREFIX) else None


def on_notification(sender, method):
    key = key_from(sender, method)
    if key is None:
        return False
    home = xbmcgui.Window(10000)
    query = apply(home.getProperty(QUERY), key)
    home.setProperty(QUERY, query)
    home.setProperty(QUERY_URL, quote_plus(query.strip()))
    return True
