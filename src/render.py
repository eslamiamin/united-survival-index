from pathlib import Path
import json
from datetime import datetime, timezone
ROOT=Path(__file__).resolve().parents[1]
def render(out,date,played):
    p=ROOT/'docs/history.json'
    history=json.loads(p.read_text()) if p.exists() else []
    row=dict(date=date,played=played,risk=out['True']['risk'])
    history=[x for x in history if x['date']!=date or x['played']!=played]+[row]
    history.sort(key=lambda x:(x['date'],x['played']))
    p.write_text(json.dumps(history,indent=2))
    html=(ROOT/'src/template.html').read_text().replace('__DATA__',json.dumps(out,allow_nan=False).replace('<','\\u003c')).replace('__DATE__',date).replace('__HISTORY__',json.dumps(history,allow_nan=False).replace('<','\\u003c')).replace('__GENERATED__',datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC'))
    html=html.replace('<tr><td>'+date+' · V1.1</td><td id="archive"></td></tr>', ''.join('<tr><td>'+x['date']+' · '+str(x['played'])+' matches</td><td>'+format(x['risk'],'.1%')+'</td></tr>' for x in history))
    html=html.replace("put('archive',pct(d.risk));",'')
    (ROOT/'docs/index.html').write_text(html)
    (ROOT/'docs/data.json').write_text(json.dumps(out,indent=2,allow_nan=False))
