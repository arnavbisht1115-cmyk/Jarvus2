import re, sys
from pathlib import Path
root = Path(sys.argv[1])
android = root / 'android'
main = next(android.glob('app/src/main/java/**/MainActivity.java'), None)
if main is None: raise SystemExit('MainActivity.java not found')
source = main.read_text()
m = re.search(r'package\s+([\w.]+);', source)
if not m: raise SystemExit('Cannot determine Android package')
pkg = m.group(1)
base = android / 'app/src/main/java' / Path(*pkg.split('.'))
base.mkdir(parents=True, exist_ok=True)
java = r'''package __PACKAGE__;
import android.content.*;
import android.media.AudioManager;
import android.net.Uri;
import android.provider.AlarmClock;
import android.provider.CalendarContract;
import android.provider.Settings;
import android.os.Build;
import com.getcapacitor.*;
import com.getcapacitor.annotation.CapacitorPlugin;

@CapacitorPlugin(name = "JarvisActions")
public class JarvisActionsPlugin extends Plugin {
    @PluginMethod public void perform(PluginCall call) {
        String action = call.getString("action", "");
        try {
            Intent intent = null;
            switch (action) {
                case "dial": {
                    String number = call.getString("number", "").replaceAll("[^0-9+*#]", "");
                    if (number.isEmpty()) { call.reject("A phone number is required."); return; }
                    intent = new Intent(Intent.ACTION_DIAL, Uri.parse("tel:" + number)); break;
                }
                case "alarm": {
                    int hour = call.getInt("hour", 7), minute = call.getInt("minute", 0);
                    intent = new Intent(AlarmClock.ACTION_SET_ALARM);
                    intent.putExtra(AlarmClock.EXTRA_HOUR, hour); intent.putExtra(AlarmClock.EXTRA_MINUTES, minute);
                    intent.putExtra(AlarmClock.EXTRA_MESSAGE, call.getString("label", "J.A.R.V.I.S reminder"));
                    intent.putExtra(AlarmClock.EXTRA_SKIP_UI, false); break;
                }
                case "timer": {
                    int seconds = Math.max(1, Math.min(86400, call.getInt("seconds", 60)));
                    intent = new Intent(AlarmClock.ACTION_SET_TIMER);
                    intent.putExtra(AlarmClock.EXTRA_LENGTH, seconds); intent.putExtra(AlarmClock.EXTRA_MESSAGE, call.getString("label", "J.A.R.V.I.S timer"));
                    intent.putExtra(AlarmClock.EXTRA_SKIP_UI, false); break;
                }
                case "search": {
                    intent = new Intent(Intent.ACTION_WEB_SEARCH); intent.putExtra("query", call.getString("query", "")); break;
                }
                case "sms": {
                    String number = call.getString("number", "").replaceAll("[^0-9+*#]", "");
                    intent = new Intent(Intent.ACTION_SENDTO, Uri.parse("smsto:" + number)); intent.putExtra("sms_body", call.getString("message", "")); break;
                }
                case "whatsapp": {
                    String number = call.getString("number", "").replaceAll("[^0-9]", "");
                    if (number.isEmpty()) { call.reject("Use a phone number with country code for WhatsApp."); return; }
                    intent = new Intent(Intent.ACTION_VIEW, Uri.parse("https://wa.me/" + number + "?text=" + Uri.encode(call.getString("message", "")))); break;
                }
                case "wifi": intent = new Intent(Settings.ACTION_WIFI_SETTINGS); break;
                case "bluetooth": intent = new Intent(Settings.ACTION_BLUETOOTH_SETTINGS); break;
                case "location": intent = new Intent(Settings.ACTION_LOCATION_SOURCE_SETTINGS); break;
                case "accessibility": intent = new Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS); break;
                case "notification_access": intent = new Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS); break;
                case "brightness": {
                    int value = Math.max(1, Math.min(255, call.getInt("value", 128)));
                    if (Build.VERSION.SDK_INT >= 23 && !Settings.System.canWrite(getContext())) {
                        intent = new Intent(Settings.ACTION_MANAGE_WRITE_SETTINGS, Uri.parse("package:" + getContext().getPackageName()));
                    } else { Settings.System.putInt(getContext().getContentResolver(), Settings.System.SCREEN_BRIGHTNESS, value); call.resolve(); return; }
                    break;
                }
                case "volume": {
                    AudioManager am = (AudioManager)getContext().getSystemService(Context.AUDIO_SERVICE);
                    String mode = call.getString("mode", "up");
                    if ("mute".equals(mode)) am.adjustStreamVolume(AudioManager.STREAM_MUSIC, AudioManager.ADJUST_MUTE, 0);
                    else if ("down".equals(mode)) am.adjustStreamVolume(AudioManager.STREAM_MUSIC, AudioManager.ADJUST_LOWER, 0);
                    else if ("set".equals(mode)) { int max=am.getStreamMaxVolume(AudioManager.STREAM_MUSIC); int pct=Math.max(0,Math.min(100,call.getInt("value",50))); am.setStreamVolume(AudioManager.STREAM_MUSIC, Math.round(max*pct/100f), 0); }
                    else am.adjustStreamVolume(AudioManager.STREAM_MUSIC, AudioManager.ADJUST_RAISE, 0);
                    call.resolve(); return;
                }
                case "calendar": {
                    String title = call.getString("title", "J.A.R.V.I.S event");
                    long begin = call.getLong("begin", System.currentTimeMillis()+3600000L);
                    long end = call.getLong("end", begin+3600000L);
                    intent = new Intent(Intent.ACTION_INSERT).setData(CalendarContract.Events.CONTENT_URI);
                    intent.putExtra(CalendarContract.Events.TITLE, title); intent.putExtra(CalendarContract.EXTRA_EVENT_BEGIN_TIME, begin); intent.putExtra(CalendarContract.EXTRA_EVENT_END_TIME, end); break;
                }
                case "maps": intent = new Intent(Intent.ACTION_VIEW, Uri.parse("geo:0,0?q=" + Uri.encode(call.getString("query", "")))); break;
                default: call.reject("Unsupported phone action: " + action); return;
            }
            if (intent != null) {
                if (intent.resolveActivity(getContext().getPackageManager()) == null) { call.reject("No Android app can handle this action."); return; }
                getActivity().startActivity(intent);
                call.resolve();
            }
        } catch (Exception e) { call.reject("Android action failed: " + e.getMessage()); }
    }
}
'''.replace('__PACKAGE__', pkg)
(base / 'JarvisActionsPlugin.java').write_text(java)
if 'registerPlugin(JarvisActionsPlugin.class)' not in source:
    source = source.replace('registerPlugin(JarvisWakePlugin.class);', 'registerPlugin(JarvisWakePlugin.class);\n        registerPlugin(JarvisActionsPlugin.class);', 1)
    main.write_text(source)
