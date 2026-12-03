"""Register Kozie's own player without touching other player definitions."""
import os, shutil
import xbmcvfs, xbmcaddon
FOLDER="special://profile/addon_data/plugin.video.themoviedb.helper/players/"
NAME="kozie.playback.json"
def cleanup():
    # Legacy deletion intentionally retired. Do not erase user player definitions.
    folder=xbmcvfs.translatePath(FOLDER)
    os.makedirs(folder,exist_ok=True)
    src=os.path.join(xbmcaddon.Addon("script.streamline.helper").getAddonInfo("path"),"resources",NAME)
    target=os.path.join(folder,NAME)
    if not os.path.lexists(target):
        shutil.copyfile(src,target)
        return 1
    return 0
