import os,secrets
from pathlib import Path
from aiohttp import web

players={}
async def update():
    msg={'type':'state','players':[{'id':pid,'name':p['name']} for pid,p in players.items()]}
    for p in list(players.values()):
        try: await p['ws'].send_json(msg)
        except (ConnectionError,RuntimeError): pass
async def index(request): return web.FileResponse(Path(__file__).with_name('index.html'))
async def ws_handler(request):
    ws=web.WebSocketResponse(heartbeat=25,max_msg_size=4096); await ws.prepare(request)
    pid=None
    try:
        async for msg in ws:
            if msg.type!=web.WSMsgType.TEXT: continue
            try: data=msg.json()
            except (ValueError,TypeError): continue
            if not isinstance(data,dict): continue
            if data.get('type')=='ping':
                await ws.send_json({'type':'pong'}); continue
            if data.get('type')!='join' or pid: continue
            name=' '.join(str(data.get('name','')).split())[:18]
            if not name: await ws.send_json({'type':'error','message':'Pehle apna naam likho.'}); continue
            if len(players)>=4:
                await ws.send_json({'type':'error','message':'Adda abhi full hai. Kisi ke jaane par dobara try karna.'}); continue
            pid=secrets.token_hex(8);players[pid]={'name':name,'ws':ws}
            await ws.send_json({'type':'joined','id':pid}); await update()
    finally:
        if pid and pid in players:
            del players[pid]; await update()
    return ws
app=web.Application();app.router.add_get('/',index);app.router.add_get('/ws',ws_handler)
if __name__=='__main__': web.run_app(app,host='0.0.0.0',port=int(os.environ.get('PORT','8770')))