manifest = android / 'app/src/main/AndroidManifest.xml'
ms = manifest.read_text()
for perm in ['android.permission.MODIFY_AUDIO_SETTINGS','android.permission.WRITE_SETTINGS','com.android.alarm.permission.SET_ALARM']:
    if perm not in ms: ms = re.sub(r'(<manifest[^>]*>)', r'\1\n    <uses-permission android:name="'+perm+'"/>', ms, count=1)
manifest.write_text(ms)

app = root / 'src/App.tsx'
if not app.exists(): app = root / 'App.tsx'
s = app.read_text()
if 'const JarvisActions = registerPlugin' not in s:
    s = s.replace('const JarvisWake = registerPlugin<JarvisWakePlugin>("JarvisWake");', 'const JarvisWake = registerPlugin<JarvisWakePlugin>("JarvisWake");\ntype JarvisActionsPlugin = { perform(options: Record<string, any>): Promise<void> };\nconst JarvisActions = registerPlugin<JarvisActionsPlugin>("JarvisActions");', 1)
marker = 'async function runAppCommand(prompt: string): Promise<string | null> {'
if marker not in s: raise SystemExit('runAppCommand not found')
if 'JarvisActions.perform({ action: "alarm"' not in s:
    commands = r'''
  const native = Capacitor.isNativePlatform();
  const action = async (args: Record<string, any>, confirmation: string) => {
    if (!native) return "This phone action is available in the installed Android app.";
    await JarvisActions.perform(args);
    return confirmation;
  };
  let m: RegExpMatchArray | null;
  m = prompt.trim().match(/^(?:please\s+)?(?:call|dial)\s+([+0-9][0-9\s-]{5,})$/i);
  if (m) return action({ action: "dial", number: m[1] }, "Opening the dialer. Review the number and place the call when ready.");
  m = prompt.trim().match(/^(?:set\s+)?(?:an?\s+)?alarm\s+(?:for|at)\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm)?$/i);
  if (m) { let h=Number(m[1]), min=Number(m[2]||0); if (m[3]?.toLowerCase()==="pm" && h<12) h+=12; if (m[3]?.toLowerCase()==="am" && h===12) h=0; if(h<24&&min<60) return action({action:"alarm",hour:h,minute:min,label:"J.A.R.V.I.S alarm"},"Opening your clock app to set the alarm."); }
  m = prompt.trim().match(/^(?:set\s+)?timer\s+(?:for\s+)?(\d+)\s*(seconds?|secs?|minutes?|mins?|hours?|hrs?)$/i);
  if (m) { const unit=m[2].toLowerCase(); const seconds=Number(m[1])*(unit.startsWith("h")?3600:unit.startsWith("m")?60:1); return action({action:"timer",seconds,label:"J.A.R.V.I.S timer"},"Opening your clock app to start the timer."); }
  m = prompt.trim().match(/^(?:search(?:\s+the\s+web)?\s+for|google)\s+(.+)$/i);
  if (m) return action({action:"search",query:m[1]},"Opening a web search for " + m[1] + ".");
  m = prompt.trim().match(/^(?:text|sms)\s+([+0-9][0-9\s-]{5,})\s+(?:saying|that says)\s+(.+)$/i);
  if (m) return action({action:"sms",number:m[1],message:m[2]},"Opening a pre-filled SMS. Review it and tap Send yourself.");
  m = prompt.trim().match(/^(?:send\s+)?whatsapp(?:\s+message)?\s+to\s+([+0-9][0-9\s-]{5,})\s+(?:saying|that says)\s+(.+)$/i);
  if (m) return action({action:"whatsapp",number:m[1],message:m[2]},"Opening WhatsApp with your message. Review it and tap Send yourself.");
  if (/^(?:open\s+)?(?:wi-?fi|internet)\s+settings$/i.test(prompt)) return action({action:"wifi"},"Opening Wi-Fi settings. Android requires you to confirm network changes there.");
  if (/^(?:open\s+)?bluetooth\s+settings$/i.test(prompt)) return action({action:"bluetooth"},"Opening Bluetooth settings.");
  if (/^(?:open\s+)?location\s+settings$/i.test(prompt)) return action({action:"location"},"Opening location settings.");
  if (/^(?:open\s+)?accessibility\s+settings$/i.test(prompt)) return action({action:"accessibility"},"Opening Accessibility settings. Enable J.A.R.V.I.S only if you want approved screen-control features.");
  if (/^(?:open\s+)?notification\s+access\s+settings$/i.test(prompt)) return action({action:"notification_access"},"Opening Notification access settings. You can enable J.A.R.V.I.S there to read notifications aloud.");
  if (/^(?:turn\s+)?volume\s+up$/i.test(prompt)) return action({action:"volume",mode:"up"},"Volume increased.");
  if (/^(?:turn\s+)?volume\s+down$/i.test(prompt)) return action({action:"volume",mode:"down"},"Volume decreased.");
  if (/^(?:mute|mute\s+volume)$/i.test(prompt)) return action({action:"volume",mode:"mute"},"Media volume muted.");
  m = prompt.trim().match(/^set\s+volume\s+to\s+(\d{1,3})\s*%?$/i);
  if (m) return action({action:"volume",mode:"set",value:Number(m[1])},"Media volume updated.");
  m = prompt.trim().match(/^set\s+brightness\s+to\s+(\d{1,3})\s*%?$/i);
  if (m) return action({action:"brightness",value:Math.round(Math.max(1,Math.min(100,Number(m[1])))*255/100)},"If Android opened a permission screen, allow Modify system settings and repeat the brightness command.");
  m = prompt.trim().match(/^(?:navigate|directions|map)\s+(?:to\s+)?(.+)$/i);
  if (m) return action({action:"maps",query:m[1]},"Opening Maps for " + m[1] + ".");
'''
    s = s.replace(marker, marker + commands, 1)
app.write_text(s)
print('Added safe Android intents for calls, alarms, timers, search, messaging, settings, volume, brightness and maps.')