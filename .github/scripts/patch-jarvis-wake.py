import re, sys
from pathlib import Path
root = Path(sys.argv[1])
android = root / 'android'
main = next(android.glob('app/src/main/java/**/MainActivity.java'), None)
if main is None: raise SystemExit('Capacitor MainActivity.java not found')
source = main.read_text()
m = re.search(r'package\s+([\w.]+);', source)
if not m: raise SystemExit('Cannot determine Android package')
pkg = m.group(1)
base = android / 'app/src/main/java' / Path(*pkg.split('.'))
base.mkdir(parents=True, exist_ok=True)

service = r'''package __PACKAGE__;
import android.app.*;
import android.content.*;
import android.os.*;
import android.speech.*;
import java.util.*;

public class JarvisWakeService extends Service {
    public static final String ACTION_COMMAND = "__PACKAGE__.WAKE_COMMAND";
    public static final String ACTION_STATE = "__PACKAGE__.WAKE_STATE";
    public static final String ACTION_RESUME = "__PACKAGE__.WAKE_RESUME";
    public static final String ACTION_STOP = "__PACKAGE__.WAKE_STOP";
    private static final int NOTIFICATION_ID = 7216;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private SpeechRecognizer recognizer;
    private boolean awaitingCommand = false;
    private boolean pausedForReply = false;
    private boolean destroyed = false;
    private String language = "en-IN";
    private boolean triedLanguageFallback = false;

    @Override public void onCreate() { super.onCreate(); createChannel(); }
    @Override public int onStartCommand(Intent intent, int flags, int startId) {
        String action = intent == null ? "" : intent.getAction();
        if (ACTION_STOP.equals(action)) { stopSelf(); return START_NOT_STICKY; }
        if (ACTION_RESUME.equals(action)) { pausedForReply = false; updateNotification("Say Jarvis or Hello Jarvis"); scheduleListen(1600); return START_STICKY; }
        if (intent != null) language = intent.getStringExtra("language") == null ? "en-IN" : intent.getStringExtra("language");
        triedLanguageFallback = false;
        try {
            Notification n = buildNotification("Say Jarvis or Hello Jarvis");
            if (Build.VERSION.SDK_INT >= 29) startForeground(NOTIFICATION_ID, n, android.content.pm.ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE);
            else startForeground(NOTIFICATION_ID, n);
        } catch (Exception e) { stopSelf(); return START_NOT_STICKY; }
        destroyed = false;
        scheduleListen(300);
        sendState("listening", "Say Jarvis or Hello Jarvis");
        return START_STICKY;
    }
    private void createChannel() {
        if (Build.VERSION.SDK_INT >= 26) {
            NotificationChannel c = new NotificationChannel("jarvis_wake_silent_v2", "J.A.R.V.I.S wake word", NotificationManager.IMPORTANCE_LOW);
            c.setDescription("Silent, ongoing status for J.A.R.V.I.S microphone service.");
            c.setSound(null, null);
            c.enableVibration(false);
            c.enableLights(false);
            c.setShowBadge(false);
            ((NotificationManager)getSystemService(NOTIFICATION_SERVICE)).createNotificationChannel(c);
        }
    }
    private Notification buildNotification(String text) {
        Intent open = getPackageManager().getLaunchIntentForPackage(getPackageName());
        PendingIntent pi = open == null ? null : PendingIntent.getActivity(this, 1, open, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        Notification.Builder b = Build.VERSION.SDK_INT >= 26 ? new Notification.Builder(this, "jarvis_wake_silent_v2") : new Notification.Builder(this);
        b.setSmallIcon(getApplicationInfo().icon).setContentTitle("J.A.R.V.I.S is active").setContentText(text).setOngoing(true).setCategory(Notification.CATEGORY_SERVICE);
        if (pi != null) b.setContentIntent(pi);
        Intent stop = new Intent(this, JarvisWakeService.class); stop.setAction(ACTION_STOP);
        PendingIntent stopPi = PendingIntent.getService(this, 2, stop, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        Intent resume = new Intent(this, JarvisWakeService.class); resume.setAction(ACTION_RESUME);
        PendingIntent resumePi = PendingIntent.getService(this, 3, resume, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        b.addAction(android.R.drawable.ic_media_play, "Resume listening", resumePi);
        b.addAction(android.R.drawable.ic_media_pause, "Stop listening", stopPi);
        return b.build();
    }
    private void updateNotification(String text) {
        try { ((NotificationManager)getSystemService(NOTIFICATION_SERVICE)).notify(NOTIFICATION_ID, buildNotification(text)); } catch (Exception ignored) { }
    }
    private void sendState(String state, String message) {
        Intent i = new Intent(ACTION_STATE); i.setPackage(getPackageName()); i.putExtra("state", state); i.putExtra("message", message); sendBroadcast(i);
    }
    private void scheduleListen(long delay) {
        if (destroyed || pausedForReply) return;
        handler.removeCallbacksAndMessages(null);
        handler.postDelayed(this::startRecognition, delay);
    }
    private void startRecognition() {
        if (destroyed || pausedForReply) return;
        try {
            if (!SpeechRecognizer.isRecognitionAvailable(this)) { sendState("error", "Android speech recognition is unavailable. Enable Speech Services by Google."); scheduleListen(5000); return; }
            destroyRecognizer();
            recognizer = SpeechRecognizer.createSpeechRecognizer(this);
            recognizer.setRecognitionListener(new RecognitionListener() {
                @Override public void onReadyForSpeech(Bundle p) { sendState(awaitingCommand ? "command" : "listening", awaitingCommand ? "Listening for your command" : "Say Jarvis or Hello Jarvis"); }
                @Override public void onBeginningOfSpeech() { }
                @Override public void onRmsChanged(float v) { }
                @Override public void onBufferReceived(byte[] b) { }
                @Override public void onEndOfSpeech() { }
                @Override public void onError(int error) {
                    destroyRecognizer();
                    // Do not restart on silence/no-match: Android speech services play an earcon on each new session.
                    if (error == SpeechRecognizer.ERROR_LANGUAGE_UNAVAILABLE && !triedLanguageFallback) { triedLanguageFallback = true; language = "en-IN".equals(language) ? "en-US" : "en-IN"; updateNotification("Trying alternate English recognition"); sendState("listening", "Trying alternate English recognition: " + language); scheduleListen(1200);\n                    } else if (error == SpeechRecognizer.ERROR_LANGUAGE_UNAVAILABLE) { pausedForReply = true; updateNotification("Speech language unavailable"); sendState("error", "Neither English (India) nor English (US) is available in your Android speech provider. Install/update Speech Recognition Services by Google and its English language data, then resume.");\n                    } else if (error == SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS) {
                        pausedForReply = true; updateNotification("Microphone permission required");
                        sendState("error", "Microphone permission was revoked. Re-enable it in Android Settings.");
                    } else if (error == SpeechRecognizer.ERROR_SPEECH_TIMEOUT || error == SpeechRecognizer.ERROR_NO_MATCH) {
                        pausedForReply = true; updateNotification("Listening paused to prevent repeated system sounds");
                        sendState("paused", "Listening paused after silence. Tap Resume listening in the notification.");
                    } else if (error == SpeechRecognizer.ERROR_RECOGNIZER_BUSY) {
                        scheduleListen(5000);
                    } else {
                        pausedForReply = true; updateNotification("Speech recognition paused");
                        sendState("error", "Android speech recognition stopped (error " + error + "). Resume listening to try again.");
                    }
                }
                @Override public void onResults(Bundle results) {
                    ArrayList<String> matches = results == null ? null : results.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
                    destroyRecognizer();
                    String heard = matches == null || matches.isEmpty() ? "" : matches.get(0).trim();
                    if (heard.isEmpty()) { pausedForReply = true; updateNotification("Listening paused"); sendState("paused", "No speech detected. Resume listening when ready."); }
                    else processTranscript(heard);
                }
                @Override public void onPartialResults(Bundle b) { }
                @Override public void onEvent(int e, Bundle b) { }
            });
            Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, language);
            intent.putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE, false);
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_PREFERENCE, language);
            intent.putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 2);
            intent.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, false);
            intent.putExtra(RecognizerIntent.EXTRA_CALLING_PACKAGE, getPackageName());
            recognizer.startListening(intent);
        } catch (Exception e) { destroyRecognizer(); sendState("error", "Could not start wake-word listening: " + e.getMessage()); scheduleListen(2500); }
    }
    private void processTranscript(String heard) {
        if (heard == null || heard.trim().isEmpty()) { scheduleListen(400); return; }
        String lower = heard.toLowerCase(Locale.ROOT);
        if (awaitingCommand) { awaitingCommand = false; dispatchCommand(heard); return; }
        java.util.regex.Matcher m = java.util.regex.Pattern.compile("\\b(?:hello\\s+)?jarvis\\b").matcher(lower);
        if (m.find()) {
            String command = heard.substring(Math.min(m.end(), heard.length())).replaceFirst("^[\\s,.:;!?-]+", "").trim();
            if (!command.isEmpty()) { dispatchCommand(command); return; }
            awaitingCommand = true;
            updateNotification("Wake phrase detected — say your command");
            sendState("command", "I'm listening. What can I do for you?");
            scheduleListen(350);
            return;
        }
        // Stop on unrelated speech instead of rapidly restarting the recognizer and beeping.
        pausedForReply = true;
        updateNotification("Waiting for manual resume");
        sendState("paused", "Say the wake phrase after resuming listening.");
    }
    private void dispatchCommand(String command) {
        pausedForReply = true;
        updateNotification("Command received — processing");
        Intent i = new Intent(ACTION_COMMAND); i.setPackage(getPackageName()); i.putExtra("command", command); sendBroadcast(i);
        sendState("processing", "Processing your command");
    }
    private void destroyRecognizer() {
        SpeechRecognizer r = recognizer; recognizer = null;
        if (r != null) { try { r.cancel(); } catch (Exception ignored) { } try { r.destroy(); } catch (Exception ignored) { } }
    }
    @Override public void onDestroy() { destroyed = true; handler.removeCallbacksAndMessages(null); destroyRecognizer(); try { stopForeground(true); } catch (Exception ignored) { } sendState("stopped", "Wake-word listening stopped"); super.onDestroy(); }
    @Override public android.os.IBinder onBind(Intent intent) { return null; }
}
'''.replace('__PACKAGE__', pkg)
(base / 'JarvisWakeService.java').write_text(service.replace('\\n', '\n'))

