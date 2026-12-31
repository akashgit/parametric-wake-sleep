#!/bin/bash
# Push docs/paper/main.tex into the open Overleaf project tab in the user's own Chrome (not the automation Chrome).
# Needs Chrome > View > Developer > "Allow JavaScript from Apple Events". Usage: scripts/overleaf_sync.sh [check]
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
  const view = "(()=>{const el=document.querySelector('.cm-content'); return el&&el.cmView&&el.cmView.view;})()";
  if (mode === "check") return tab.execute({javascript: "(()=>{const v=" + view + "; return v? 'len '+v.state.doc.length : 'no editor';})()"});
  const text = $.NSString.stringWithContentsOfFileEncodingError(tex, $.NSUTF8StringEncoding, null).js;
  const js = "(()=>{const v=" + view + "; if(!v) return 'no editor'; const t=" + JSON.stringify(text) +
             "; v.dispatch({changes:{from:0,to:v.state.doc.length,insert:t}}); return 'ok len '+v.state.doc.length+' (local '+t.length+')';})()";
  return tab.execute({javascript: js});
}
EOF
