const CACHE='adda-offline-v1';
self.addEventListener('install',e=>{self.skipWaiting()});
self.addEventListener('activate',e=>{e.waitUntil(self.clients.claim())});
self.addEventListener('fetch',e=>{if(e.request.mode==='navigate'){e.respondWith(fetch(e.request).catch(()=>new Response('<!doctype html><meta name="viewport" content="width=device-width"><title>Adda offline</title><body style="font:18px system-ui;text-align:center;padding:50px 20px;background:#f7f5ef;color:#292439"><h1>Adda is offline</h1><p>Internet connection chahiye. Connect karke dobara kholo.</p></body>',{headers:{'Content-Type':'text/html; charset=utf-8'}})))}});
