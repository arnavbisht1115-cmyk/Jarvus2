import sys
from pathlib import Path

root=Path(sys.argv[1])
app=root/'src/App.tsx'
css=root/'src/style.css'
if not app.exists() or not css.exists():
    raise SystemExit("Expected src/App.tsx and src/style.css")

s=app.read_text()
old='<div className="core"><div className="core-inner"><AudioLines size={42}/><span>J</span></div></div>'
new='<div className="core"><div className="core-inner"><span className="reactor-wordmark">JARVIS</span><small className="reactor-subtitle">AI SYSTEM ONLINE</small></div></div>'
if old in s:
    s=s.replace(old,new,1)
elif 'className="reactor-wordmark"' not in s:
    raise SystemExit("Could not locate the existing reactor center markup")

s=s.replace('<div className="hero-kicker"><span /> STARK-CLASS INTERFACE <span /></div>',
            '<div className="hero-kicker"><span /> J.A.R.V.I.S SYSTEM ONLINE <span /></div>',1)
s=s.replace('<h1>Good {new Date().getHours() < 12 ? "morning" : new Date().getHours() < 18 ? "afternoon" : "evening"}.</h1>',
            '<h1>YOUR PERSONAL AI</h1>',1)
s=s.replace('<p>All systems are standing by.</p>','<p>Intelligence. Automation. Control.</p>',1)

nav_old='''        <nav className="jarvis-nav" aria-label="Main navigation">
          <button className={page === "dashboard" ? "active" : ""} onClick={() => setPage("dashboard")}>DASHBOARD</button>
          <button className={page === "chat" ? "active" : ""} onClick={() => setPage("chat")}>COMMAND</button>
          <button className={page === "security" ? "active" : ""} onClick={() => setPage("security")}>SECURITY</button>
          <button onClick={() => setSettingsOpen(true)}>SETTINGS</button>
        </nav>'''
nav_new='''        <nav className="jarvis-nav" aria-label="Main navigation">
          <button className={page === "dashboard" ? "active" : ""} onClick={() => setPage("dashboard")}>HOME</button>
          <button className={page === "chat" ? "active" : ""} onClick={() => setPage("chat")}>CHAT</button>
          <button className={page === "security" ? "active" : ""} onClick={() => setPage("security")}>DASHBOARD</button>
        </nav>'''
if nav_old in s: s=s.replace(nav_old,nav_new,1)
elif 'aria-label="Main navigation"' not in s: raise SystemExit("Could not locate navigation")
app.write_text(s)

