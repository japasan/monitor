from flask import Flask, render_template, request, jsonify, abort
import secrets, threading, time, json, sqlite3, os
app=Flask(__name__); lock=threading.RLock(); rooms={}
DB=os.environ.get('SCENARIO_DB','scenarios.sqlite3')
ALARM_DEFAULTS={'adult': {'hr': (50, 120), 'spo2': (90, 100), 'etco2': (30, 50), 'rr': (8, 25), 'sys': (90, 160), 'dia': (50, 100), 'asys': (90, 160), 'adia': (50, 100), 'map': (60, 110), 'amap': (60, 110)}, 'child': {'hr': (70, 150), 'spo2': (90, 100), 'etco2': (30, 50), 'rr': (12, 35), 'sys': (75, 130), 'dia': (40, 85), 'asys': (75, 130), 'adia': (40, 85), 'map': (50, 100), 'amap': (50, 100)}, 'infant': {'hr': (90, 180), 'spo2': (90, 100), 'etco2': (30, 50), 'rr': (20, 55), 'sys': (65, 110), 'dia': (35, 75), 'asys': (65, 110), 'adia': (35, 75), 'map': (45, 90), 'amap': (45, 90)}, 'neonate': {'hr': (100, 180), 'spo2': (90, 100), 'etco2': (30, 50), 'rr': (25, 65), 'sys': (50, 85), 'dia': (25, 60), 'asys': (50, 85), 'adia': (25, 60), 'map': (35, 70), 'amap': (35, 70)}}
MEDIA=[dict(id="membrana-hialina",label="Membrana hialina",category="neonate",kind="rx",file="rx/membrana-hialina.png"),dict(id="neumotorax",label="Neumotórax",category="all",kind="rx",file=None)]
# Añadir aquí entradas eco con archivos MP4 en static/eco.
def defaults(): return dict(hr=87,spo2=99,etco2=39,rr=13,rhythm='sinus',pleth=True,capno=True,alarm=True,transition=0,sys=120,dia=70,asys=120,adia=70,nibp=True,ibp=False,sound=True,beep=True,artifact='none',profile='adult',pulse=True,thresholds=ALARM_DEFAULTS['adult'])
limits=dict(hr=(0,300),spo2=(0,100),etco2=(0,120),rr=(0,100),transition=(0,60),sys=(0,300),dia=(0,200),asys=(0,300),adia=(0,200))
def clean(data):
 s=defaults()
 for k,(lo,hi) in limits.items(): s[k]=max(lo,min(hi,int(data.get(k,s[k]))))
 for k in ['pleth','capno','alarm','nibp','ibp','sound','beep','pulse']: s[k]=bool(data.get(k,s[k]))
 for k,allowed in dict(rhythm=['sinus','af','svt','vt','vf','asystole','pea','block'],artifact=['none','cpr','motion'],profile=['neonate','infant','child','adult']).items():
  s[k]=data.get(k,s[k]); assert s[k] in allowed
 raw=data.get('thresholds',ALARM_DEFAULTS[s['profile']]); s['thresholds']={}
 for k,pair in ALARM_DEFAULTS[s['profile']].items():
  lo,hi=map(int,raw.get(k,pair)); maximum=limits.get(k,(0,300))[1]
  if not 0<=lo<=hi<=maximum: raise ValueError('Límites de alarma inválidos')
  s['thresholds'][k]=[lo,hi]
 if s['dia']>s['sys'] or s['adia']>s['asys']: raise ValueError('Presión diastólica superior a sistólica')
 return s
def room(code,auth=False):
 r=rooms.get(code)
 if not r: abort(404)
 if auth and not secrets.compare_digest(request.headers.get('X-Control-Key',''),r['key']): abort(403)
 return r
def event(r,label): r['log'].append(dict(time=round(time.time()-r['created'],1),event=label,state=dict(r['state'])))
def apply(r,s,label):
 r.update(state=s,version=r['version']+1,updated=time.time());event(r,label)
