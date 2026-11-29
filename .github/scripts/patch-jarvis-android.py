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
print("Added native JARVIS app launcher plugin.")
