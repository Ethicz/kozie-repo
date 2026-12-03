"""Premiumize device authorization, using a registered public client ID."""
import json, time
from urllib.request import Request, build_opener
from urllib.error import HTTPError
from urllib.parse import urlencode
from .net import SafeRedirect
URL='https://www.premiumize.me/token'
def post(fields):
    req=Request(URL,data=urlencode(fields).encode(),headers={'Accept':'application/json','Content-Type':'application/x-www-form-urlencoded'})
    try: response=build_opener(SafeRedirect()).open(req,timeout=8)
    except HTTPError as exc:
        if exc.code!=400: raise
        response=exc
    with response:
        data=response.read(65537)
    if len(data)>65536: raise ValueError('Oversized reply')
    return json.loads(data)
def begin(client):
    if not client or any(c.isspace() for c in client): raise ValueError('Invalid client ID')
    data=post({'response_type':'device_code','client_id':client})
    if data.get('verification_uri')!='https://www.premiumize.me/device' or not data.get('user_code') or not data.get('device_code'): raise ValueError('Invalid device reply')
    return data
def poll(client,device,wait,clock=time.monotonic):
    interval=max(5,int(device.get('interval',5))); deadline=clock()+min(900,max(0,int(device.get('expires_in',600))))
    while clock()+interval<deadline:
        if not wait(interval): return None
        data=post({'grant_type':'device_code','code':device['device_code'],'client_id':client})
        if data.get('access_token'): return data['access_token']
        if data.get('error')=='slow_down': interval+=5
        elif data.get('error')!='authorization_pending': return None
    return None
