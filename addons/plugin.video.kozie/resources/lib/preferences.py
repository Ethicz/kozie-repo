def order(sources,cfg,rank):
    limit={'Highest available':4,'Up to 1080p':3,'Up to 720p':2}.get(cfg.get('quality'),4)
    def key(s):
        q=rank(s); cloud='My Cloud' in s.source or 'account history' in s.source
        return (q<=limit,cloud if cfg.get('prefer_cloud') else False,q if q<=limit else -q)
    return sorted(sources,key=key,reverse=True)
