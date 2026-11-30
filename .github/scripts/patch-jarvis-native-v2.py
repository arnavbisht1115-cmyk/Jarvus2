import re,sys
from pathlib import Path
root=Path(sys.argv[1]); android=root/'android'
main=next(android.glob('app/src/main/java/**/MainActivity.java'),None)
if not main: raise SystemExit('MainActivity not found')
src=main.read_text(); pkg=re.search(r'package\s+([\w.]+);',src).group(1)
base=android/'app/src/main/java'/Path(*pkg.split('.'))
# Native Android TextToSpeech bridge: WebView speechSynthesis is unreliable on several Android builds.
speech=base/'JarvisSpeechPlugin.java'
speech.write_text(r'''package __PACKAGE__;
import android.speech.tts.TextToSpeech; import android.speech.tts.UtteranceProgressListener; import java.util.Locale; import java.util.UUID;
import com.getcapacitor.*; import com.getcapacitor.annotation.CapacitorPlugin;
@CapacitorPlugin(name="JarvisSpeech")
public class JarvisSpeechPlugin extends Plugin {
 private TextToSpeech engine; private PluginCall pending; private String pendingText="", pendingLanguage="en-US"; private boolean ready=false;
 @PluginMethod public synchronized void speak(PluginCall call){ pending=call; pendingText=call.getString("text",""); pendingLanguage=call.getString("language","en-US"); if(pendingText.trim().isEmpty()){call.reject("There is no text to speak.");pending=null;return;} if(engine==null){engine=new TextToSpeech(getContext(),status->{synchronized(JarvisSpeechPlugin.this){if(status==TextToSpeech.SUCCESS){ready=true;configure();speakPending();}else rejectPending("Android TextToSpeech could not initialise. Enable a speech engine in Android Settings.");}});}else if(ready)speakPending(); }
 private void configure(){if(engine==null)return;String lang=pendingLanguage.toLowerCase(Locale.ROOT);Locale locale=lang.startsWith("hi")?new Locale("hi","IN"):lang.startsWith("en-gb")?Locale.UK:lang.startsWith("en-us")?Locale.US:new Locale("en","IN");int result=engine.setLanguage(locale);if(result==TextToSpeech.LANG_MISSING_DATA||result==TextToSpeech.LANG_NOT_SUPPORTED)engine.setLanguage(Locale.US);engine.setSpeechRate(1f);engine.setPitch(1f);engine.setOnUtteranceProgressListener(new UtteranceProgressListener(){public void onStart(String id){}public void onDone(String id){PluginCall p;synchronized(JarvisSpeechPlugin.this){p=pending;pending=null;}if(p!=null)p.resolve();}public void onError(String id){rejectPending("Android speech output failed.");}});}
 private synchronized void speakPending(){if(!ready||engine==null||pending==null)return;String id=UUID.randomUUID().toString();if(engine.speak(pendingText,TextToSpeech.QUEUE_FLUSH,null,id)==TextToSpeech.ERROR)rejectPending("Android TextToSpeech rejected the utterance.");}
 private synchronized void rejectPending(String message){PluginCall p=pending;pending=null;if(p!=null)p.reject(message);}
 @PluginMethod public synchronized void stop(PluginCall call){if(engine!=null)engine.stop();rejectPending("Speech stopped.");call.resolve();}
 @Override protected synchronized void handleOnDestroy(){if(engine!=null){engine.stop();engine.shutdown();engine=null;}super.handleOnDestroy();}
}
'''.replace('__PACKAGE__',pkg))
if 'registerPlugin(JarvisSpeechPlugin.class)' not in src:
    # Add after the last plugin registration in onCreate.
    pos=src.find('super.onCreate(savedInstanceState);')
    if pos>=0: src=src[:pos]+'registerPlugin(JarvisSpeechPlugin.class);\n        '+src[pos:]
    else: src=src.replace('public class MainActivity extends BridgeActivity {','public class MainActivity extends BridgeActivity {\n    @Override public void onCreate(android.os.Bundle savedInstanceState) { registerPlugin(JarvisSpeechPlugin.class); super.onCreate(savedInstanceState); }')
    main.write_text(src)