plugin = r'''package __PACKAGE__;
import android.content.*;
import android.os.Build;
import com.getcapacitor.*;
import com.getcapacitor.annotation.*;

@CapacitorPlugin(name = "JarvisWake", permissions = {@Permission(alias = "microphone", strings = {android.Manifest.permission.RECORD_AUDIO}), @Permission(alias = "notifications", strings = {android.Manifest.permission.POST_NOTIFICATIONS})})
public class JarvisWakePlugin extends Plugin {
    private BroadcastReceiver receiver;
    @Override public void load() {
        receiver = new BroadcastReceiver() {
            @Override public void onReceive(Context context, Intent intent) {
                if (intent == null) return;
                String action = intent.getAction();
                JSObject data = new JSObject();
                if (JarvisWakeService.ACTION_COMMAND.equals(action)) {
                    data.put("command", intent.getStringExtra("command"));
                    notifyListeners("wakeCommand", data, true);
                } else if (JarvisWakeService.ACTION_STATE.equals(action)) {
                    data.put("state", intent.getStringExtra("state"));
                    data.put("message", intent.getStringExtra("message"));
                    notifyListeners("wakeState", data, true);
                }
            }
        };
        IntentFilter f = new IntentFilter(); f.addAction(JarvisWakeService.ACTION_COMMAND); f.addAction(JarvisWakeService.ACTION_STATE);
        if (Build.VERSION.SDK_INT >= 33) getContext().registerReceiver(receiver, f, Context.RECEIVER_NOT_EXPORTED);
        else getContext().registerReceiver(receiver, f);
    }
    @PluginMethod public void start(PluginCall call) {
        if (Build.VERSION.SDK_INT >= 33 && getPermissionState("notifications") != PermissionState.GRANTED) { requestPermissionForAlias("notifications", call, "notificationResult"); return; }
        requestMicrophone(call);
    }
    @PermissionCallback private void notificationResult(PluginCall call) {
        if (Build.VERSION.SDK_INT >= 33 && getPermissionState("notifications") != PermissionState.GRANTED) { call.reject("Allow notifications so Android can show the required visible J.A.R.V.I.S listening notification."); return; }
        requestMicrophone(call);
    }
    private void requestMicrophone(PluginCall call) {
        if (getPermissionState("microphone") != PermissionState.GRANTED) { requestPermissionForAlias("microphone", call, "microphoneResult"); return; }
        startService(call);
    }
    @PermissionCallback private void microphoneResult(PluginCall call) {
        if (getPermissionState("microphone") != PermissionState.GRANTED) { call.reject("Microphone permission is required for the Jarvis wake phrase. Enable it in Android Settings."); return; }
        startService(call);
    }
    private void startService(PluginCall call) {
        try {
            Intent i = new Intent(getContext(), JarvisWakeService.class);
            i.putExtra("language", call.getString("language", "en-US"));
            if (Build.VERSION.SDK_INT >= 26) getContext().startForegroundService(i); else getContext().startService(i);
            call.resolve();
        } catch (Exception e) { call.reject("Could not start the visible wake-word service: " + e.getMessage()); }
    }
    @PluginMethod public void resume(PluginCall call) {
        try { Intent i = new Intent(getContext(), JarvisWakeService.class); i.setAction(JarvisWakeService.ACTION_RESUME); if (Build.VERSION.SDK_INT >= 26) getContext().startForegroundService(i); else getContext().startService(i); call.resolve(); }
        catch (Exception e) { call.reject(e.getMessage()); }
    }
    @PluginMethod public void stop(PluginCall call) { try { getContext().stopService(new Intent(getContext(), JarvisWakeService.class)); call.resolve(); } catch (Exception e) { call.reject(e.getMessage()); } }
    @Override protected void handleOnDestroy() { try { if (receiver != null) getContext().unregisterReceiver(receiver); } catch (Exception ignored) { } super.handleOnDestroy(); }
}
'''.replace('__PACKAGE__', pkg)
(base / 'JarvisWakePlugin.java').write_text(plugin)

