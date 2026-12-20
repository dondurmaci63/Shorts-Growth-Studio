"""Web panel: the queue, calendar, approvals, comments, analytics and key settings in a browser.

Runs inside the app (or `cli.py run` / Docker) on http://127.0.0.1:<port>. With "lan" on it is reachable
from a phone on the same Wi-Fi. Every request needs the panel password (Settings -> Web panel).
Standard library only: no extra install, tiny memory use.
"""

from __future__ import annotations

import hmac
import json
import logging
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import __version__, actions, config, schema

log = logging.getLogger("shortsbot")
_server: ThreadingHTTPServer | None = None
RUN_JOBS = ("produce", "stats", "trends", "report", "news", "longform", "publish", "thumbs", "weekly")
EDITABLE = {  # channel settings the panel may change, with their type
    "autopilot": bool, "review_before_publish": bool, "upload_times": list, "timezone": str, "niche": str,
    "tone": str, "fx_level": str, "style_pack": str, "news": bool, "longform": bool, "platforms": list,
    "auto_reply": bool, "comment_moderation": str, "ab_titles": bool, "banned_terms": list,
    "news_keywords": list, "competitors": list, "weekly_report": bool, "approve_first": int,
}


def _state(engine, cid: str) -> dict:
    cfg = engine.cfg
    ch = config.get_channel(cfg, cid)
    snap = actions.snapshot(engine, ch)
    snap["channels"] = [{"id": c["id"], "name": c["name"]} for c in cfg["channels"]]
    snap["paused"] = bool(cfg["schedule"].get("paused"))
    snap["version"] = __version__
    snap["settings"] = {k: ch.get(k) for k in EDITABLE}
    return snap


def _do(engine, body: dict) -> dict:
    cfg = engine.cfg
    ch = config.get_channel(cfg, body.get("ch"))
    a, arg = body.get("action"), body.get("arg")
    vid = int(body.get("id") or 0)
    if a == "approve":
        actions.approve(engine, ch, vid)
    elif a == "reject":
        actions.reject(ch, vid)
    elif a == "retry":
        actions.retry(engine, ch, vid)
    elif a == "cancel":
        return {"result": actions.cancel(engine, ch, vid)}
    elif a == "delay":
        return {"result": actions.delay(engine, ch, vid, int(arg or 60))}
    elif a == "priority":
        actions.set_priority(ch, vid, int(arg or 0))
    elif a == "skip_slot":
        actions.skip_slot(ch, str(body.get("key")), bool(arg))
    elif a == "delay_slot":
        actions.delay_slot(ch, str(body.get("key")), int(arg or 0))
    elif a == "run" and arg in RUN_JOBS:
        engine.submit(ch["id"], arg)
    elif a == "cancel_job":
        engine.cancel_job(ch["id"], str(arg))
    elif a == "pause":
        cfg["schedule"]["paused"] = bool(arg)
        config.save(cfg)
    elif a == "reply":
        return {"result": actions.approve_reply(engine, ch, str(body.get("key")), str(arg or ""))}
    elif a == "reply_reject":
        actions.reject_reply(ch, str(body.get("key")))
    elif a == "faq":
        actions.add_faq(ch, str((arg or {}).get("q", "")), str((arg or {}).get("a", "")))
    elif a == "idea":
        actions.idea_to_topic(ch, vid)
    elif a == "settings":
        new = dict(ch)
        for k, v in (arg or {}).items():
            typ = EDITABLE.get(k)
            if typ is None:
                continue
            if typ is list and isinstance(v, str):
                v = [x.strip() for x in v.split(",") if x.strip()]
            if typ is int:
                v = int(v or 0)
            new[k] = v
        errs = schema.check_channel(new)
        if errs:
            return {"error": "; ".join(errs[:5])}
        ch.update(new)
        config.save(cfg)
    else:
        return {"error": "unknown action"}
    return {"ok": True}


