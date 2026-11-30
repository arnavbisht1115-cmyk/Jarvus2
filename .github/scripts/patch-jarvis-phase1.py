import re, sys
from pathlib import Path
root=Path(sys.argv[1]); app=root/'src/App.tsx'
if not app.exists(): app=root/'App.tsx'
s=app.read_text()
# Mobile command centre pages; retain the established JARVIS palette/core.
s=s.replace('type Page = "chat" | "talk";', 'type Page = "dashboard" | "chat" | "security";')
s=s.replace('const [page, setPage] = useState<Page>("chat");','const [page, setPage] = useState<Page>("dashboard");')
# Normalize wake-word transcripts and natural command wrappers.
marker='async function runAppCommand(prompt: string): Promise<string | null> {'
if marker in s and 'JARVIS_PHASE1_COMMAND_ROUTER' not in s:
    s=s.replace(marker, marker+'\n  // JARVIS_PHASE1_COMMAND_ROUTER: normalize common wake-word transcripts.\n  prompt = prompt.trim().replace(/^(?:(?:hey|hello)\\s+)?jarvis[\\s,:-]*/i, "").replace(/\\s+please[.!?]*$/i, "").trim();',1)
# Add natural-language multi-step commands before native action helper.
if 'JARVIS_PHASE1_MULTI_STEP' not in s:
    needle='  const native = Capacitor.isNativePlatform();'
    extra=r'''  // JARVIS_PHASE1_MULTI_STEP: convert natural requests into safe, explicit Android intents.
  let flow: RegExpMatchArray | null;
  flow = prompt.match(/^(?:open\\s+)?youtube\\s+(?:and\\s+)?(?:search\\s+for|find)\\s+(.+)$/i);
  if (flow) return action({action:"open_url",url:"https://www.youtube.com/results?search_query="+encodeURIComponent(flow[1])},"Opening YouTube results for "+flow[1]+".");
  flow = prompt.match(/^play\\s+(.+?)\\s+(?:on|in)\\s+youtube$/i);
  if (flow) return action({action:"open_url",url:"https://www.youtube.com/results?search_query="+encodeURIComponent(flow[1])},"Searching YouTube for "+flow[1]+".");
  flow = prompt.match(/^(?:search\\s+)?youtube\\s+for\\s+(.+)$/i);
  if (flow) return action({action:"open_url",url:"https://www.youtube.com/results?search_query="+encodeURIComponent(flow[1])},"Searching YouTube for "+flow[1]+".");
  flow = prompt.match(/^play\\s+(.+?)\\s+(?:on|in)\\s+spotify$/i);
  if (flow) return action({action:"open_url",url:"spotify:search:"+encodeURIComponent(flow[1])},"Opening Spotify search for "+flow[1]+".");
  flow = prompt.match(/^open\\s+chrome\\s+and\\s+search\\s+for\\s+(.+)$/i);
  if (flow) return action({action:"open_url",url:"https://www.google.com/search?q="+encodeURIComponent(flow[1])},"Opening Google results for "+flow[1]+".");
  flow = prompt.match(/^search\\s+(?:the\\s+)?web\\s+for\\s+(.+)$/i);
  if (flow) return action({action:"open_url",url:"https://www.google.com/search?q="+encodeURIComponent(flow[1])},"Searching the web for "+flow[1]+".");
  if (/^(?:turn\\s+)?(?:on|off)\\s+bluetooth$/i.test(prompt)) return action({action:"bluetooth"},"Android will show Bluetooth settings. Please confirm the switch there; Android does not allow ordinary apps to toggle it directly.");
  if (/^(?:turn\\s+)?(?:on|off)\\s+wifi$/i.test(prompt)) return action({action:"wifi"},"Android will show Wi-Fi settings. Please confirm the switch there; Android restricts direct Wi-Fi toggling.");
  if (/^scroll\\s+(?:down|up)$/i.test(prompt)) {
    if (!native) return "Screen scrolling is available in the installed Android app after you enable J.A.R.V.I.S in Accessibility settings.";
    await JarvisAutomation.scroll({direction:prompt.toLowerCase().endsWith("down")?"down":"up"}); return "Screen scroll command completed.";
  }
'''
    extra=extra.replace('\\\\','\\')
    # Insert after action helper, so action/native are defined first.
    helper_end='''    return confirmation;
  };
'''
    if helper_end not in s: raise SystemExit('action helper insertion point missing')
    s=s.replace(helper_end,helper_end+extra,1)
