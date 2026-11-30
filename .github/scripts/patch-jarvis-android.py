import re, sys
from pathlib import Path
root = Path(sys.argv[1])
android = root / "android"
main = next(android.glob("app/src/main/java/**/MainActivity.java"), None)
if main is None: raise SystemExit("Capacitor MainActivity.java not found")
source = main.read_text()
m = re.search(r'package\s+([\w.]+);', source)
if not m: raise SystemExit("Cannot determine Android package")
package = m.group(1)
base = android / "app/src/main/java" / Path(*package.split("."))
base.mkdir(parents=True, exist_ok=True)
plugin = base / "JarvisAppsPlugin.java"
plugin.write_text(f'''package {package};
import android.content.Intent;
import android.content.pm.PackageManager;
import com.getcapacitor.JSArray;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;

@CapacitorPlugin(name = "JarvisApps")
public class JarvisAppsPlugin extends Plugin {{
    @PluginMethod
    public void launch(PluginCall call) {{
        JSArray names = call.getArray("packageNames");
        if (names == null || names.length() == 0) {{
            call.reject("No Android app package was supplied.");
            return;
        }}
        PackageManager pm = getContext().getPackageManager();
        for (int i = 0; i < names.length(); i++) {{
            String packageName = names.optString(i, "");
            if (packageName.isEmpty()) continue;
            Intent intent = pm.getLaunchIntentForPackage(packageName);
            if (intent != null) {{
                intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                getContext().startActivity(intent);
                call.resolve();
                return;
            }}
        }}
        call.reject("None of the matching apps is installed or launchable.");
    }}
}}
''')
if "registerPlugin(JarvisAppsPlugin.class)" not in source:
    source = source.replace(
        "public class MainActivity extends BridgeActivity {",
        "public class MainActivity extends BridgeActivity {\n    @Override public void onCreate(android.os.Bundle savedInstanceState) {\n        registerPlugin(JarvisAppsPlugin.class);\n        super.onCreate(savedInstanceState);\n    }"
    )
    main.write_text(source)
manifest = android / "app/src/main/AndroidManifest.xml"
ms = manifest.read_text()
if 'android.permission.RECORD_AUDIO' not in ms:
    ms = re.sub(r'(<manifest[^>]*>)', r'\1\n    <uses-permission android:name="android.permission.RECORD_AUDIO"/>', ms, count=1)
    manifest.write_text(ms)
if "<queries>" not in ms:
    queries = '''<queries>
        <package android:name="com.whatsapp"/>
        <package android:name="com.spotify.music"/>
        <package android:name="com.google.android.youtube"/>
        <package android:name="com.google.android.gm"/>
        <package android:name="com.android.chrome"/>
        <package android:name="com.google.android.apps.maps"/>
        <package android:name="com.android.settings"/>
        <package android:name="com.sec.android.app.camera"/>
        <package android:name="com.android.camera2"/>
        <package android:name="com.samsung.android.messaging"/>
        <package android:name="com.google.android.apps.messaging"/>
        <package android:name="com.samsung.android.dialer"/>
        <package android:name="com.google.android.dialer"/>
        <package android:name="com.sec.android.app.popupcalculator"/>
        <package android:name="com.google.android.calculator"/>
    </queries>'''
    ms = re.sub(r'(<manifest[^>]*>)', r'\1\n    ' + queries + '\n', ms, count=1)
    manifest.write_text(ms)


if '<action android:name="android.speech.RecognitionService"/>' not in ms:
    ms = ms.replace("</queries>", """        <intent>
            <action android:name="android.speech.RecognitionService"/>
        </intent>
    </queries>""")
    manifest.write_text(ms)