# Register the plugin exactly once.
if 'registerPlugin(JarvisWakePlugin.class)' not in source:
    needle = 'registerPlugin(JarvisVoicePlugin.class);'
    if needle in source: source = source.replace(needle, needle + '\n        registerPlugin(JarvisWakePlugin.class);', 1)
    elif 'registerPlugin(JarvisAppsPlugin.class)' in source: source = source.replace('registerPlugin(JarvisAppsPlugin.class);', 'registerPlugin(JarvisAppsPlugin.class);\n        registerPlugin(JarvisWakePlugin.class);', 1)
    else: raise SystemExit('Could not find MainActivity plugin registration point')
    main.write_text(source)

manifest = android / 'app/src/main/AndroidManifest.xml'
ms = manifest.read_text()
for perm in ['android.permission.RECORD_AUDIO','android.permission.FOREGROUND_SERVICE','android.permission.FOREGROUND_SERVICE_MICROPHONE','android.permission.POST_NOTIFICATIONS']:
    if perm not in ms: ms = re.sub(r'(<manifest[^>]*>)', r'\1\n    <uses-permission android:name="'+perm+'"/>', ms, count=1)
service_decl = '<service android:name=".JarvisWakeService" android:enabled="true" android:exported="false" android:foregroundServiceType="microphone" />'
if 'JarvisWakeService' not in ms:
    ms = ms.replace('</application>', '    '+service_decl+'\n    </application>')
