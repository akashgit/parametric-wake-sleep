#!/bin/bash
# Push docs/paper/main.tex into the open Overleaf project tab in the user's own Chrome (not the automation Chrome).
# Needs Chrome > View > Developer > "Allow JavaScript from Apple Events". Usage: scripts/overleaf_sync.sh [push|check|outline|tail]
PROJ=6b36cf35323f9be3db28c882
TEX=~/frontier-math/wake-sleep/docs/paper/main.tex
PID=$(ps -eo pid,args | grep "Google Chrome.app/Contents/MacOS/Google Chrome" | grep -v -e grep -e disable-field-trial-config | awk 'NR==1{print $1}')
[ -z "$PID" ] && { echo "user Chrome not found"; exit 1; }
MODE=${1:-push}
osascript -l JavaScript - "$PID" "$PROJ" "$TEX" "$MODE" <<'EOF'
function run(argv) {
  ObjC.import('Foundation');
  const [pid, proj, tex, mode] = argv;
  const c = Application(parseInt(pid)); let tab = null;
  c.windows().forEach(w => w.tabs().forEach(t => { if (t.url().includes(proj)) tab = t; }));
  if (!tab) return "project tab not open: https://www.overleaf.com/project/" + proj;
  if (mode === "check") return tab.execute({javascript: "(()=>{const e=document.querySelector('.cm-content'); return e? 'editor ok; top: '+e.innerText.slice(0,40) : 'no editor';})()"});
  if (mode === "outline") return tab.execute({javascript: "(()=>Array.from(document.querySelectorAll('[role=treeitem]')).map(e=>e.innerText.split('\\n')[0]).filter(t=>t.length>2).join(' | '))()"});
  if (mode === "tail") return tab.execute({javascript: "(()=>{const sc=document.querySelector('.cm-scroller'); sc.scrollTop=sc.scrollHeight; return 'ok';})()"}) + " | " +
      tab.execute({javascript: "(()=>{const e=document.querySelector('.cm-content'); const t=e.innerText; return t.slice(-80);})()"});
  const text = $.NSString.stringWithContentsOfFileEncodingError(tex, $.NSUTF8StringEncoding, null).js;
  // CodeMirror 6 does not expose its view here: select all with Mod-a, then paste through a synthetic clipboard event
  const js = "(()=>{const el=document.querySelector('.cm-content'); if(!el) return 'no editor'; el.focus();" +
             "el.dispatchEvent(new KeyboardEvent('keydown',{key:'a',code:'KeyA',keyCode:65,metaKey:true,bubbles:true,cancelable:true}));" +
             "const dt=new DataTransfer(); dt.setData('text/plain'," + JSON.stringify(text) + ");" +
             "const ok=!el.dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,cancelable:true}));" +
             "return 'pasted '+ok+'; top: '+el.innerText.slice(0,40);})()";
  return tab.execute({javascript: js});
}
EOF
