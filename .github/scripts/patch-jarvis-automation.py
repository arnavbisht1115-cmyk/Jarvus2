import re, sys
from pathlib import Path
root = Path(sys.argv[1]); android = root/'android'
main = next(android.glob('app/src/main/java/**/MainActivity.java'), None)
if main is None: raise SystemExit('MainActivity.java not found')
src = main.read_text(); match = re.search(r'package\s+([\w.]+);', src)
if not match: raise SystemExit('Cannot determine package')
pkg = match.group(1); base = android/'app/src/main/java'/Path(*pkg.split('.')); base.mkdir(parents=True, exist_ok=True)

access = r'''package __PACKAGE__;
import android.accessibilityservice.AccessibilityService;
import android.view.accessibility.AccessibilityEvent;
import android.view.accessibility.AccessibilityNodeInfo;
import android.os.Bundle;
import java.util.*;

public class JarvisAccessibilityService extends AccessibilityService {
    public static volatile JarvisAccessibilityService instance;
    @Override protected void onServiceConnected() { super.onServiceConnected(); instance=this; }
    @Override public void onAccessibilityEvent(AccessibilityEvent event) { }
    @Override public void onInterrupt() { }
    @Override public void onDestroy() { if(instance==this) instance=null; super.onDestroy(); }
    public String readVisibleScreen() {
        AccessibilityNodeInfo root=getRootInActiveWindow(); if(root==null) return "No readable screen is currently available.";
        StringBuilder out=new StringBuilder(); collect(root,out,0); root.recycle();
        String value=out.toString().trim(); return value.isEmpty()?"No readable text found on this screen.":value.substring(0,Math.min(6000,value.length()));
    }
    private void collect(AccessibilityNodeInfo node,StringBuilder out,int depth) {
        if(node==null||depth>40||out.length()>6000) return;
        CharSequence t=node.getText(), d=node.getContentDescription();
        if(t!=null&&!t.toString().trim().isEmpty()) out.append(t).append(". ");
        else if(d!=null&&!d.toString().trim().isEmpty()) out.append(d).append(". ");
        for(int i=0;i<node.getChildCount();i++){ AccessibilityNodeInfo c=node.getChild(i); if(c!=null) collect(c,out,depth+1); }
    }
    public boolean clickText(String target) { AccessibilityNodeInfo root=getRootInActiveWindow(); if(root==null)return false; boolean ok=findAndClick(root,target.toLowerCase(Locale.ROOT),0); root.recycle(); return ok; }
    private boolean findAndClick(AccessibilityNodeInfo node,String target,int depth) {
        if(node==null||depth>40)return false;
        CharSequence t=node.getText(), d=node.getContentDescription();
        String value=(t==null?"":t.toString())+" "+(d==null?"":d.toString());
        if(value.toLowerCase(Locale.ROOT).contains(target) && node.isEnabled() && node.isClickable()) return node.performAction(AccessibilityNodeInfo.ACTION_CLICK);
        for(int i=0;i<node.getChildCount();i++){ AccessibilityNodeInfo c=node.getChild(i); if(c!=null&&findAndClick(c,target,depth+1))return true; }
        return false;
    }
    public boolean global(String name) {
        if("back".equals(name)) return performGlobalAction(GLOBAL_ACTION_BACK);
        if("home".equals(name)) return performGlobalAction(GLOBAL_ACTION_HOME);
        if("recents".equals(name)) return performGlobalAction(GLOBAL_ACTION_RECENTS);
        if("notifications".equals(name)) return performGlobalAction(GLOBAL_ACTION_NOTIFICATIONS);
        return false;
    }
}
'''.replace('__PACKAGE__',pkg)
(base/'JarvisAccessibilityService.java').write_text(access)

notif = r'''package __PACKAGE__;
import android.service.notification.NotificationListenerService;
import android.service.notification.StatusBarNotification;
import android.os.Bundle;
import android.content.SharedPreferences;
import org.json.JSONArray; import org.json.JSONObject;

public class JarvisNotificationListenerService extends NotificationListenerService {
    @Override public void onNotificationPosted(StatusBarNotification sbn) {
        try {
            Bundle e=sbn.getNotification().extras;
            String title=String.valueOf(e.getCharSequence("android.title", ""));
            CharSequence body=e.getCharSequence("android.text");
            if(body==null) body=e.getCharSequence("android.bigText");
            JSONObject item=new JSONObject(); item.put("app",sbn.getPackageName()); item.put("title",title); item.put("text",body==null?"":body.toString()); item.put("time",sbn.getPostTime());
            SharedPreferences p=getSharedPreferences("jarvis_notifications",MODE_PRIVATE);
            JSONArray old=new JSONArray(p.getString("items","[]")); JSONArray next=new JSONArray(); next.put(item);
            for(int i=0;i<old.length()&&i<39;i++) next.put(old.get(i));
            p.edit().putString("items",next.toString()).apply();
        } catch(Exception ignored) { }
    }
}
'''.replace('__PACKAGE__',pkg)
(base/'JarvisNotificationListenerService.java').write_text(notif)