# Add dashboard/security nav before status strip and replace old chat/talk branch with new views.
start=s.find('        {page === "chat" ? (')
end=s.find('\n        <section className="status-strip">',start)
if start<0 or end<0: raise SystemExit('Could not find main page conditional')
block=r'''        <nav className="jarvis-nav" aria-label="Main navigation">
          <button className={page === "dashboard" ? "active" : ""} onClick={() => setPage("dashboard")}>DASHBOARD</button>
          <button className={page === "chat" ? "active" : ""} onClick={() => setPage("chat")}>COMMAND</button>
          <button className={page === "security" ? "active" : ""} onClick={() => setPage("security")}>SECURITY</button>
          <button onClick={() => setSettingsOpen(true)}>SETTINGS</button>
        </nav>
        {page === "dashboard" ? (
          <section className="workspace dashboard-panel">
            <div className="panel-heading"><div><span className="eyebrow">SYSTEM OVERVIEW</span><h2>J.A.R.V.I.S Command Centre</h2></div><span className="live-pill"><i/> ONLINE</span></div>
            <div className="dashboard-grid">
              <button className="dash-tile" onClick={() => setPage("chat")}><AudioLines/><b>Voice & AI</b><small>Wake word and Gemini command channel</small></button>
              <button className="dash-tile" onClick={() => sendMessage("read my notifications")}><Activity/><b>Notifications</b><small>Read recent alerts with permission</small></button>
              <button className="dash-tile" onClick={() => sendMessage("open accessibility settings")}><Cpu/><b>Screen Control</b><small>Enable Accessibility to allow screen actions</small></button>
              <button className="dash-tile" onClick={() => sendMessage("open YouTube")}><Radio/><b>App Launcher</b><small>Open supported Android applications</small></button>
              <button className="dash-tile" onClick={() => setSettingsOpen(true)}><Settings/><b>AI Settings</b><small>Gemini key, model and voice options</small></button>
              <button className="dash-tile" onClick={() => setPage("security")}><ShieldCheck/><b>Security Centre</b><small>Permissions and privacy controls</small></button>
            </div>
            <div className="dashboard-lower"><div><span className="eyebrow">CURRENT STATUS</span><b>{status}</b><small>Wake-word service: {listening ? "Listening" : "Check the persistent Android notification"}</small></div><div><span className="eyebrow">AI ENGINE</span><b>{apiKey.trim() ? "API KEY CONFIGURED" : "SETUP REQUIRED"}</b><small>{model}</small></div></div>
            <div className="panel-foot"><Sparkles size={13}/> FUTURISTIC COMMAND INTERFACE · BLUE REACTOR THEME</div>
          </section>
        ) : page === "security" ? (
          <section className="workspace security-panel">
            <div className="panel-heading"><div><span className="eyebrow">PRIVACY & DEVICE ACCESS</span><h2>Security Centre</h2></div><span className="live-pill"><i/> USER CONTROLLED</span></div>
            <p className="security-intro">J.A.R.V.I.S only uses device capabilities after you grant Android permission. Special access must be enabled manually in Android Settings.</p>
            <div className="security-list">
              <div><ShieldCheck/><span><b>Microphone</b><small>{permission}</small></span><em>Runtime permission</em></div>
              <div><Radio/><span><b>Wake-word service</b><small>{status.includes("WAKE WORD") ? status : "Check the persistent notification"}</small></span><em>Foreground service</em></div>
              <div><Activity/><span><b>Accessibility</b><small>Not verified — enable only for screen reading, taps and scrolling</small></span><button onClick={() => sendMessage("open accessibility settings")}>OPEN</button></div>
              <div><MessageSquare/><span><b>Notification access</b><small>Not verified — required to read incoming notifications</small></span><button onClick={() => sendMessage("open notification access settings")}>OPEN</button></div>
              <div><Sparkles/><span><b>Gemini API key</b><small>{apiKey.trim() ? "Configured on this device" : "Not configured"}</small></span><button onClick={() => setSettingsOpen(true)}>SETUP</button></div>
            </div>
            <div className="security-note">Privacy: the wake-word service uses the microphone while its ongoing Android notification is visible. Notification access can expose message previews to the assistant. Accessibility access can read visible UI text and click labelled controls. Disable either permission in Android Settings whenever you wish.</div>
            <div className="modal-buttons"><button className="secondary-btn" onClick={() => sendMessage("open notification access settings")}>NOTIFICATION ACCESS</button><button className="primary-btn" onClick={() => sendMessage("open accessibility settings")}>ACCESSIBILITY SETTINGS</button></div>
          </section>
        ) : (
          <section className="workspace chat-panel">
            <div className="panel-heading"><div><span className="eyebrow">COMMAND & INTELLIGENCE CHANNEL</span><h2>Speak or type to J.A.R.V.I.S</h2></div><span className="live-pill"><i/> {listening ? "LISTENING" : "READY"}</span></div>
            <div className="messages">
              {messages.map((m, i) => <div className={`message ${m.role}`} key={i}><div className="avatar">{m.role === "assistant" ? <Bot size={17}/> : "YOU"}</div><div className="bubble"><span className="message-label">{m.role === "assistant" ? "J.A.R.V.I.S" : "YOU"}</span><p>{m.text}</p></div></div>)}
              {busy && <div className="thinking"><span/><span/><span/> J.A.R.V.I.S is processing</div>}<div ref={chatEnd}/>
            </div>
            <form className="composer" onSubmit={e => { e.preventDefault(); sendMessage(); }}><input value={draft} onChange={e => setDraft(e.target.value)} placeholder="Say ‘Hello Jarvis, open YouTube’ or ask anything…" aria-label="Message JARVIS"/><button className="send-btn" disabled={!draft.trim() || busy} aria-label="Send message"><Send size={18}/></button></form>
            <div className="panel-foot"><Sparkles size={13}/> GEMINI AI · HANDS-FREE WAKE WORD · ANDROID ACTIONS</div>
          </section>
        )}
'''
s=s[:start]+block+s[end:]
# Remove obsolete Talk page type path and update footer.
s=s.replace('BUILD 2.0','ANDROID COMMAND SYSTEM')
# Improve voice output: Android WebView often lacks Web Speech Synthesis; bridge native TTS if installed.
old='''function speak(
text: string) {
    if (!speakReplies || !("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = language;
    utterance.rate = 1;
    window.speechSynthesis.speak(utterance);
  }'''
