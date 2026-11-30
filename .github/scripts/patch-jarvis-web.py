import re, sys
from pathlib import Path
root = Path(sys.argv[1])
p = root / "src/App.tsx"
if not p.exists(): p = root / "App.tsx"
if not p.exists(): raise SystemExit("JARVIS App.tsx not found")
s = p.read_text()
voice = '''
type JarvisVoicePlugin = { listen(options: { language: string }): Promise<{ matches?: string[] }>; stop(): Promise<void> };
const JarvisVoice = registerPlugin<JarvisVoicePlugin>("JarvisVoice");
'''
if "const JarvisVoice = registerPlugin" not in s:
    s = s.replace('const JarvisApps = registerPlugin<JarvisAppsPlugin>("JarvisApps");', 'const JarvisApps = registerPlugin<JarvisAppsPlugin>("JarvisApps");\\n' + voice, 1)
old = '''        const result = await SpeechRecognition.start({
          language, maxResults: 1, partialResults: false, popup: true
        });'''
new = '''        const result = await JarvisVoice.listen({ language });'''
if old in s: s = s.replace(old, new, 1)
s = s.replace('import { Capacitor } from "@capacitor/core";', 'import { Capacitor, registerPlugin } from "@capacitor/core";')
s = s.replace("type JarvisVoicePlugin = { listen(options: { language: string }): Promise<{ matches?: string[] }> };", "type JarvisVoicePlugin = { listen(options: { language: string }): Promise<{ matches?: string[] }>; stop(): Promise<void> };")
s = s.replace('        const available = await SpeechRecognition.available();\n        if (!(available as any)?.available) throw new Error("Speech recognition is not available on this device.");\n', "")
marker = 'type Page = "chat" | "talk";'
helper = r'''
type JarvisAppsPlugin = { launch(options: { packageNames: string[] }): Promise<void> };
const JarvisApps = registerPlugin<JarvisAppsPlugin>("JarvisApps");
type JarvisVoicePlugin = { listen(options: { language: string }): Promise<{ matches?: string[] }> };
const JarvisVoice = registerPlugin<JarvisVoicePlugin>("JarvisVoice");

async function runAppCommand(prompt: string): Promise<string | null> {
  const match = prompt.trim().match(/^(?:please\s+)?(?:open|launch|start)\s+(.+?)\s*$/i);
  if (!match) return null;
  const name = match[1].toLowerCase().replace(/[.!?]/g, "").trim();
  const apps: Record<string, string[]> = {
    "whatsapp": ["com.whatsapp"],
    "spotify": ["com.spotify.music"],
    "youtube": ["com.google.android.youtube"],
    "gmail": ["com.google.android.gm"],
    "email": ["com.google.android.gm"],
    "chrome": ["com.android.chrome"],
    "browser": ["com.android.chrome"],
    "maps": ["com.google.android.apps.maps"],
    "google maps": ["com.google.android.apps.maps"],
    "settings": ["com.android.settings"],
    "phone": ["com.samsung.android.dialer", "com.google.android.dialer"],
    "dialer": ["com.samsung.android.dialer", "com.google.android.dialer"],
    "messages": ["com.samsung.android.messaging", "com.google.android.apps.messaging"],
    "sms": ["com.samsung.android.messaging", "com.google.android.apps.messaging"],
    "camera": ["com.sec.android.app.camera", "com.android.camera2"],
    "calculator": ["com.sec.android.app.popupcalculator", "com.google.android.calculator"]
  };
  const packageNames = apps[name];
  if (!packageNames) return null;
  if (!Capacitor.isNativePlatform()) return "App launching is available in the installed Android app, not the browser preview.";
  try {
    await JarvisApps.launch({ packageNames });
    return "Opening " + name + ".";
  } catch (error: any) {
    return "I couldn't open " + name + ": " + (error?.message || "the app may not be installed.");
  }
}
'''
if "const JarvisApps = registerPlugin" not in s:
    if marker not in s: raise SystemExit("JARVIS type marker not found")
    s = s.replace(marker, marker + "\n" + helper, 1)
old = '''                      let response: Response;
                      try {
                        response = await fetch(endpoint, {
                          method: "POST",
                          headers: { "Content-Type": "application/json", "x-goog-api-key": apiKey.trim() },
                          signal: controller.signal,
                          body: JSON.stringify({
                            system_instruction: { parts: [{ text: systemPrompt }] },
                            contents,
                            generationConfig: { temperature: 0.65, maxOutputTokens: 2048, thinkingConfig: { thinkingLevel: (modelId === "gemini-3.5-flash-lite" || modelId === "gemini-3.6-flash") ? "minimal" : "low" } }
                          })
                        });
                      } finally {
                        window.clearTimeout(timeoutId);
                      }
                      const data = await response.json().catch(() => ({} as any));'''
new = '''                      let response: Response;
                      let data: any;
                      try {
                        response = await fetch(endpoint, {
                          method: "POST",
                          headers: { "Content-Type": "application/json", "x-goog-api-key": apiKey.trim() },
                          signal: controller.signal,
                          body: JSON.stringify({
                            system_instruction: { parts: [{ text: systemPrompt }] },
                            contents,
                            generationConfig: { temperature: 0.65, maxOutputTokens: 2048, thinkingConfig: { thinkingLevel: (modelId === "gemini-3.5-flash-lite" || modelId === "gemini-3.6-flash") ? "minimal" : "low" } }
                          })
                        });
                        data = await response.json().catch(() => ({} as any));
                      } finally {
                        window.clearTimeout(timeoutId);
                      }'''
if old in s: s=s.replace(old,new,1)
s=s.replace('["gemini-3.5-flash-lite", "gemini-3.8-flash", selectedModel, "gemini-3.6-flash"]','["gemini-3.8-flash", "gemini-3.5-flash-lite", selectedModel]')
needle='      const answer = await askGemini(prompt);'
if 'const deviceResult = await runAppCommand(prompt);' not in s:
    inject='''      const deviceResult = await runAppCommand(prompt);
      if (deviceResult) {
        setMessages(prev => [...prev, { role: "assistant", text: deviceResult }]);
        speak(deviceResult);
        setStatus("SYSTEMS ONLINE");
        return;
      }
      const answer = await askGemini(prompt);'''
    if needle not in s: raise SystemExit("JARVIS sendMessage insertion point not found")
    s=s.replace(needle,inject,1)
s = s.replace("if (Capacitor.isNativePlatform()) await SpeechRecognition.stop();", "if (Capacitor.isNativePlatform()) await (JarvisVoice as any).stop();")
p.write_text(s)
print("Patched JARVIS app commands and Gemini request timeout.")
