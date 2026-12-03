import json
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.parse import urlsplit
class SafeRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        old,new=urlsplit(req.full_url),urlsplit(newurl)
        if new.scheme!='https' or (old.netloc!=new.netloc and (req.get_header('Authorization') or req.data is not None)):
            raise ValueError('Unsafe redirect')
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def get_json(url, headers=None, timeout=5):
    h={'User-Agent':'KoziePlayback/0.2','Accept':'application/json'}; h.update(headers or {})
    with build_opener(SafeRedirect()).open(Request(url,headers=h),timeout=timeout) as response:
        data=response.read(8_000_001)
        if len(data)>8_000_000: raise ValueError('Response too large')
        return json.loads(data)