manifest.write_text(ms)

# Patch the React app: start wake listener at launch, route wake commands to the existing assistant, remove mic UI.
app = root / 'src/App.tsx'
if not app.exists(): app = root / 'App.tsx'
s = app.read_text()
if 'const sendMessageRef' not in s:
    s = s.replace('  const recognitionRef = useRef<any>(null);', '  const recognitionRef = useRef<any>(null);\n  const sendMessageRef = useRef<(text: string) => Promise<void>>(async () => {});', 1)
if 'const JarvisWake = registerPlugin' not in s:
    s = s.replace('const JarvisVoice = registerPlugin<JarvisVoicePlugin>("JarvisVoice");', 'const JarvisVoice = registerPlugin<JarvisVoicePlugin>("JarvisVoice");\ntype JarvisWakePlugin = { start(options: { language: string }): Promise<void>; resume(): Promise<void>; stop(): Promise<void>; addListener(eventName: string, listener: (data: any) => void): Promise<{ remove(): Promise<void> }> };\nconst JarvisWake = registerPlugin<JarvisWakePlugin>("JarvisWake");', 1)
# Attach listeners and request the microphone permission once when the app is foregrounded.
marker = '  useEffect(() => { chatEnd.current?.scrollIntoView({ behavior: "smooth" }); }, [messages, busy]);'
if 'JarvisWake.addListener("wakeCommand"' not in s:
    effect = '''\n  useEffect(() => {\n    if (!Capacitor.isNativePlatform()) return;\n    let alive = true;\n    let commandHandle: any = null;\n    let stateHandle: any = null;\n    (async () => {\n      try {\n        commandHandle = await JarvisWake.addListener("wakeCommand", async (event: any) => {\n          if (!alive) return;\n          const command = String(event?.command || "").trim();\n          if (command) { setStatus("WAKE WORD DETECTED"); await sendMessageRef.current(command); }\n        });\n        stateHandle = await JarvisWake.addListener("wakeState", (event: any) => {\n          if (!alive) return;\n          const state = String(event?.state || "");\n          if (state === "listening") { setListening(true); setStatus("WAKE WORD ACTIVE"); setPermission("Microphone granted"); }\n          else if (state === "command") { setListening(true); setStatus("AWAITING COMMAND"); }\n          else if (state === "processing") { setListening(false); setStatus("PROCESSING COMMAND"); }\n          else if (state === "stopped") { setListening(false); setStatus("WAKE WORD STOPPED"); }\n          else if (state === "error") { setListening(false); setStatus("WAKE WORD NEEDS ATTENTION"); setNotice(String(event?.message || "Wake-word service error")); }\n        });\n        await JarvisWake.start({ language: language === "en-IN" ? "en-US" : language });\n        if (alive) setStatus("WAKE WORD ACTIVE");\n      } catch (error: any) {\n        if (alive) { setStatus("MICROPHONE PERMISSION REQUIRED"); setNotice(error?.message || "Allow microphone permission to enable Jarvis wake word."); }\n      }\n    })();\n    return () => { alive = false; commandHandle?.remove?.(); stateHandle?.remove?.(); };\n  }, []);\n'''
    if marker not in s: raise SystemExit('Could not find React app initialization point')
    s = s.replace(marker, marker + effect, 1)
