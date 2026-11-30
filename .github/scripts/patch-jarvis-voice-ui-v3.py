import re,sys
from pathlib import Path
root=Path(sys.argv[1]); app=root/'src/App.tsx'
if not app.exists(): app=root/'App.tsx'
s=app.read_text()
# Make speech output awaitable so the microphone stays paused until the spoken reply ends.
start=s.find('function speak(text: string) {')
end=s.find('\n\n  async function sendMessage', start)
if start<0 or end<0: raise SystemExit('Could not locate speak/sendMessage functions')
s=s[:start]+'''async function speak(text: string): Promise<void> {
    if (!speakReplies || !text.trim()) return;
    if (Capacitor.isNativePlatform()) {
      try { await JarvisSpeech.speak({ text, language }); return; }
      catch (e: any) { setNotice(e?.message || "Android speech output failed. Check the Text-to-Speech engine in Android Settings."); return; }
    }
    if (!("speechSynthesis" in window)) { setNotice("Speech output is unavailable. Check Android Text-to-Speech settings."); return; }
    await new Promise<void>((resolve) => {
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(text); utterance.lang = language; utterance.rate = 1;
      utterance.onend = () => resolve(); utterance.onerror = () => resolve();
      window.speechSynthesis.speak(utterance);
    });
  }'''+s[end:]
s=s.replace('        speak(deviceResult);','        await speak(deviceResult);')
s=s.replace('      speak(answer);','      await speak(answer);')
# Prevent overlapping commands and explicitly pause/resume wake listening around the full response.
if 'await JarvisWake.stop()' not in s[s.find('async function sendMessage'):s.find('function saveSettings')]:
    s=s.replace('    setBusy(true);\n    setStatus("GEMINI PROCESSING");','    setBusy(true);\n    if (Capacitor.isNativePlatform()) { try { await JarvisWake.stop(); } catch {} }\n    setStatus("PROCESSING COMMAND");',1)
# More useful, explicit app launcher errors are returned by native plugin and surfaced in chat.
# Add visible central voice prompt below the core on dashboard.
needle='''          <div className="telemetry">'''
if needle in s and 'JARVIS_VOICE_HALO_CTA' not in s:
    s=s.replace(needle,'''          <div className="jarvis-voice-prompt JARVIS_VOICE_HALO_CTA"><span className={listening ? "pulse-dot active" : "pulse-dot"}></span><b>{listening ? "LISTENING FOR JARVIS" : busy ? "PROCESSING YOUR REQUEST" : "SAY ‘HELLO JARVIS’"}</b><small>HANDS-FREE VOICE CONTROL</small></div>
          <div className="telemetry">''',1)
app.write_text(s)

# Patch the native wake listener: back off on recognizer errors and avoid rapid restart/beep loops.
wake=root/'.github/scripts/patch-jarvis-wake.py'
if wake.exists():
    w=wake.read_text()
    w=w.replace('private boolean destroyed = false;','private boolean destroyed = false;\n    private int consecutiveErrors = 0;')
    w=w.replace('''@Override public void onError(int error) { destroyRecognizer(); if (error == SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS) { sendState("error", "Microphone permission was revoked. Re-enable it in Android Settings."); scheduleListen(5000); } else scheduleListen(error == SpeechRecognizer.ERROR_RECOGNIZER_BUSY ? 1800 : 850); }''','''@Override public void onError(int error) { destroyRecognizer(); consecutiveErrors = Math.min(consecutiveErrors + 1, 5); if (error == SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS) { sendState("error", "Microphone permission was revoked. Re-enable it in Android Settings."); scheduleListen(10000); } else { long delay = error == SpeechRecognizer.ERROR_RECOGNIZER_BUSY ? 5000 : Math.min(3500L + (consecutiveErrors * 1200L), 10000L); scheduleListen(delay); } }''')
    w=w.replace('''String heard = matches == null || matches.isEmpty() ? "" : matches.get(0).trim();
                    processTranscript(heard);''','''String heard = matches == null || matches.isEmpty() ? "" : matches.get(0).trim();
                    if (heard.isEmpty()) { consecutiveErrors = Math.min(consecutiveErrors + 1, 5); scheduleListen(Math.min(3000L + consecutiveErrors * 1000L, 8000L)); return; }
                    consecutiveErrors = 0;
                    processTranscript(heard);''')
    w=w.replace('''if (heard == null || heard.trim().isEmpty()) { scheduleListen(400); return; }''','''if (heard == null || heard.trim().isEmpty()) { scheduleListen(4500); return; }''')
    # ACTION_RESUME must restore the foreground notification if Android recreated the service.
    w=w.replace('''if (ACTION_RESUME.equals(action)) { pausedForReply = false; updateNotification("Say Jarvis or Hello Jarvis"); scheduleListen(1600); return START_STICKY; }''','''if (ACTION_RESUME.equals(action)) { pausedForReply = false; try { Notification n=buildNotification("Say Jarvis or Hello Jarvis"); if (Build.VERSION.SDK_INT >= 29) startForeground(NOTIFICATION_ID,n,android.content.pm.ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE); else startForeground(NOTIFICATION_ID,n); } catch (Exception e) { stopSelf(); return START_NOT_STICKY; } scheduleListen(1800); return START_STICKY; }''')
    wake.write_text(w)