auto = r'''package __PACKAGE__;
import android.content.*; import android.provider.Settings; import android.net.Uri;
import android.view.accessibility.AccessibilityNodeInfo;
import com.getcapacitor.*; import com.getcapacitor.annotation.CapacitorPlugin;
import org.json.JSONArray; import org.json.JSONObject;

@CapacitorPlugin(name="JarvisAutomation")
public class JarvisAutomationPlugin extends Plugin {
    @PluginMethod public void readNotifications(PluginCall call) {
        try {
            String enabled=android.provider.Settings.Secure.getString(getContext().getContentResolver(),"enabled_notification_listeners");
            if(enabled==null||!enabled.contains(getContext().getPackageName())) { call.reject("Notification access is not enabled. Open Notification access settings and enable J.A.R.V.I.S."); return; }
            JSONArray list=new JSONArray(getContext().getSharedPreferences("jarvis_notifications",Context.MODE_PRIVATE).getString("items","[]"));
            JSArray out=new JSArray(); for(int i=0;i<list.length();i++){ JSONObject x=list.getJSONObject(i); JSObject o=new JSObject(); o.put("app",x.optString("app")); o.put("title",x.optString("title")); o.put("text",x.optString("text")); o.put("time",x.optLong("time")); out.put(o); }
            JSObject result=new JSObject(); result.put("notifications",out); call.resolve(result);
        } catch(Exception e){call.reject("Could not read notifications: "+e.getMessage());}
    }
    @PluginMethod public void readScreen(PluginCall call) { JarvisAccessibilityService s=JarvisAccessibilityService.instance; if(s==null){call.reject("Accessibility service is not enabled. Enable J.A.R.V.I.S in Android Accessibility settings.");return;} JSObject o=new JSObject(); o.put("text",s.readVisibleScreen()); call.resolve(o); }
    @PluginMethod public void tapText(PluginCall call) { JarvisAccessibilityService s=JarvisAccessibilityService.instance; if(s==null){call.reject("Accessibility service is not enabled. Enable J.A.R.V.I.S in Android Accessibility settings.");return;} String target=call.getString("text",""); if(target.trim().isEmpty()){call.reject("Provide the visible text to tap.");return;} if(s.clickText(target)){call.resolve();}else call.reject("I could not find a clickable item matching: "+target); }
    @PluginMethod public void globalAction(PluginCall call) { JarvisAccessibilityService s=JarvisAccessibilityService.instance; if(s==null){call.reject("Accessibility service is not enabled. Enable J.A.R.V.I.S in Android Accessibility settings.");return;} if(s.global(call.getString("action","")))call.resolve();else call.reject("Android could not perform that screen action."); }
    @PluginMethod public void openNotificationSettings(PluginCall call) { try{getActivity().startActivity(new Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS));call.resolve();}catch(Exception e){call.reject(e.getMessage());} }
    @PluginMethod public void openAccessibilitySettings(PluginCall call) { try{getActivity().startActivity(new Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS));call.resolve();}catch(Exception e){call.reject(e.getMessage());} }
}
'''.replace('__PACKAGE__',pkg)
(base/'JarvisAutomationPlugin.java').write_text(auto)
if 'registerPlugin(JarvisAutomationPlugin.class)' not in src:
    src=src.replace('registerPlugin(JarvisActionsPlugin.class);','registerPlugin(JarvisActionsPlugin.class);\n        registerPlugin(JarvisAutomationPlugin.class);',1); main.write_text(src)

res=android/'app/src/main/res'; (res/'xml').mkdir(parents=True,exist_ok=True); (res/'values').mkdir(parents=True,exist_ok=True)
(res/'xml/jarvis_accessibility_config.xml').write_text('''<?xml version="1.0" encoding="utf-8"?>\n<accessibility-service xmlns:android="http://schemas.android.com/apk/res/android" android:accessibilityEventTypes="typeWindowStateChanged|typeWindowContentChanged" android:accessibilityFeedbackType="feedbackGeneric" android:canRetrieveWindowContent="true" android:notificationTimeout="100" android:description="@string/jarvis_accessibility_description" />\n''')
strings=res/'values/strings.xml'
if strings.exists():
    ss=strings.read_text()
    if 'jarvis_accessibility_description' not in ss: ss=ss.replace('</resources>','    <string name="jarvis_accessibility_description">Allow J.A.R.V.I.S to read visible screen text and perform user-requested taps.</string>\n</resources>'); strings.write_text(ss)