voice = base / "JarvisVoicePlugin.java"
voice.write_text(f'''package {package};
import android.content.Intent;
import android.os.Bundle;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import com.getcapacitor.JSArray;
import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.PermissionState;
import com.getcapacitor.annotation.CapacitorPlugin;
import com.getcapacitor.annotation.Permission;
import com.getcapacitor.annotation.PermissionCallback;
import java.util.ArrayList;

@CapacitorPlugin(name = "JarvisVoice", permissions = {{@Permission(alias = "microphone", strings = {{android.Manifest.permission.RECORD_AUDIO}})}})
public class JarvisVoicePlugin extends Plugin {{
    private SpeechRecognizer recognizer;
    private PluginCall activeCall;

    @PluginMethod
    public void listen(PluginCall call) {{
        if (getPermissionState("microphone") != PermissionState.GRANTED) {{
            requestPermissionForAlias("microphone", call, "microphonePermissionResult");
            return;
        }}
        startRecognition(call);
    }}

    @PermissionCallback
    private void microphonePermissionResult(PluginCall call) {{
        if (getPermissionState("microphone") != PermissionState.GRANTED) {{
            call.reject("J.A.R.V.I.S needs microphone permission to hear your commands. Allow Microphone when Android asks.");
            return;
        }}
        startRecognition(call);
    }}

    private void startRecognition(PluginCall call) {{
        getActivity().runOnUiThread(() -> {{
            if (activeCall != null) {{
                call.reject("Voice recognition is already running.");
                return;
            }}
            if (!SpeechRecognizer.isRecognitionAvailable(getContext())) {{
                call.reject("Android has no active speech-recognition service. Enable or update Speech Services by Google, then restart the phone.");
                return;
            }}
            try {{
                activeCall = call;
                String language = call.getString("language", "en-US");
                // Many Android speech providers do not ship an en-IN model; use broadly available English.
                if ("en-IN".equalsIgnoreCase(language)) language = "en-US";
                recognizer = SpeechRecognizer.createSpeechRecognizer(getContext());
                recognizer.setRecognitionListener(new RecognitionListener() {{
                    @Override public void onReadyForSpeech(Bundle params) {{ }}
                    @Override public void onBeginningOfSpeech() {{ }}
                    @Override public void onRmsChanged(float rmsdB) {{ }}
                    @Override public void onBufferReceived(byte[] buffer) {{ }}
                    @Override public void onEndOfSpeech() {{ }}
                    @Override public void onError(int error) {{
                        PluginCall pending = activeCall;
                        cleanup();
                        if (pending != null) pending.reject(errorMessage(error));
                    }}
                    @Override public void onResults(Bundle results) {{
                        ArrayList<String> matches = results == null ? null : results.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
                        PluginCall pending = activeCall;
                        cleanup();
                        if (pending == null) return;
                        if (matches == null || matches.isEmpty() || matches.get(0).trim().isEmpty()) {{
                            pending.reject("I couldn't hear any words. Please speak clearly and try again.");
                            return;
                        }}
                        JSArray values = new JSArray();
                        for (String match : matches) values.put(match);
                        JSObject response = new JSObject();
                        response.put("matches", values);
                        pending.resolve(response);
                    }}
                    @Override public void onPartialResults(Bundle partialResults) {{ }}
                    @Override public void onEvent(int eventType, Bundle params) {{ }}
                }});
                Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
                intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
                intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, language);
                intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_PREFERENCE, language);
                intent.putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 3);
                intent.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, false);
                intent.putExtra(RecognizerIntent.EXTRA_CALLING_PACKAGE, getContext().getPackageName());
                recognizer.startListening(intent);
            }} catch (Exception error) {{
                PluginCall pending = activeCall;
                cleanup();
                if (pending != null) pending.reject("Could not start Android speech recognition: " + error.getMessage());
            }}
        }});
    }}

    @PluginMethod
    public void stop(PluginCall call) {{
        getActivity().runOnUiThread(() -> {{
            PluginCall pending = activeCall;
            cleanup();
            if (pending != null) {{
                JSObject response = new JSObject();
                response.put("matches", new JSArray());
                pending.resolve(response);
            }}
            call.resolve();
        }});
    }}

    private void cleanup() {{
        SpeechRecognizer current = recognizer;
        recognizer = null;
        activeCall = null;
        if (current != null) {{
            try {{ current.cancel(); }} catch (Exception ignored) {{ }}
            try {{ current.destroy(); }} catch (Exception ignored) {{ }}
        }}
    }}

    private String errorMessage(int error) {{
        switch (error) {{
            case SpeechRecognizer.ERROR_AUDIO: return "Microphone audio error. Check microphone access.";
            case SpeechRecognizer.ERROR_CLIENT: return "Speech service was interrupted. Tap Start Talking again.";
            case SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS: return "Microphone permission is missing. Allow it in Android Settings.";
            case 13: return "The selected speech language is not installed. Install English (US) speech data in Google Speech Services, or select another available language.";
            case SpeechRecognizer.ERROR_NETWORK:
            case SpeechRecognizer.ERROR_NETWORK_TIMEOUT: return "Speech service network error. Check your internet connection.";
            case SpeechRecognizer.ERROR_NO_MATCH: return "I didn't catch that. Speak a little louder and try again.";
            case SpeechRecognizer.ERROR_RECOGNIZER_BUSY: return "Speech service is busy. Wait a moment and try again.";
            case SpeechRecognizer.ERROR_SERVER: return "Android speech service failed. Restart Speech Services by Google and try again.";
            case SpeechRecognizer.ERROR_SPEECH_TIMEOUT: return "I didn't hear anything. Tap Start Talking and speak after the microphone activates.";
            default: return "Android speech recognition failed (error " + error + ").";
        }}
    }}

    @Override
    protected void handleOnDestroy() {{
        cleanup();
        super.handleOnDestroy();
    }}
}}
''')

if "registerPlugin(JarvisVoicePlugin.class)" not in source:
    if "registerPlugin(JarvisAppsPlugin.class)" in source:
        source = source.replace("registerPlugin(JarvisAppsPlugin.class);", "registerPlugin(JarvisAppsPlugin.class);\n        registerPlugin(JarvisVoicePlugin.class);")
    main.write_text(source)
print("Added dedicated Android SpeechRecognizer bridge with explicit lifecycle and error handling.")