# Resume recognition after every command has completed and any spoken reply has started.
if 'await JarvisWake.resume()' not in s:
    s = s.replace('    } finally { setBusy(false); }', '    } finally { setBusy(false); if (Capacitor.isNativePlatform()) { try { await JarvisWake.resume(); } catch {} } }', 1)
if 'sendMessageRef.current = sendMessage;' not in s:
    s = s.replace('  async function testConnection() {', '  sendMessageRef.current = sendMessage;\n\n  async function testConnection() {', 1)
# Legacy manual voice handlers remain compiled but are no longer reachable from the UI.
# Remove the visible Chat/Talk navigation and microphone panel. Chat remains the primary assistant surface.
s = re.sub(r'\n        <nav className="tabs">.*?</nav>\n', '\n', s, count=1, flags=re.S)
s = s.replace('Tap the microphone and speak naturally.', 'Say “Jarvis” or “Hello Jarvis” to speak hands-free.')
s = s.replace('<div className="permission-box"><ShieldCheck size={17}/><div><b>Android permissions</b><small>Microphone access is requested only when you use voice features. Internet access is used for Gemini.</small></div><button onClick={requestMicPermission}>CHECK</button></div>', '<div className="permission-box"><ShieldCheck size={17}/><div><b>Hands-free wake word</b><small>J.A.R.V.I.S requests microphone access and runs a visible foreground listening service. Say “Jarvis” or “Hello Jarvis”. Stop listening from Android app settings.</small></div></div>')
app.write_text(s)
print('Installed J.A.R.V.I.S foreground wake-word service and automatic React integration.')