else: strings.write_text('''<?xml version="1.0" encoding="utf-8"?>\n<resources><string name="jarvis_accessibility_description">Allow J.A.R.V.I.S to read visible screen text and perform user-requested taps.</string></resources>\n''')
manifest=android/'app/src/main/AndroidManifest.xml'; ms=manifest.read_text()
if 'JarvisAccessibilityService' not in ms:
    ms=ms.replace('</application>','''    <service android:name=".JarvisAccessibilityService" android:permission="android.permission.BIND_ACCESSIBILITY_SERVICE" android:exported="true"><intent-filter><action android:name="android.accessibilityservice.AccessibilityService" /></intent-filter><meta-data android:name="android.accessibilityservice" android:resource="@xml/jarvis_accessibility_config" /></service>\n    <service android:name=".JarvisNotificationListenerService" android:label="J.A.R.V.I.S notification access" android:permission="android.permission.BIND_NOTIFICATION_LISTENER_SERVICE" android:exported="true"><intent-filter><action android:name="android.service.notification.NotificationListenerService" /></intent-filter></service>\n    </application>''')
manifest.write_text(ms)

app=root/'src/App.tsx'
if not app.exists(): app=root/'App.tsx'
s=app.read_text()
if 'const JarvisAutomation = registerPlugin' not in s:
    s=s.replace('const JarvisActions = registerPlugin<JarvisActionsPlugin>("JarvisActions");','const JarvisActions = registerPlugin<JarvisActionsPlugin>("JarvisActions");\ntype JarvisAutomationPlugin = { readNotifications(): Promise<{notifications?: any[]}>; readScreen(): Promise<{text?: string}>; tapText(options:{text:string}): Promise<void>; globalAction(options:{action:string}): Promise<void>; openNotificationSettings(): Promise<void>; openAccessibilitySettings(): Promise<void> };\nconst JarvisAutomation = registerPlugin<JarvisAutomationPlugin>("JarvisAutomation");',1)
marker='async function runAppCommand(prompt: string): Promise<string | null> {'
if 'JarvisAutomation.readNotifications()' not in s:
    s=s.replace(marker,marker+'''\n  if (/^(?:read|check) (?:my )?notifications$/i.test(prompt.trim())) {\n    if (!Capacitor.isNativePlatform()) return "Notification reading is available in the installed Android app.";\n    const result=await JarvisAutomation.readNotifications(); const items=result.notifications||[];\n    return items.length ? "Recent notifications:\\n"+items.slice(0,12).map((x:any)=>`${x.app}: ${x.title||""} ${x.text||""}`).join("\\n") : "No recent notifications are available. Enable Notification access for J.A.R.V.I.S in Android Settings.";\n  }\n  if (/^(?:read|describe) (?:this )?screen$/i.test(prompt.trim())) { if(!Capacitor.isNativePlatform())return "Screen reading is available in the Android app."; const x=await JarvisAutomation.readScreen(); return x.text||"No readable screen text."; }\n  let screenTap=prompt.trim().match(/^(?:tap|click|press) (.+)$/i);\n  if(screenTap){ if(!Capacitor.isNativePlatform())return "Screen control is available in the Android app."; await JarvisAutomation.tapText({text:screenTap[1]}); return "Tapped the visible item labelled "+screenTap[1]+"."; }\n  if (/^(?:go )?back$/i.test(prompt.trim())) { if(!Capacitor.isNativePlatform())return "Screen navigation is available in the Android app."; await JarvisAutomation.globalAction({action:"back"}); return "Going back."; }\n  if (/^(?:go )?home(?: screen)?$/i.test(prompt.trim())) { if(!Capacitor.isNativePlatform())return "Screen navigation is available in the Android app."; await JarvisAutomation.globalAction({action:"home"}); return "Returning to the home screen."; }\n  if (/^(?:show )?recent apps$/i.test(prompt.trim())) { if(!Capacitor.isNativePlatform())return "Screen navigation is available in the Android app."; await JarvisAutomation.globalAction({action:"recents"}); return "Showing recent apps."; }\n  if (/^(?:open )?notification access settings$/i.test(prompt.trim())) { await JarvisAutomation.openNotificationSettings(); return "Opening Notification access settings. Enable J.A.R.V.I.S to allow notification reading."; }\n  if (/^(?:open )?accessibility settings$/i.test(prompt.trim())) { await JarvisAutomation.openAccessibilitySettings(); return "Opening Accessibility settings. Enable J.A.R.V.I.S to allow approved screen reading and taps."; }\n''',1)
app.write_text(s)
print('Added optional notification reading and user-approved accessibility screen actions.')