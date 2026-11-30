import sys
from pathlib import Path

root=Path(sys.argv[1])
app=root/'src/App.tsx'
if not app.exists(): app=root/'App.tsx'
s=app.read_text()

# Recompose the existing hero around the reference image: one large energy reactor,
# with the J.A.R.V.I.S wordmark crossing its centre.
s=s.replace('<div className="core-wrap">\n            <div className="orbit orbit-one" />',
'''<div className="core-wrap">
            <div className="reactor-energy" />
            <div className="orbit orbit-one" />''',1)
s=s.replace('<div className="core-label">J.A.R.V.I.S <small>AI CORE</small></div>',
'''<div className="core-label">AI CORE <small>ONLINE</small></div>
            <div className="reactor-word">J.A.R.V.I.S</div>''',1)
# Keep the original dashboard, chat, security and settings features; only redesign the shell.
css=root/'src/style.css'
if not css.exists(): css=root/'src/index.css'
if not css.exists(): raise SystemExit('Global stylesheet not found')
c=css.read_text()
if 'JARVIS REFERENCE REACTOR V4' not in c:
 c += r"""

/* JARVIS REFERENCE REACTOR V4 — mobile adaptation of the supplied screenshot */
.app-shell{position:relative!important;max-width:100%!important;min-height:100dvh!important;background:#01040a!important;border:0!important}
.topbar{height:56px!important;min-height:56px!important;padding:7px 14px!important;background:rgba(1,5,12,.96)!important;border-bottom:1px solid rgba(48,178,255,.18)!important}
.brand-mark{width:34px!important;height:34px!important;border-radius:50%!important}
.brand-sub{display:none!important}
.brand-name{font-size:12px!important;letter-spacing:3px!important}
.top-actions .system-indicator{font-size:7px!important}
main{position:relative!important}
.hero{padding:42px 8px 5px!important;min-height:0!important;background:radial-gradient(ellipse at 50% 43%,rgba(0,105,255,.15),transparent 65%)!important}
.hero-kicker{display:none!important}
.hero h1,.hero>p{display:none!important}
.core-wrap{width:min(94vw,470px)!important;height:min(94vw,470px)!important;max-height:54dvh!important;max-width:54dvh!important;margin:4px auto 12px!important;position:relative!important;isolation:isolate!important}
.core-wrap:before{inset:2%!important;border:2px solid rgba(35,160,255,.85)!important;border-radius:50%!important;background:radial-gradient(circle,transparent 54%,rgba(5,115,255,.10) 55%,transparent 57%),repeating-radial-gradient(circle,transparent 0 28px,rgba(64,190,255,.22) 29px 30px,transparent 31px 42px)!important;box-shadow:0 0 18px #008cff66,inset 0 0 32px #007bff33!important}
.core-wrap:after{inset:8%!important;border:1px dashed rgba(111,218,255,.85)!important;border-radius:50%!important;animation:jarvisCounterSpin 32s linear infinite!important}
.reactor-energy{position:absolute;inset:4%;z-index:0;border-radius:50%;background:repeating-conic-gradient(from 0deg,transparent 0deg 5deg,rgba(61,190,255,.9) 5.2deg 5.55deg,transparent 5.8deg 15deg);-webkit-mask:radial-gradient(circle,transparent 0 26%,#000 27% 70%,transparent 71%);mask:radial-gradient(circle,transparent 0 26%,#000 27% 70%,transparent 71%);filter:drop-shadow(0 0 5px #079dff);animation:jarvisSpin 45s linear infinite}
.orbit{z-index:1!important;border-color:rgba(91,203,255,.82)!important;box-shadow:0 0 14px #008fff55!important}
.orbit-one{inset:7%!important;border-width:2px!important;border-style:solid!important;animation:jarvisSpin 27s linear infinite!important}
.orbit-two{inset:17%!important;border-style:dashed!important;animation:jarvisCounterSpin 19s linear infinite!important}
.orbit-three{inset:28%!important;border-width:1px!important;animation:jarvisSpin 13s linear infinite!important}
.core-glow{z-index:2!important;inset:38%!important;border-radius:50%!important;background:radial-gradient(circle,#fff 0%,#d9f8ff 5%,#66d9ff 16%,#078cff 35%,rgba(0,90,255,.22) 68%,transparent 75%)!important;filter:blur(2px)!important;box-shadow:0 0 30px #00aaff,0 0 70px #006dffbb,0 0 110px #005dff55!important}
.core{z-index:3!important;inset:43%!important;border:1px solid rgba(190,246,255,.9)!important;border-radius:50%!important;background:radial-gradient(circle at 40% 35%,#f1fdff 0%,#70ddff 13%,#0878cb 42%,#03162c 78%)!important;box-shadow:0 0 25px #00aaffaa,inset 0 0 25px #b6f6ff77!important}
.core-inner svg,.core-inner span{display:none!important}
.core-label{z-index:4!important;top:76%!important;left:50%!important;transform:translateX(-50%)!important;font:8px Orbitron,sans-serif!important;letter-spacing:3px!important;color:#9beaff!important;text-align:center!important;white-space:nowrap!important}
.core-label small{color:#55bfff!important;margin-left:7px!important}
.reactor-word{position:absolute;z-index:8;left:50%;top:50%;transform:translate(-50%,-50%);width:100%;text-align:center;white-space:nowrap;font:600 clamp(23px,7.3vw,42px) Orbitron,sans-serif;letter-spacing:clamp(3px,1.5vw,8px);color:#effcff;text-shadow:0 0 5px #fff,0 0 15px #3ad4ff,0 0 34px #008cff,0 0 60px #006bff;pointer-events:none}
.jarvis-voice-prompt{margin:0 auto 8px!important;gap:4px!important}
.telemetry{margin:5px auto 8px!important;gap:6px!important}
.telemetry span{font-size:6px!important}
.jarvis-nav{position:absolute!important;z-index:20!important;top:0!important;left:50%!important;transform:translateX(-50%)!important;width:min(62vw,300px)!important;margin:0!important;padding:0!important;display:grid!important;grid-template-columns:repeat(4,1fr)!important;gap:2px!important;background:transparent!important;border:0!important}
.jarvis-nav button{padding:7px 1px!important;background:transparent!important;border:0!important;color:#7e9eb5!important;font:7px Orbitron,sans-serif!important;letter-spacing:.3px!important}
.jarvis-nav button.active{background:transparent!important;color:#b8edff!important;box-shadow:inset 0 -1px #44caff!important}
.workspace{margin:8px 10px 12px!important;border:1px solid rgba(49,164,255,.24)!important;border-radius:5px!important;background:rgba(2,9,19,.94)!important;box-shadow:0 0 24px #006dff16!important}
.dashboard-grid{gap:6px!important;padding:8px!important}
.dash-tile{min-height:64px!important;padding:8px!important;background:linear-gradient(145deg,#06182a,#020914)!important;border-color:#123a59!important}
.dash-tile small{font-size:10px!important}
.dashboard-lower{padding:0 8px 8px!important}
.panel-heading{padding:10px 11px 7px!important}
.status-strip{margin:0 10px 9px!important;padding:8px!important;background:#030b15!important;border-color:#12334c!important}
footer{padding:8px!important;font-size:6px!important}
@media(max-height:720px){.hero{padding-top:37px!important}.core-wrap{width:min(84vw,390px)!important;height:min(84vw,390px)!important;max-height:47dvh!important;max-width:47dvh!important}.jarvis-voice-prompt{margin-bottom:4px!important}.telemetry{margin:3px auto 5px!important}}
@media(min-width:600px){.app-shell{max-width:560px!important;margin:0 auto!important}.core-wrap{max-height:470px!important;max-width:470px!important}}
"""
 css.write_text(c)
app.write_text(s)
print('Applied screenshot-led blue reactor interface.')