# Replace the generic dashboard tile-heavy look with the phone-first cinematic reactor presentation.
css=root/'src/style.css'
if not css.exists(): css=root/'src/index.css'
if css.exists():
    c=css.read_text()
    if 'JARVIS BLUE REACTOR PHONE INTERFACE V3' not in c:
      c += r'''

/* JARVIS BLUE REACTOR PHONE INTERFACE V3 */
:root{--jr-blue:#38cfff;--jr-cyan:#9af5ff;--jr-glow:rgba(0,174,255,.52)}
html,body,#root{min-height:100%;background:#02050b!important}
body{background:radial-gradient(ellipse at 50% 38%,#071b31 0%,#030914 45%,#010308 100%)!important;color:#eafaff}
.app-shell{max-width:520px;min-height:100dvh;margin:0 auto;background:linear-gradient(180deg,rgba(2,8,17,.97),rgba(1,5,12,.99));border-left:1px solid rgba(57,194,255,.13);border-right:1px solid rgba(57,194,255,.13);overflow:hidden}
.topbar{padding:13px 16px;border-bottom:1px solid rgba(70,201,255,.16);background:rgba(2,9,19,.92)}
.brand-mark{border:1px solid #1b8bb9!important;box-shadow:0 0 18px #00aaff35!important;color:#77eaff!important}
.brand-name{letter-spacing:3px!important}.brand-sub{font-size:8px!important;letter-spacing:1.3px!important}
.top-actions .system-indicator{font-size:8px!important;max-width:130px;overflow:hidden;white-space:nowrap}
.hero{padding:22px 15px 8px!important;min-height:0!important;text-align:center;background:radial-gradient(ellipse at 50% 52%,rgba(0,137,255,.14),transparent 58%)}
.hero-kicker{font-size:8px!important;letter-spacing:2.5px!important;color:#58c9f4!important}
.hero h1{font:500 clamp(21px,6vw,29px) Orbitron,sans-serif!important;letter-spacing:1px!important;margin:13px 0 5px!important}
.hero>p{font-size:12px!important;color:#80a9c2!important;letter-spacing:1px}
.core-wrap{width:min(78vw,330px)!important;height:min(78vw,330px)!important;margin:9px auto 10px!important;position:relative;isolation:isolate}
.core-wrap:before,.core-wrap:after{content:"";position:absolute;inset:7%;border:1px solid rgba(49,187,255,.5);border-radius:50%;box-shadow:0 0 20px rgba(0,157,255,.15),inset 0 0 25px rgba(0,157,255,.12);pointer-events:none}
.core-wrap:after{inset:16%;border-style:dashed;border-color:rgba(113,221,255,.6);animation:jarvisCounterSpin 26s linear infinite}
.orbit{border-color:rgba(53,194,255,.68)!important;box-shadow:0 0 13px rgba(0,163,255,.22)!important}
.orbit-one{border-width:2px!important;border-style:solid!important;inset:3%!important;animation:jarvisSpin 24s linear infinite!important}
.orbit-two{inset:12%!important;border-style:dashed!important;animation:jarvisCounterSpin 18s linear infinite!important}
.orbit-three{inset:22%!important;border-color:rgba(123,230,255,.7)!important;animation:jarvisSpin 12s linear infinite!important}
.core-glow{inset:27%!important;background:radial-gradient(circle,#e5fbff 0%,#68e4ff 8%,#159df5 27%,rgba(0,106,230,.36) 53%,transparent 73%)!important;filter:blur(3px)!important;box-shadow:0 0 40px #079dff90,0 0 90px #006dff55!important}
.core{inset:32%!important;border:1px solid rgba(154,241,255,.95)!important;background:radial-gradient(circle at 40% 35%,#e4fcff 0%,#3ecfff 12%,#075f9c 40%,#031529 72%)!important;box-shadow:0 0 24px #00aaffaa,inset 0 0 24px #a2f6ff66!important}
.core-inner{color:#eaffff!important;text-shadow:0 0 16px #62e5ff!important}
.core-inner svg{display:none!important}.core-inner span{font:500 clamp(42px,12vw,64px) Orbitron,sans-serif!important;color:#efffff!important;text-shadow:0 0 10px #fff,0 0 28px #00c8ff!important}
.core-label{font:10px Orbitron,sans-serif!important;letter-spacing:3px!important;color:#a9efff!important;text-shadow:0 0 9px #00aaff!important}
.core-label small{color:#53b9e9!important;letter-spacing:2px}
.jarvis-voice-prompt{display:flex;flex-direction:column;align-items:center;gap:5px;margin:8px auto 13px;color:#9cecff;font:9px Orbitron,sans-serif;letter-spacing:1.7px}
.jarvis-voice-prompt small{font:8px Rajdhani,sans-serif;color:#628fa8;letter-spacing:2px}
.pulse-dot{width:7px;height:7px;border-radius:50%;background:#49cfff;box-shadow:0 0 12px #29bfff;animation:jarvisPulse 2.5s ease-in-out infinite}
.pulse-dot.active{background:#fff;box-shadow:0 0 18px #fff,0 0 30px #00bfff}
.telemetry{display:flex!important;justify-content:center!important;flex-wrap:wrap;gap:8px!important;margin:8px 0 12px!important}
.telemetry span{font-size:7px!important;letter-spacing:1px!important;color:#6b9eb8!important}
.jarvis-nav{margin:9px 13px 11px!important;padding:4px!important;display:grid;grid-template-columns:repeat(4,1fr);background:#061321;border:1px solid #173e58;border-radius:7px;gap:3px!important}
.jarvis-nav button{padding:11px 2px!important;border:0!important;border-radius:4px;background:transparent!important;color:#6e9bb3!important;font:8px Orbitron,sans-serif!important;letter-spacing:.5px!important}
.jarvis-nav button.active{background:linear-gradient(180deg,#0d3b5b,#09253d)!important;color:#dffaff!important;box-shadow:inset 0 0 14px #00aaff25,0 0 12px #008dff20!important}
.workspace{margin:0 12px 13px!important;border:1px solid rgba(56,176,230,.28)!important;border-radius:8px!important;background:linear-gradient(145deg,rgba(5,19,34,.96),rgba(2,9,18,.98))!important;box-shadow:0 8px 28px #0008,inset 0 0 20px #0a5b8420!important}
.panel-heading{padding:14px 14px 9px!important}.panel-heading h2{font:11px Orbitron,sans-serif!important;letter-spacing:.7px}
.dashboard-grid{grid-template-columns:repeat(2,minmax(0,1fr))!important;gap:7px!important;padding:10px 12px!important}
.dash-tile{min-height:82px!important;padding:10px!important;background:linear-gradient(145deg,#091e32,#061321)!important;border:1px solid #17405a!important;border-radius:5px!important}
.dash-tile svg{color:#5adfff!important}.dash-tile b{font-size:8px!important}.dash-tile small{font-size:11px!important;color:#739bb0!important}
.dashboard-lower{padding:0 12px 12px!important}.dashboard-lower>div{background:#04101d!important;border-color:#153b52!important}
.security-panel,.chat-panel{min-height:260px}
.messages{max-height:34dvh!important;min-height:145px!important}
.composer{margin:10px!important;border:1px solid #1a5878!important;background:#041422!important;border-radius:6px!important}
.composer input{font-size:13px!important}
.send-btn{background:#0a5b85!important;color:#dffaff!important}
.panel-foot{font-size:7px!important;letter-spacing:1px!important;color:#568aa6!important}
.status-strip{margin:0 12px 12px!important;padding:10px!important;background:#04101c!important;border:1px solid #143a50!important;border-radius:6px!important}
footer{font-size:7px!important;letter-spacing:1.3px!important;color:#52758b!important;padding:13px}
@keyframes jarvisSpin{to{transform:rotate(360deg)}}@keyframes jarvisCounterSpin{to{transform:rotate(-360deg)}}@keyframes jarvisPulse{0%,100%{opacity:.45;transform:scale(.8)}50%{opacity:1;transform:scale(1.2)}}
@media(max-height:740px){.hero{padding-top:12px!important}.core-wrap{width:min(65vw,275px)!important;height:min(65vw,275px)!important}.hero h1{margin-top:8px!important}.telemetry{margin:5px 0 7px!important}}
'''
      css.write_text(c)
print('Patched awaitable TTS, command lifecycle, wake backoff, and blue reactor phone UI.')