import xbmcgui, xbmcaddon, xbmc

def item(s):
    label=s.quality or 'Original quality'
    li=xbmcgui.ListItem(label=label,label2='  •  '.join(x for x in (s.source,s.title,s.hdr,s.audio,s.codec) if x))
    li.setProperty('Kozie.Source',s.source); li.setProperty('Kozie.Rights',s.rights)
    li.setProperty('Kozie.Size',('%.2f GB'%(s.size/1e9)) if s.size else '')
    if s.poster: li.setArt({'poster':s.poster,'thumb':s.poster})
    return li
class Selector(xbmcgui.WindowXMLDialog):
    def __init__(self,*args,**kwargs): self.sources=kwargs['sources']; self.heading=kwargs['heading']; self.selected=-1
    def onInit(self):
        self.getControl(101).setLabel(self.heading)
        self.getControl(102).setLabel('%d available sources • Select to play'%len(self.sources))
        self.addItems([item(s) for s in self.sources]); self.setFocusId(50)
    def onClick(self,control):
        if control==50:
            self.selected=self.getCurrentListPosition(); self.close()
        elif control==103: self.close()
    def onAction(self,action):
        if action.getId() in (9,10,92): self.close()

def choose(title,sources):
    # Use Kozie's own font definitions when installed; generic skin fallback is native Kodi dialog.
    if xbmc.getSkinDir()=='skin.streamline':
        try:
            w=Selector('KozieSources.xml',xbmcaddon.Addon('plugin.video.kozie').getAddonInfo('path'),'Default','1080i',sources=sources,heading=title); w.doModal(); idx=w.selected; del w; return idx
        except Exception: pass
    return xbmcgui.Dialog().select(title,[item(s) for s in sources],useDetails=True)