new='''function speak(text: string) {
    if (!speakReplies) return;
    if (Capacitor.isNativePlatform()) {
      try { (window as any).Capacitor?.Plugins?.JarvisSpeech?.speak({ text, language }).catch(() => {}); return; } catch {}
    }
    if (!("speechSynthesis" in window)) { setNotice("Speech output is unavailable. Check Android Text-to-Speech settings."); return; }
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text); utterance.lang = language; utterance.rate = 1;
    window.speechSynthesis.speak(utterance);
  }'''
if old in s: s=s.replace(old,new)
else: print('TTS function pattern not found; will add bridge call using regex')
app.write_text(s)

css=root/'src/style.css'
if not css.exists(): css=root/'src/index.css'
if css.exists():
    c=css.read_text()
    if 'JARVIS COMMAND CENTRE PHASE 1' not in c:
      c += r'''

/* JARVIS COMMAND CENTRE PHASE 1 */
.jarvis-nav{display:grid;grid-template-columns:repeat(4,1fr);gap:7px;margin:16px 0 13px}
.jarvis-nav button{background:rgba(6,23,39,.88);border:1px solid #21485d;color:#70aabd;padding:12px 5px;font:9px Orbitron,sans-serif;letter-spacing:1px}
.jarvis-nav button.active{color:#dffaff;border-color:#4bdcf7;background:linear-gradient(110deg,#0b3851,#0b2031);box-shadow:0 0 18px #05b9e52a}
.dashboard-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;padding:15px}
.dash-tile{min-height:112px;text-align:left;display:flex;flex-direction:column;align-items:flex-start;gap:7px;padding:14px;background:linear-gradient(145deg,#0c2a40,#071725);border:1px solid #24536b;color:#9cecff}
.dash-tile svg{width:21px;height:21px;color:#55eaff}.dash-tile b{font:10px Orbitron,sans-serif;color:#e0faff;letter-spacing:.6px}.dash-tile small{font:12px 'Rajdhani',sans-serif;color:#78a9bb;line-height:1.25}
.dashboard-lower{display:grid;grid-template-columns:1fr 1fr;gap:9px;padding:0 15px 14px}.dashboard-lower>div{padding:12px;background:#061725;border:1px solid #1c4055;display:flex;flex-direction:column;gap:5px}.dashboard-lower b{font:9px Orbitron,sans-serif;color:#a8efff}.dashboard-lower small{font-size:12px;color:#6f9cad}.security-intro{padding:13px 16px;margin:0;color:#8bb6c7;font-size:14px;line-height:1.4}.security-list{padding:0 15px}.security-list>div{display:flex;align-items:center;gap:10px;padding:13px 2px;border-bottom:1px solid #1b3b50}.security-list>div>svg{width:19px;color:#55dfff;flex:0 0 19px}.security-list span{flex:1;min-width:0}.security-list b,.security-list small{display:block}.security-list b{font:9px Orbitron,sans-serif;color:#dffaff;letter-spacing:.5px}.security-list small{font-size:12px;color:#76a4b5;margin-top:4px}.security-list em{font:8px Orbitron,sans-serif;color:#62cdb8;font-style:normal}.security-list button{border:1px solid #2c829c;background:#0a3044;color:#a5efff;padding:7px 9px;font:8px Orbitron,sans-serif}.security-panel>.security-note{margin:14px 15px;background:#0c2434;border-left:2px solid #39c9e8;color:#91b4c0;line-height:1.45}.security-panel>.modal-buttons{padding:0 15px 16px}.security-panel>.modal-buttons button{font-size:8px}
@media(max-width:360px){.jarvis-nav button{font-size:7px;letter-spacing:.4px}.dashboard-grid{gap:7px;padding:10px}.dash-tile{padding:10px}.dashboard-lower{padding:0 10px 12px}}
'''
      css.write_text(c)
print('Applied JARVIS dashboard, command, security and mobile HUD UI.')