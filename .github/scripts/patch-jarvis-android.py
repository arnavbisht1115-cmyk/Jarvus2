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


if "<action android:name="android.speech.RecognitionService"/>" not in ms:
    ms = ms.replace("</queries>", """        <intent>
            <action android:name="android.speech.RecognitionService"/>
        </intent>
    </queries>""")
    manifest.write_text(ms)


voice = base / "JarvisVoicePlugin.java"
voice.write_text(f'''package {package};
import android.app.Activity;
import android.content.Intent;
import android.speech.RecognizerIntent;
import androidx.activity.result.ActivityResult;
import com.getcapacitor.JSArray;
import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.ActivityCallback;
import com.getcapacitor.annotation.CapacitorPlugin;
import java.util.ArrayList;
import java.util.Locale;

@CapacitorPlugin(name = "JarvisVoice")
public class JarvisVoicePlugin extends Plugin {{
    @PluginMethod
    public void listen(PluginCall call) {{
        String language = call.getString("language", "en-IN");
        Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, language);
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_PREFERENCE, language);
        intent.putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1);
        intent.putExtra(RecognizerIntent.EXTRA_PROMPT, "Speak to J.A.R.V.I.S.");
        try {{
            startActivityForResult(call, intent, "handleSpeechResult");
        }} catch (Exception e) {{
            call.reject("Android speech recognition is unavailable: " + e.getMessage());
        }}
    }}

    @ActivityCallback
    private void handleSpeechResult(PluginCall call, ActivityResult result) {{
        if (call == null) return;
        if (result.getResultCode() != Activity.RESULT_OK || result.getData() == null) {{
            call.reject("Voice input was cancelled or no speech was recognised.");
            return;
        }}
        ArrayList<String> matches = result.getData().getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS);
        if (matches == null || matches.isEmpty()) {{
            call.reject("No speech was recognised. Please try again.");
            return;
        }}
        JSArray values = new JSArray();
        values.put(matches.get(0));
        JSObject response = new JSObject();
        response.put("matches", values);
        call.resolve(response);
    }}
}}
''')

if "registerPlugin(JarvisVoicePlugin.class)" not in source:
    if "registerPlugin(JarvisAppsPlugin.class)" in source:
        source = source.replace("registerPlugin(JarvisAppsPlugin.class);", "registerPlugin(JarvisAppsPlugin.class);\n        registerPlugin(JarvisVoicePlugin.class);")
    main.write_text(source)
print("Added native JARVIS app launcher plugin.")