def make_handler(engine):
    class H(BaseHTTPRequestHandler):
        server_version = "SGS"

        def log_message(self, *a):
            pass

        def _authed(self) -> bool:
            token = engine.cfg["web"].get("web_token") or ""
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            got = self.headers.get("X-Token") or (q.get("token") or [""])[0]
            cookie = self.headers.get("Cookie") or ""
            for part in cookie.split(";"):
                k, _, v = part.strip().partition("=")
                if k == "sgs":
                    got = got or v
            return bool(token) and hmac.compare_digest(got, token)

        def _send(self, code: int, body: bytes, ctype: str = "application/json", extra: dict | None = None):
            self.send_response(code)
            self.send_header("Content-Type", ctype + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):  # noqa: N802
            url = urllib.parse.urlparse(self.path)
            if url.path == "/":
                if not self._authed():
                    return self._send(200, LOGIN.encode(), "text/html")
                tok = engine.cfg["web"].get("web_token")
                return self._send(200, PAGE.replace("__LANG__", engine.cfg["ui"].get("language", "tr")).encode(),
                                  "text/html", {"Set-Cookie": f"sgs={tok}; HttpOnly; SameSite=Strict; Path=/"})
            if not self._authed():
                return self._send(401, b'{"error":"password"}')
            if url.path == "/api/state":
                cid = (urllib.parse.parse_qs(url.query).get("ch") or [""])[0]
                return self._send(200, actions.as_json(_state(engine, cid)).encode())
            self._send(404, b'{"error":"not found"}')

        def do_POST(self):  # noqa: N802
            if not self._authed():
                return self._send(401, b'{"error":"password"}')
            if urllib.parse.urlparse(self.path).path != "/api/action":
                return self._send(404, b'{"error":"not found"}')
            n = min(int(self.headers.get("Content-Length") or 0), 100_000)
            try:
                body = json.loads(self.rfile.read(n) or b"{}")
                res = _do(engine, body)
            except Exception as e:  # report, never crash the panel
                log.info("web panel action failed: %s", e)
                res = {"error": str(e)[:300]}
            self._send(200, actions.as_json(res).encode())
    return H


def start(engine) -> str:
    """Start the panel (once). Returns its address or ''."""
    global _server
    w = engine.cfg.get("web") or {}
    if _server or not w.get("enabled"):
        return ""
    host = "0.0.0.0" if w.get("lan") else "127.0.0.1"
    try:
        _server = ThreadingHTTPServer((host, int(w.get("port") or 8765)), make_handler(engine))
    except OSError as e:
        log.warning("Web panel could not start: %s", e)
        return ""
    _server.daemon_threads = True
    threading.Thread(target=_server.serve_forever, daemon=True, name="webpanel").start()
    addr = f"http://127.0.0.1:{_server.server_port}/?token={w.get('web_token')}"
    log.info("Web panel: http://%s:%s", "<this PC's IP>" if w.get("lan") else "127.0.0.1", _server.server_port)
    return addr


def stop() -> None:
    global _server
    if _server:
        _server.shutdown()
        _server.server_close()
        _server = None