# Add open_url intent action to the existing native action plugin.
actions=next(android.glob('app/src/main/java/**/JarvisActionsPlugin.java'),None)
if actions:
    a=actions.read_text()
    if 'case "open_url"' not in a:
        anchor='case "maps": intent = new Intent(Intent.ACTION_VIEW, Uri.parse("geo:0,0?q=" + Uri.encode(call.getString("query", "")))); break;'
        if anchor not in a: raise SystemExit('Maps action anchor not found')
        a=a.replace(anchor,'case "open_url": { String target=call.getString("url", ""); if(target.isEmpty()){call.reject("A destination URL is required.");return;} intent=new Intent(Intent.ACTION_VIEW,Uri.parse(target)); break; }\n                '+anchor)
        actions.write_text(a)
# Add scroll action to AccessibilityService and its Capacitor bridge.
service=next(android.glob('app/src/main/java/**/JarvisAccessibilityService.java'),None)
plugin=next(android.glob('app/src/main/java/**/JarvisAutomationPlugin.java'),None)
if service and plugin:
    x=service.read_text()
    if 'public boolean scroll(String direction)' not in x:
        anchor='    public boolean global(String name) {'
        methods='''    public boolean scroll(String direction) { AccessibilityNodeInfo root=getRootInActiveWindow(); if(root==null)return false; boolean ok=scrollNode(root,"down".equals(direction),0); root.recycle(); return ok; }
    private boolean scrollNode(AccessibilityNodeInfo node,boolean down,int depth){ if(node==null||depth>40)return false; if(node.isScrollable()){ int action=down?AccessibilityNodeInfo.ACTION_SCROLL_FORWARD:AccessibilityNodeInfo.ACTION_SCROLL_BACKWARD; if(node.performAction(action))return true; } for(int i=0;i<node.getChildCount();i++){AccessibilityNodeInfo c=node.getChild(i);if(c!=null&&scrollNode(c,down,depth+1))return true;} return false; }
'''
        x=x.replace(anchor,methods+anchor); service.write_text(x)
    x=plugin.read_text()
    if 'public void scroll(PluginCall call)' not in x:
        anchor='    @PluginMethod public void globalAction(PluginCall call)'
        method='    @PluginMethod public void scroll(PluginCall call) { JarvisAccessibilityService s=JarvisAccessibilityService.instance; if(s==null){call.reject("Accessibility service is not enabled. Enable J.A.R.V.I.S in Android Accessibility settings.");return;} if(s.scroll(call.getString("direction","down")))call.resolve();else call.reject("No scrollable area was found on this screen."); }\n'
        x=x.replace(anchor,method+anchor); plugin.write_text(x)
# Add bridge declaration in the React app and prefer Android TextToSpeech.
app=root/'src/App.tsx'
if not app.exists(): app=root/'App.tsx'
s=app.read_text()
if 'const JarvisSpeech = registerPlugin' not in s:
    s=s.replace('const JarvisAutomation = registerPlugin<JarvisAutomationPlugin>("JarvisAutomation");','const JarvisAutomation = registerPlugin<JarvisAutomationPlugin>("JarvisAutomation");\ntype JarvisSpeechPlugin = { speak(options:{text:string;language:string}):Promise<void>; stop():Promise<void> };\nconst JarvisSpeech = registerPlugin<JarvisSpeechPlugin>("JarvisSpeech");',1)
s=s.replace('openAccessibilitySettings(): Promise<void> };','openAccessibilitySettings(): Promise<void>; scroll(options:{direction:string}):Promise<void> };')
# Native TTS bridge is used by the existing speak function injected by phase1 patch.
s=s.replace('(window as any).Capacitor?.Plugins?.JarvisSpeech?.speak({ text, language }).catch(() => {}); return;','JarvisSpeech.speak({ text, language }).catch((e:any) => setNotice(e?.message || "Android speech output failed.")); return;')
app.write_text(s)
print('Installed Android TextToSpeech, URL deep links, and Accessibility scrolling.')