def tick(r):
 while r['run'] and r['run']['index']<len(r['run']['steps']):
  run=r['run']; step=run['steps'][run['index']]
  if time.monotonic()-run['start']<step['at']: break
  apply(r,step['state'],'Escenario: '+step['label']);run['index']+=1
 if r['run'] and r['run']['index']==len(r['run']['steps']): event(r,'Fin del escenario');r['run']=None
def worker():
 while True:
  with lock:
   for r in rooms.values(): tick(r)
  time.sleep(.15)
threading.Thread(target=worker,daemon=True).start()
@app.get('/')
def home(): return render_template('home.html')
@app.post('/api/create')
def create():
 with lock:
  code=secrets.token_hex(5);key=secrets.token_urlsafe(24);now=time.time();r=dict(key=key,state=defaults(),version=0,updated=now,created=now,log=[],run=None,display='monitor');rooms[code]=r;event(r,'Inicio de sesión')
 return jsonify(code=code,key=key)
@app.get('/monitor/<code>')
def monitor(code): return render_template('monitor.html',code=code,media=MEDIA)
@app.get('/control/<code>')
def control(code): return render_template('control.html',code=code,media=MEDIA)
@app.get('/api/state/<code>')
def state(code):
 with lock:
  r=room(code);return jsonify(state=r['state'],version=r['version'],updated=r['updated'],display=r['display'])
@app.post('/api/state/<code>')
def update(code):
 with lock:
  r=room(code,True)
  try: s=clean(request.get_json())
  except (ValueError,TypeError,AssertionError): abort(400)
  apply(r,s,'Cambio manual');return jsonify(ok=True,version=r['version'])
@app.post('/api/display/<code>')
def display(code):
 with lock:
  r=room(code,True)
  mode=(request.get_json() or {}).get('mode')
  if mode!='monitor' and not any(m['id']==mode and m['file'] for m in MEDIA): abort(400)
  r['display']=mode
  event(r,'Pantalla: '+mode)
  return jsonify(ok=True,display=mode)
@app.route('/api/instructor/<code>',methods=['GET','POST'])
def instructor(code):
 with lock:
  r=room(code,True)
  if request.method=='POST':
   d=request.get_json(); action=d.get('action')
   if action=='start':
    try:
     steps=[dict(at=float(x['at']),label=str(x['label'])[:120],state=clean(x['state'])) for x in d['steps']];assert steps and len(steps)<=200 and all(0<=x['at']<=14400 for x in steps);steps.sort(key=lambda x:x['at'])
    except (ValueError,TypeError,KeyError,AssertionError): abort(400)
    r['run']=dict(start=time.monotonic(),steps=steps,index=0);event(r,'Inicio del escenario');tick(r)
   elif action=='stop': r['run']=None;event(r,'Escenario detenido')
   elif action=='note': event(r,str(d.get('note',''))[:500])
   else: abort(400)
  return jsonify(log=r['log'],running=r['run'] is not None)
@app.route('/api/library/<code>',methods=['GET','POST','DELETE'])
def library(code):
 with lock:
  room(code,True)
  with sqlite3.connect(DB) as db:
   db.execute('CREATE TABLE IF NOT EXISTS cases (name TEXT PRIMARY KEY, steps TEXT NOT NULL)')
   if request.method=='POST':
    d=request.get_json();name=str(d['name']).strip()[:100];steps=d['steps']
    if not name or not isinstance(steps,list) or len(steps)>200: abort(400)
    db.execute('INSERT OR REPLACE INTO cases VALUES (?,?)',(name,json.dumps(steps)))
   elif request.method=='DELETE': db.execute('DELETE FROM cases WHERE name=?',(request.get_json()['name'],))
   return jsonify([dict(name=n,steps=json.loads(s)) for n,s in db.execute('SELECT name,steps FROM cases ORDER BY name')])
@app.after_request
def headers(r):
 r.headers['Cache-Control']='no-store';r.headers['Referrer-Policy']='no-referrer';return r
if __name__=='__main__': app.run(host='0.0.0.0',port=5000,threaded=True)