LOGIN = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>SG Studio</title><style>body{font:16px system-ui;background:#111;color:#eee;display:grid;place-items:center;height:100vh}
input,button{font:inherit;padding:10px;border-radius:8px;border:1px solid #444;background:#222;color:#eee}</style>
<form onsubmit="location='/?token='+encodeURIComponent(t.value);return false"><h3>SG Studio</h3>
<input id=t type=password placeholder="Panel password" autofocus> <button>OK</button></form>"""

PAGE = r"""<!doctype html><html lang="__LANG__"><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1"><title>SG Studio</title>
<style>
:root{--bg:#0f1115;--card:#181b22;--line:#2a2f3a;--txt:#e8eaf0;--mut:#9aa3b2;--acc:#ef4444;--ok:#22c55e;--warn:#f59e0b}
*{box-sizing:border-box}body{margin:0;font:14px system-ui,Segoe UI,sans-serif;background:var(--bg);color:var(--txt)}
header{display:flex;gap:10px;align-items:center;padding:10px 14px;border-bottom:1px solid var(--line);flex-wrap:wrap}
header b{font-size:16px}select,button,input,textarea{font:inherit;color:var(--txt);background:#222733;border:1px solid var(--line);border-radius:7px;padding:6px 9px}
button{cursor:pointer}button.p{background:var(--acc);border-color:var(--acc)}main{display:grid;gap:12px;padding:12px;grid-template-columns:repeat(auto-fit,minmax(340px,1fr))}
section{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 12px;overflow:auto;max-height:70vh}
h3{margin:0 0 8px;font-size:14px;color:var(--mut);text-transform:uppercase;letter-spacing:.04em}
table{width:100%;border-collapse:collapse}td{padding:5px 4px;border-top:1px solid var(--line);vertical-align:top}
.tag{font-size:11px;padding:1px 6px;border-radius:9px;background:#2b3140;color:var(--mut);white-space:nowrap}
.bar{height:6px;background:#2b3140;border-radius:4px}.bar i{display:block;height:6px;background:var(--acc);border-radius:4px}
.mut{color:var(--mut)}.row{display:flex;gap:6px;flex-wrap:wrap;margin:6px 0}#st{flex:1;min-width:200px}
.tabs button{border-radius:20px}.tabs button.on{background:var(--acc)}
</style>
<header><b>SG Studio</b><span class=mut id=ver></span><select id=ch onchange="load()"></select>
<span id=st class=mut></span><button id=pause onclick="act('pause',null,!S.paused)"></button>
<button class=p onclick="act('run',null,'produce')">▶ Video</button></header>
<div class="row tabs" style="padding:0 12px" id=tabs></div>
<main id=main></main>
<script>
const TR=document.documentElement.lang==='tr';const L=(t,e)=>TR?t:e;let S={},TAB='home';
const TABS=[['home',L('Panel','Home')],['videos',L('Videolar','Videos')],['cal',L('Takvim','Calendar')],['comments',L('Yorumlar','Comments')],['stats',L('Analiz','Analytics')],['settings',L('Ayarlar','Settings')]];
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function api(p,b){const r=await fetch(p,b?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}:{});return r.json()}
async function act(action,id,arg,key){const r=await api('/api/action',{ch:document.getElementById('ch').value,action,id,arg,key});if(r.error)alert(r.error);load()}
function tabs(){document.getElementById('tabs').innerHTML=TABS.map(([k,n])=>`<button class="${k==TAB?'on':''}" onclick="TAB='${k}';render()">${n}</button>`).join('')}
async function load(){const c=document.getElementById('ch').value||'';S=await api('/api/state?ch='+encodeURIComponent(c));
 const sel=document.getElementById('ch');if(!sel.options.length){sel.innerHTML=S.channels.map(x=>`<option value="${esc(x.id)}">${esc(x.name)}</option>`).join('')}
 sel.value=S.channel.id;document.getElementById('ver').textContent='v'+S.version;render()}
function vrow(v,btns){const t=v.times?`<span class=tag>⏰ ${esc(v.times.local)} · ${esc(v.times.in)}</span>`:'';
 const yt=v.youtube_id?` <a class=mut target=_blank href="https://youtu.be/${esc(v.youtube_id)}">↗</a>`:'';
 return `<tr><td>${esc(v.title)}${yt}<br><span class=tag>${esc(v.kind||'short')}</span> <span class=tag>${esc(v.status)}</span> ${t} ${v.error?'<span class=mut>'+esc(v.error).slice(0,90)+'</span>':''}</td><td style="white-space:nowrap">${btns(v)}</td></tr>`}
function B(label,a,id,arg){return `<button onclick="act('${a}',${id},${JSON.stringify(arg??null).replace(/"/g,'&quot;')})">${label}</button>`}
function render(){tabs();document.getElementById('st').textContent=S.status||'';document.getElementById('pause').textContent=S.paused?L('▶ Devam','▶ Resume'):L('⏸ Durdur','⏸ Pause');
 const m=document.getElementById('main');const V=S.videos||{};let h='';
 if(TAB=='home'){const hl=S.health||{};
  h+=`<section><h3>${L('Kanal sağlığı','Channel health')}: ${hl.score??'-'}/100</h3>`+Object.entries(hl.parts||{}).map(([k,v])=>`<div class=row style="align-items:center"><span style="width:110px">${esc(k)}</span><div class=bar style="flex:1"><i style="width:${v}%"></i></div><span>${v}</span></div>`).join('')+`<p class=mut>${L('Bu hafta','This week')}: ${(hl.week_views||0).toLocaleString()} · ${L('kota','quota')} ${S.quota?.units||0}</p></section>`;
  h+=`<section><h3>${L('Onay bekleyenler','Waiting for approval')}</h3><table>`+(V.review||[]).map(v=>vrow(v,v=>B('✅','approve',v.id)+B('✖','reject',v.id)+B('⏩','priority',v.id,9))).join('')+`</table></section>`;
  h+=`<section><h3>${L('Planlanmış (YouTube açacak)','Scheduled (YouTube publishes)')}</h3><table>`+(V.scheduled||[]).map(v=>vrow(v,v=>B('+1h','delay',v.id,60)+B('⛔','cancel',v.id))).join('')+`</table></section>`}
 if(TAB=='videos'){for(const [k,n] of [['public',L('Herkese açık','Public')],['scheduled',L('Planlanmış','Scheduled')],['private',L('Gizli','Private')],['other',L('Diğer','Other')]]){
  h+=`<section><h3>${n} (${(V[k]||[]).length})</h3><table>`+(V[k]||[]).map(v=>vrow(v,v=>['failed','cancelled','rejected','interrupted'].includes(v.status)?B('↻','retry',v.id):(k=='scheduled'?B('+1h','delay',v.id,60)+B('⛔','cancel',v.id):''))).join('')+`</table></section>`}}
 if(TAB=='cal'){h+=`<section style="grid-column:1/-1"><h3>${L('Takvim ve kuyruk','Calendar and queue')}</h3><table>`+(S.calendar||[]).map(c=>`<tr><td><span class=tag>${esc(c.kind)}</span> ${esc(c.when||'')} ${c.in?'<span class=tag>⏰ '+esc(c.in)+'</span>':''} ${esc(c.title||'')}<br><span class=mut>${esc(c.state)} ${esc(c.detail||'')}</span></td><td style="white-space:nowrap">${c.kind=='slot'?`<button onclick="act('skip_slot',0,${c.state!='skipped'},'${esc(c.key)}')">${c.state=='skipped'?'↩':'⏭'}</button><button onclick="act('delay_slot',0,60,'${esc(c.key)}')">+1h</button>`:c.kind=='job'?`<button onclick="act('cancel_job',0,'${esc(c.key)}')">✖</button>`:''}</td></tr>`).join('')+`</table><div class=row>${['stats','trends','news','longform','publish','report','weekly'].map(j=>B('▶ '+j,'run',0,j)).join('')}</div></section>`}
 if(TAB=='comments'){h+=`<section style="grid-column:1/-1"><h3>${L('Cevap taslakları ve işaretli yorumlar','Reply drafts and flagged comments')}</h3><table>`+(S.comments||[]).map((c,i)=>`<tr><td><b>${esc(c.author)}</b> <span class=tag>${esc(c.category||'')}</span> ${c.moderation?'<span class=tag>'+esc(c.moderation)+'</span>':''}<br>${esc(c.text)}${c.draft?`<br><textarea id=d${i} rows=2 style="width:100%">${esc(c.draft)}</textarea>`:''}</td><td>${c.draft_status=='pending'?`<button onclick="act('reply',0,document.getElementById('d${i}').value,'${esc(c.comment_id)}')">↩</button><button onclick="act('reply_reject',0,null,'${esc(c.comment_id)}')">✖</button>`:''}</td></tr>`).join('')+`</table></section>`;
  h+=`<section><h3>${L('İzleyici fikirleri','Viewer ideas')}</h3><table>`+(S.ideas||[]).map(x=>`<tr><td>${esc(x.text)} <span class=tag>×${x.votes}</span></td><td>${B('➕','idea',x.id)}</td></tr>`).join('')+`</table>
  <h3 style="margin-top:12px">${L('Hazır cevap ekle','Add a ready answer')}</h3><input id=fq placeholder="${L('Soru','Question')}" style="width:100%"><textarea id=fa rows=2 style="width:100%;margin-top:4px" placeholder="${L('Cevap','Answer')}"></textarea><button onclick="act('faq',0,{q:fq.value,a:fa.value})">OK</button></section>`}
 if(TAB=='stats'){for(const [k,v] of Object.entries(S.compare||{})){h+=`<section><h3>${esc(k)}</h3><table>`+v.map(r=>`<tr><td>${esc(r.group)}</td><td>${r.videos} video</td><td>${r.median_vph}/h</td><td>${r.median_pct}%</td></tr>`).join('')+`</table></section>`}
  h+=`<section><h3>${L('Rakipler','Competitors')}</h3><table>`+(S.competitors||[]).map(c=>`<tr><td>${esc(c.title)}<br><span class=mut>${esc(c.top_video)}</span></td><td>${(c.subscribers||0).toLocaleString()}</td><td>${Math.round(c.median_views||0).toLocaleString()}</td></tr>`).join('')+`</table></section>`;
  h+=`<section><h3>${L('Diğer platformlar','Other platforms')}</h3><table>`+(S.publications||[]).map(p=>`<tr><td><span class=tag>${esc(p.platform)}</span> ${esc(p.title)}<br><span class=mut>${esc(p.status)} ${esc(p.detail||'')}</span></td></tr>`).join('')+`</table></section>`}
 if(TAB=='settings'){const s=S.settings||{};h+=`<section style="grid-column:1/-1"><h3>${L('Kanal ayarları','Channel settings')}</h3><table>`+Object.entries(s).map(([k,v])=>`<tr><td>${esc(k)}</td><td>${typeof v=='boolean'?`<input type=checkbox data-k="${k}" ${v?'checked':''}>`:`<input data-k="${k}" style="width:100%" value="${esc(Array.isArray(v)?v.join(', '):v)}">`}</td></tr>`).join('')+`</table><button class=p onclick="saveSet()">${L('Kaydet','Save')}</button></section>`}
 m.innerHTML=h}
function saveSet(){const o={};document.querySelectorAll('[data-k]').forEach(e=>{o[e.dataset.k]=e.type=='checkbox'?e.checked:e.value});act('settings',0,o)}
load();setInterval(load,15000);
</script></html>"""