c=css.read_text()
marker="/* JARVIS SCREENSHOT-MATCH BLUE REACTOR UI V4 */"
if marker not in c:
 c += r"""

/* JARVIS SCREENSHOT-MATCH BLUE REACTOR UI V4 */
:root{color-scheme:dark;--jr-blue:#20aaff;--jr-cyan:#a9f4ff}
html,body,#root{width:100%;min-height:100%;margin:0;background:#010205!important}
body{background:#010205!important;color:#eafaff}
.app-shell{width:100%;max-width:560px;min-height:100svh;margin:0 auto;padding-bottom:18px;overflow:hidden;background:radial-gradient(ellipse at 50% 39%,#061b32 0%,#020811 46%,#010205 78%)!important;border:0!important;position:relative}
.grid-bg{opacity:.08!important;background-size:26px 26px!important}
.topbar{height:52px!important;padding:0 13px!important;border-bottom:1px solid #12344a!important;background:rgba(1,4,10,.9)!important}
.brand-mark{width:27px!important;height:27px!important;border-color:#168fc9!important;box-shadow:0 0 14px #008bff66!important}
.brand-name{font-size:12px!important;letter-spacing:2px!important}
.brand-sub{font-size:6px!important;letter-spacing:1px!important}
.system-indicator{font-size:7px!important}
.icon-btn{width:31px!important;height:31px!important;background:#041321!important;border-color:#164665!important}
.hero{padding:12px 7px 5px!important;min-height:0!important;text-align:center!important;background:radial-gradient(ellipse at 50% 53%,rgba(0,143,255,.17),transparent 65%)!important}
.hero-kicker{font-size:7px!important;letter-spacing:2.2px!important;color:#66d9ff!important}
.hero h1{font:500 clamp(17px,4.5vw,23px) Orbitron,sans-serif!important;letter-spacing:3px!important;margin:8px 0 3px!important;color:#eafaff!important}
.hero>p{font:11px Rajdhani,sans-serif!important;letter-spacing:2px!important;color:#648ca8!important}
.core-wrap{width:min(91vw,420px)!important;height:min(91vw,420px)!important;max-width:420px!important;margin:0 auto 2px!important;isolation:isolate!important}
.core-wrap:before{content:""!important;position:absolute!important;inset:0!important;border:0!important;border-radius:50%!important;background:repeating-conic-gradient(from 0deg,rgba(87,213,255,.9) 0deg .35deg,transparent .45deg 8deg)!important;mask:radial-gradient(circle,transparent 0 34%,#000 36% 67%,transparent 69%)!important;opacity:.75!important;animation:jrRaySpin 38s linear infinite!important}
.core-wrap:after{content:""!important;position:absolute!important;inset:8%!important;border:1px solid rgba(68,201,255,.75)!important;border-radius:50%!important;background:repeating-conic-gradient(from 8deg,transparent 0deg 13deg,rgba(69,190,255,.23) 13.2deg 13.7deg)!important;mask:radial-gradient(circle,transparent 0 58%,#000 60% 100%)!important;animation:jrRaySpin 24s linear infinite reverse!important}
.orbit{border-color:rgba(74,201,255,.72)!important;box-shadow:0 0 17px rgba(0,157,255,.28)!important}
.orbit-one{width:86%!important;height:86%!important;border-width:2px!important;border-style:solid!important;animation:jarvisSpin 28s linear infinite!important}
.orbit-two{width:94%!important;height:48%!important;transform:rotate(38deg)!important;border-style:dashed!important;animation:jarvisCounterSpin 19s linear infinite!important}
.orbit-three{width:105%!important;height:33%!important;transform:rotate(-53deg)!important;border-color:rgba(92,223,255,.65)!important;animation:jarvisSpin 15s linear infinite!important}
.core-glow{width:42%!important;height:42%!important;inset:29%!important;background:radial-gradient(circle,#f1ffff 0%,#9aeeff 7%,#26bfff 21%,#0879e8 43%,rgba(0,92,220,.2) 70%,transparent 76%)!important;filter:blur(5px)!important;opacity:.98!important;box-shadow:0 0 48px #008fffcc,0 0 110px #006dff88!important}
.core{width:44%!important;height:44%!important;padding:0!important;border:1px solid #b6f4ff!important;border-radius:50%!important;background:radial-gradient(circle at 50% 45%,#eaffff 0%,#73ddff 4%,#168fe8 16%,#06477e 42%,#03152a 72%)!important;box-shadow:0 0 26px #13baffcc,0 0 65px #007bff99,inset 0 0 35px #8cecff88!important;animation:jrCorePulse 3.2s ease-in-out infinite!important;z-index:1}
.core-inner{width:100%!important;height:100%!important;display:flex!important;align-items:center!important;justify-content:center!important;flex-direction:column!important;border:1px solid rgba(197,247,255,.85)!important;border-radius:50%!important;background:radial-gradient(circle,rgba(185,244,255,.26),rgba(0,50,100,.25) 58%,rgba(0,8,20,.5))!important;color:#fff!important;box-shadow:inset 0 0 25px #8feaff77!important}
.core-inner svg{display:none!important}
.core-inner .reactor-wordmark{display:block!important;margin:0!important;font:600 clamp(18px,5.7vw,31px) Orbitron,sans-serif!important;letter-spacing:2px!important;color:#f2fdff!important;white-space:nowrap!important;text-shadow:0 0 5px #fff,0 0 13px #6ceaff,0 0 28px #008cff!important}
.core-inner .reactor-subtitle{display:block!important;margin-top:6px!important;font:7px Orbitron,sans-serif!important;letter-spacing:2px!important;color:#a4edff!important;text-shadow:0 0 10px #00aaff!important}
.core-label{display:none!important}
.jarvis-voice-prompt{margin:1px auto 8px!important;gap:4px!important;font-size:8px!important}
.jarvis-voice-prompt small{font-size:7px!important}
.telemetry{gap:12px!important;margin:5px 0 8px!important}
.telemetry span{font-size:6px!important}
.jarvis-nav{margin:5px 12px 10px!important;padding:3px!important;display:grid!important;grid-template-columns:repeat(3,1fr)!important;gap:3px!important;border:1px solid #143c57!important;border-radius:4px!important;background:#030b14!important}
.jarvis-nav button{padding:10px 3px!important;background:transparent!important;border:0!important;border-radius:2px!important;color:#6f9fb8!important;font:8px Orbitron,sans-serif!important;letter-spacing:1.4px!important}
.jarvis-nav button.active{color:#e4fbff!important;background:linear-gradient(180deg,#0d4d78,#06213a)!important;box-shadow:inset 0 0 13px #16aaff44,0 0 12px #008dff33!important}
.workspace{margin:0 11px 11px!important;border-radius:4px!important;border:1px solid #174765!important;background:linear-gradient(145deg,rgba(3,17,31,.97),rgba(1,7,14,.99))!important;box-shadow:0 0 28px #007dff17!important}
.panel-heading{padding:12px!important}
.panel-heading h2{font-size:12px!important}
.dashboard-grid{gap:6px!important;padding:9px!important}
.dash-tile{min-height:70px!important;padding:9px!important;border-radius:3px!important;background:linear-gradient(145deg,#071d32,#030c16)!important;border-color:#174764!important}
.dash-tile b{font-size:8px!important}
.dash-tile small{font-size:11px!important}
.dashboard-lower{padding:0 9px 10px!important}
.messages{height:31dvh!important;min-height:140px!important}
.status-strip{margin:0 11px 10px!important;padding:9px!important;background:#030c16!important;border-color:#143b53!important}
footer{padding:9px!important;font-size:6px!important}
@keyframes jrRaySpin{to{transform:rotate(360deg)}}
@keyframes jrCorePulse{0%,100%{transform:scale(.98);filter:brightness(.92)}50%{transform:scale(1.035);filter:brightness(1.18)}}
@media(max-height:740px){.hero{padding-top:7px!important}.core-wrap{width:min(78vw,340px)!important;height:min(78vw,340px)!important}.hero h1{margin:5px 0 2px!important}.telemetry{margin:2px 0 5px!important}}
"""
css.write_text(c)
print("Applied screenshot-matched full-screen blue reactor UI and JARVIS centre wordmark.")
