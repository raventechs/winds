import json, sys, pathlib, re
from collections import Counter
from playwright.sync_api import sync_playwright
root = pathlib.Path(__file__).resolve().parent.parent
html = (root/'index.html').read_text()
cfg = json.loads(re.search(r'id="appConfig">\s*(\{.*?\})\s*</script>', html, re.S).group(1))
N = len(cfg['localidades'])
ok=0; mal=0; errs=[]
def check(c,m):
    global ok,mal
    if c: ok+=1
    else: mal+=1; print('  ✗ FALLA:',m)
def horas():
    t=[]; 
    for d in (10,11,12):
        for h in range(24): t.append(f"2026-12-{d}T{h:02d}:00")
    return t
def respuesta(modo):
    T=horas()
    def pico(i,k): # ráfaga horaria: el máximo de cada día cae a la hora (i+k*5)%24
        return [ ((i*11+k*13)%100) + (30 if (h%24)==((i+k*5)%24) else 0) for k in [0] for h in range(0)]
    out=[]
    for i in range(N):
        g=[]
        for idx,t in enumerate(T):
            dia=idx//24; hh=idx%24
            base=(i*3+dia*17)%40
            g.append(base+(60+(i*5+dia*9)%50 if hh==(i+dia*5)%24 else 0))
        out.append({"current":{"time":"2026-12-10T20:00","wind_speed_10m":10+i%20,"wind_gusts_10m":(i*7)%90 if modo=='ok' else 5,"wind_direction_10m":(i*37)%360},
                    "hourly":{"time":T,"wind_gusts_10m":g,"wind_speed_10m":[x*0.5 for x in g],"wind_direction_10m":[(i*37+h)%360 for h in range(len(T))]}})
    return out
estado={'modo':'ok','falla':False,'llamadas':0}
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={'width':390,'height':800}); pg=ctx.new_page()
    pg.clock.install()
    pg.on('pageerror', lambda e: errs.append(str(e)))
    def route(r):
        u=r.request.url
        if u.startswith('http://t.test/'): r.fulfill(body=html, content_type='text/html')
        elif 'api.open-meteo.com' in u:
            estado['llamadas']+=1
            if estado['falla']: r.abort()
            else:
                m=re.search(r'latitude=([^&]*)',u); n=len(m.group(1).split(',')) if m else N
                cuerpo=respuesta(estado['modo']); cuerpo=(cuerpo*(n//N+1))[:n]
                r.fulfill(body=json.dumps(cuerpo), content_type='application/json')
        else: r.fulfill(status=204, body='')
    pg.route('**/*', route)
    pg.goto('http://t.test/'); pg.wait_for_timeout(1500)
    check(N>=60, f'hay {N} localidades (mínimo 60)')
    check(pg.locator('.fila').count()==10, 'la lista muestra exactamente 10 lugares')
    g=pg.evaluate("window.__winds.ordenados().slice(0,10).map(l=>l.g)")
    check(g==sorted(g,reverse=True), 'la lista está ordenada de mayor a menor ráfaga')
    todos=pg.evaluate("window.__winds.ordenados().map(l=>l.g)")
    check(g==sorted(todos,reverse=True)[:10], 'son realmente las 10 ráfagas más fuertes de toda la provincia')
    check(pg.locator('.pin').count()==10 and pg.locator('path.leaflet-interactive').count()==N-10, '10 marcadores numerados y el resto como puntos')
    cols=pg.evaluate("[...document.querySelectorAll('.fila')].map(f=>f.className.replace('fila ',''))")
    esp=pg.evaluate("window.__winds.ordenados().slice(0,10).map(l=>window.__winds.color(l.g))")
    check(cols==esp, 'colores de la lista coinciden con los límites (30/50 de fábrica)')
    check(pg.evaluate("window.__winds.color(29.9)")=='g' and pg.evaluate("window.__winds.color(30)")=='y' and pg.evaluate("window.__winds.color(49.9)")=='y' and pg.evaluate("window.__winds.color(50)")=='r', 'bordes del semáforo: 30 amarillo, 50 rojo')
    # configurar
    pg.click('#btnCfg'); pg.fill('#inY','60'); pg.fill('#inR','80'); pg.click('#btnGuardar'); pg.wait_for_timeout(300)
    check(pg.evaluate("window.__winds.cfg().y==60&&window.__winds.cfg().r==80"), 'guarda los límites nuevos')
    check(pg.evaluate("window.__winds.color(70)")=='y' and pg.evaluate("window.__winds.color(85)")=='r', 'aplica los límites nuevos')
    pg.reload(); pg.wait_for_timeout(1200)
    check(pg.evaluate("window.__winds.cfg().y")==60, 'los límites sobreviven al cerrar y abrir')
    # validación
    pg.click('#btnCfg'); pg.fill('#inY','50'); pg.fill('#inR','40'); pg.click('#btnGuardar'); pg.wait_for_timeout(200)
    check('mayor' in pg.inner_text('#errCampos') and pg.evaluate("window.__winds.cfg().y")==60, 'rojo menor que amarillo se rechaza y no pisa lo guardado')
    pg.click('#btnFabrica'); pg.click('#btnGuardar'); pg.wait_for_timeout(200)
    check(pg.evaluate("window.__winds.cfg().y==30&&window.__winds.cfg().r==50"), 'valores de fábrica')
    # todo verde
    estado['modo']='calma'; pg.click('#btnAct'); pg.wait_for_timeout(800)
    check('0 en rojo' in pg.inner_text('#resumen') and pg.locator('.fila.g').count()==10, 'con viento calmo todo verde')
    # sin conexión: usa último dato
    estado['modo']='ok'; estado['falla']=True; pg.click('#btnAct'); pg.wait_for_timeout(4500)
    check(pg.is_visible('#aviso') and 'último dato' in pg.inner_text('#aviso') and pg.locator('.fila').count()==10, 'sin conexión muestra el último dato guardado con aviso')
    # sin conexión y sin dato guardado
    pg.evaluate("localStorage.removeItem('winds.datos.v1')"); pg.reload(); pg.wait_for_timeout(5000)
    check('No pude traer' in pg.inner_text('#aviso'), 'sin conexión y sin dato: mensaje claro')
    estado['falla']=False; pg.click('#btnAct'); pg.wait_for_timeout(800)
    check(not pg.is_visible('#aviso') and pg.locator('.fila').count()==10, 'al volver la conexión se recupera solo')
    # v1.1: pronóstico a 2 días
    estado['modo']='ok'; pg.click('#btnAct'); pg.wait_for_timeout(600)
    check(pg.locator('#dias button').count()==3 and pg.locator('#dias button:not([disabled])').count()==3, 'selector con Ahora / Mañana / Pasado habilitados')
    check('11' in pg.inner_text('#dias button >> nth=1') and '12' in pg.inner_text('#dias button >> nth=2'), 'los botones muestran el día de la semana y el número')
    esp1=pg.evaluate("(()=>{const T=%s;return 0})()" % '1')
    pg.click('#dias button >> nth=1'); pg.wait_for_timeout(300)
    check(pg.evaluate("window.__winds.dia()")==1 and 'mañana' in pg.inner_text('#titLista'), 'elegir Mañana cambia el título y el día')
    top=pg.evaluate("window.__winds.ordenados().slice(0,10)")
    R=respuesta('ok')
    def maxdia(i,dia):
        v=R[i]['hourly']['wind_gusts_10m'][dia*24:(dia+1)*24]; return max(v)
    esperado=sorted([maxdia(i,1) for i in range(N)],reverse=True)[:10]
    check([round(x['g']) for x in top]==[round(x) for x in esperado], 'mañana: el top 10 es la ráfaga máxima de las 24 h de cada lugar')
    check(all(x['h'] is not None for x in top) and 'h' in pg.inner_text('.fila >> nth=0'), 'mañana: muestra la hora de la ráfaga máxima')
    pg.click('#dias button >> nth=2'); pg.wait_for_timeout(300)
    top2=pg.evaluate("window.__winds.ordenados().slice(0,10)")
    esperado2=sorted([maxdia(i,2) for i in range(N)],reverse=True)[:10]
    check([round(x['g']) for x in top2]==[round(x) for x in esperado2] and 'pasado' in pg.inner_text('#titLista'), 'pasado mañana: top 10 correcto')
    check(pg.locator('.fila').count()==10 and pg.locator('.pin').count()==10, 'el mapa y la lista siguen con 10 marcadores')
    pg.click('#dias button >> nth=0'); pg.wait_for_timeout(300)
    check(pg.evaluate("window.__winds.dia()")==0, 'volver a Ahora')
    # dato guardado de la versión anterior (sin pronóstico): mañana/pasado deshabilitados
    pg.evaluate("(()=>{const d=JSON.parse(localStorage.getItem('winds.datos.v1'));d.lugares.forEach(l=>delete l.f);localStorage.setItem('winds.datos.v1',JSON.stringify(d))})()")
    estado['falla']=True; pg.reload(); pg.wait_for_timeout(5000); estado['falla']=False
    check(pg.locator('#dias button[disabled]').count()==2 and pg.locator('.fila').count()==10, 'dato viejo sin pronóstico: Ahora funciona y los otros días quedan deshabilitados')
    pg.click('#btnAct'); pg.wait_for_timeout(800)
    # vuelta automática del mapa a toda la provincia
    pg.evaluate("window.__winds.mapa.setView([-38.0,-57.5],11,{animate:false})")
    pg.evaluate("document.getElementById('map').dispatchEvent(new Event('pointerdown'))")
    pg.locator('.fila').first.click(); pg.wait_for_timeout(300)
    pg.clock.fast_forward(20000); pg.wait_for_timeout(200)
    check(pg.evaluate("window.__winds.mapa.getZoom()")>8, 'a los 20 s sin tocar el mapa sigue donde estaba')
    pg.evaluate("document.getElementById('map').dispatchEvent(new Event('pointerdown'))")
    pg.clock.fast_forward(20000); pg.wait_for_timeout(200)
    check(pg.evaluate("window.__winds.mapa.getZoom()")>8, 'tocar el mapa reinicia los 30 segundos')
    pg.clock.run_for(15000); pg.wait_for_timeout(2500)
    z=pg.evaluate("window.__winds.mapa.getZoom()")
    contiene=pg.evaluate("(()=>{const m=window.__winds.mapa,b=m.getBounds(),p=window.__winds.prov;return b.contains(p.getNorthWest())&&b.contains(p.getSouthEast())})()")
    check(z<8 and contiene, 'a los 30 s sin tocar vuelve a mostrar toda la provincia')
    check(pg.locator('.leaflet-popup').count()==0, 'al volver se cierra el cartel abierto')
    # v1.5: lugares en el mapa (aeródromos, planeadores, kite, aeromodelismo)
    LU=pg.evaluate("window.__winds.lugares"); cnt=Counter(l['t'] for l in LU)
    check(len(LU)>=60 and set(cnt)=={'aero','vela','kite','modelo'}, 'hay lugares de los 4 tipos (%s)'%dict(cnt))
    check(all(-41.5<l['lat']<-33.0 and -63.6<l['lon']<-56.2 for l in LU), 'todos los lugares caen dentro de la provincia')
    check(len({(l['t'],l['n']) for l in LU})==len(LU) and all(l['n'] for l in LU), 'sin lugares repetidos ni sin nombre')
    check(pg.locator('.lug').count()==0, 'al empezar no hay lugares en el mapa (solo los 10 de viento)')
    pg.locator('#btnCfg').click(); pg.wait_for_timeout(200)
    check(pg.locator('#capasCfg .sw').count()==4 and all(pg.locator('#capasCfg .sw').nth(i).get_attribute('aria-checked')=='false' for i in range(4)), 'Ajustes tiene 4 filtros, todos apagados de entrada')
    ll0=estado['llamadas']
    pg.locator('#capasCfg .sw[data-t=aero]').click(); pg.wait_for_timeout(900)
    check(pg.locator('.lug').count()==cnt['aero'], 'prender aeródromos muestra %d lugares'%cnt['aero'])
    check(estado['llamadas']==ll0+1, 'pide el viento de esos lugares en una sola consulta')
    check(pg.evaluate("document.querySelectorAll('.lug.g,.lug.y,.lug.r').length")==cnt['aero'], 'cada lugar lleva el color del semáforo según su viento')
    pg.locator('#capasCfg .sw[data-t=vela]').click(); pg.wait_for_timeout(900)
    check(pg.locator('.lug').count()==cnt['aero']+cnt['vela'], 'prender planeadores suma los suyos')
    check(json.loads(pg.evaluate("localStorage.getItem('winds.v1')")).get('capas',{}).get('vela')==True, 'el filtro queda guardado')
    pg.locator('#btnCerrar').click(); pg.wait_for_timeout(200)
    pg.evaluate("document.querySelector('.lug').click()"); pg.wait_for_timeout(500)
    tx=pg.inner_text('.leaflet-popup') if pg.locator('.leaflet-popup').count() else ''
    check('km/h' in tx and 'Cómo llegar' in tx, 'al tocar un lugar muestra su viento y "Cómo llegar"')
    check(pg.locator('.leaflet-popup a[href*="google.com/maps"]').count()==1, 'el enlace abre el lugar en Google Maps')
    pg.reload(); pg.wait_for_timeout(2500)
    check(pg.locator('.lug').count()==cnt['aero']+cnt['vela'], 'al reabrir la app siguen prendidos los mismos filtros')
    pg.locator('#btnCfg').click(); pg.wait_for_timeout(200)
    for t_ in ('aero','vela'): pg.locator('#capasCfg .sw[data-t=%s]'%t_).click()
    pg.wait_for_timeout(300); pg.locator('#btnCerrar').click(); pg.wait_for_timeout(200)
    check(pg.locator('.lug').count()==0, 'apagar los filtros saca los lugares del mapa')
    # v1.9: viento animado
    cv=b.new_context(viewport={'width':390,'height':800}); pv=cv.new_page()
    pv.on('pageerror', lambda e: errs.append(str(e)))
    pv.route('**/*', route)
    pv.goto('http://t.test/'); pv.wait_for_timeout(1500)
    check(pv.locator('#btnViento').count()==1 and pv.get_attribute('#btnViento','aria-pressed')=='false', 'hay un botón de viento animado en el mapa, apagado de entrada')
    check(pv.evaluate("window.__winds.viento().corriendo")==False, 'apagado no gasta batería (no hay animación corriendo)')
    pv.click('#btnViento'); pv.wait_for_timeout(1500)
    vi=pv.evaluate("window.__winds.viento()")
    check(vi['on'] and vi['corriendo'] and vi['particulas']>=300 and vi['puntos']>=60, 'al prenderlo corren las partículas (%s)'%vi)
    check(json.loads(pv.evaluate("localStorage.getItem('winds.v1')")).get('viento')==True, 'la elección queda guardada')
    px=pv.evaluate("(()=>{const c=document.getElementById('vientoCv');const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let n=0;for(let i=3;i<d.length;i+=4)if(d[i]>40)n++;return n})()")
    check(px>200, 'se ven partículas dibujadas en el mapa (%d píxeles)'%px)
    cel=pv.evaluate("(()=>{const f=window.__winds.vvCelda(window.__winds.mapa.getSize().x/2,window.__winds.mapa.getSize().y/2);return f?[f.k,Math.abs(f.x)+Math.abs(f.y)>0]:null})()")
    check(cel is not None and cel[0] in 'gyr' and cel[1], 'el campo de viento tiene dirección y color en el centro del mapa')
    pv.click('#dias button[data-k="1"]'); pv.wait_for_timeout(1200)
    check(pv.evaluate("window.__winds.viento().corriendo") and pv.evaluate("window.__winds.viento().puntos")>=60, 'al cambiar a Mañana la animación sigue con los datos de ese día')
    pv.reload(); pv.wait_for_timeout(2000)
    check(pv.evaluate("window.__winds.viento().on && window.__winds.viento().corriendo"), 'al reabrir la app sigue prendido')
    pv.click('#btnViento'); pv.wait_for_timeout(400)
    check(pv.evaluate("window.__winds.viento().corriendo")==False and pv.get_attribute('#btnViento','aria-pressed')=='false', 'al apagarlo se frena la animación')
    cv.close()
    # v1.8.1: no hay cámaras caídas ni filtro vacío
    check(not any(l['t']=='cam' for l in LU), 'no quedan cámaras en la lista (estaban caídas)')
    pg.locator('#btnCfg').click(); pg.wait_for_timeout(200)
    check(pg.locator('#capasCfg .sw[data-t=cam]').count()==0, 'el filtro vacío "Cámaras en vivo" no aparece')
    pg.locator('#btnCerrar').click(); pg.wait_for_timeout(200)
    # v1.6: sonido de viento (generado), arranca con el primer toque
    c2=b.new_context(viewport={'width':390,'height':800}); p2=c2.new_page()
    p2.on('pageerror', lambda e: errs.append(str(e)))
    p2.route('**/*', lambda r: r.fulfill(body=html,content_type='text/html') if r.request.url.startswith('http://t.test/') else r.fulfill(status=204,body=''))
    p2.goto('http://t.test/'); p2.wait_for_timeout(900)
    s0=p2.evaluate("window.__winds.sonido()")
    check(p2.locator('#btnSon').count()==1 and s0['on'] and s0['estado']!='running', 'al abrir lo intenta pero el navegador lo bloquea: espera el primer toque (estado %s)'%s0['estado'])
    check(p2.locator('#avisoSon').is_visible() and 'activar el viento' in p2.inner_text('#avisoSon'), 'si el navegador bloquea el sonido aparece el aviso "Tocá la pantalla para activar el viento"')
    p2.mouse.click(200,420); p2.wait_for_timeout(3500)
    s1=p2.evaluate("window.__winds.sonido()")
    check(s1['estado']=='running' and s1['vol']>0.05, 'con el primer toque en la pantalla arranca el viento (estado %s, volumen %s)'%(s1['estado'],s1['vol']))
    check(p2.locator('#btnSon').inner_text().strip()=='🔊', 'el botón muestra que está sonando')
    check(not p2.locator('#avisoSon').is_visible(), 'con el primer toque el aviso desaparece')
    mu=[]
    for _ in range(5):
        q=p2.evaluate("window.__winds.sonido()"); mu.append((round(q['fuerza'],3),round(q['filtro'])))
        p2.wait_for_timeout(1200)
    check(len(set(mu))>=4, 'el viento cambia todo el tiempo y no repite un patrón corto (%s)'%mu)
    p2.locator('#btnSon').click(); p2.wait_for_timeout(1000)
    s2=p2.evaluate("window.__winds.sonido()")
    check(not s2['on'] and s2['estado']=='suspended' and p2.locator('#btnSon').inner_text().strip()=='🔇', 'el botón silencia y pausa el sonido')
    check(json.loads(p2.evaluate("localStorage.getItem('winds.v1')")).get('sonido')==False, 'la elección de silencio queda guardada')
    p2.reload(); p2.wait_for_timeout(900); p2.mouse.click(200,420); p2.wait_for_timeout(800)
    check(p2.evaluate("window.__winds.sonido()")['estado'] is None, 'si lo silenciaste, al reabrir no arranca solo con el toque')
    p2.locator('#btnSon').click(); p2.wait_for_timeout(1500)
    check(p2.evaluate("window.__winds.sonido()")['estado']=='running', 'al tocar 🔇 vuelve a sonar')
    p2.locator('#btnCfg').click(); p2.wait_for_timeout(200)
    check(p2.locator('#lnkYt[href*="youtube.com"]').count()==1 and p2.locator('#lnkSp[href*="spotify.com"]').count()==1, 'Ajustes tiene los enlaces oficiales para escuchar «Planeador»')
    check('derechos de autor' in p2.inner_text('#ajustes'), 'Ajustes aclara que la canción tiene derechos de autor')
    c2.close()
    # v1.4: planeador en 8 acostado continuo
    check(pg.locator('#vuelo svg').count()==1, 'hay un planeador en la barra')
    check(pg.inner_text('.logo').strip()=='V-Winds' and pg.title().startswith('V-Winds') and pg.evaluate("document.querySelectorAll('.logo b').length")==2, 'el nombre es V-Winds (logo con V y n resaltadas, y título)')
    G=pg.evaluate("window.__winds.geo()")
    cielo=pg.evaluate("(()=>{const r=document.getElementById('cielo').getBoundingClientRect();return [r.left,r.right,r.top,r.bottom]})()")
    logo=pg.evaluate("document.querySelector('.logo').getBoundingClientRect().right"); btn=pg.evaluate("document.getElementById('btnAct').getBoundingClientRect().left")
    check(cielo[0]>=logo-1 and cielo[1]<=btn+1, 'el recorrido va entre la palabra Winds y los botones')
    check(pg.locator('#btnTema').count()==0, 'ya no hay botón de tema en el encabezado')
    pg.click('#btnCfg'); pg.wait_for_timeout(300)
    check(pg.locator('#temaCfg button').count()==3, 'en Ajustes hay 3 opciones de tema')
    pg.click('#temaCfg button[data-t=light]'); pg.wait_for_timeout(200)
    check(pg.evaluate("document.documentElement.dataset.theme")=='light' and pg.evaluate("JSON.parse(localStorage.getItem('winds.v1')).tema")=='light', 'Claro: cambia el tema y queda guardado')
    pg.click('#temaCfg button[data-t=dark]'); pg.wait_for_timeout(200)
    check(pg.evaluate("document.documentElement.dataset.theme")=='dark' and pg.get_attribute('#temaCfg button[data-t=dark]','aria-pressed')=='true', 'Oscuro: cambia el tema y marca la opción')
    pg.click('#temaCfg button[data-t=auto]'); pg.wait_for_timeout(200)
    check(pg.evaluate("JSON.parse(localStorage.getItem('winds.v1')).tema")=='auto' and pg.evaluate("document.documentElement.dataset.theme") in ('light','dark'), 'Automático: se guarda y sigue al celular')
    pg.click('#temaCfg button[data-t=light]'); pg.reload(); pg.wait_for_timeout(900)
    check(pg.evaluate("document.documentElement.dataset.theme")=='light', 'el tema elegido se mantiene al reabrir')
    vv=pg.evaluate("(()=>{const s=getComputedStyle(document.querySelector('.logo b.v'));return [s.color,s.webkitTextStrokeColor,s.webkitTextStrokeWidth]})()")
    check(vv[0]=='rgb(225, 29, 46)' and vv[1]=='rgb(255, 255, 255)' and float(vv[2].replace('px',''))>=4, 'la V es roja con borde blanco grueso %s'%vv)
    pg.click('#btnCfg'); pg.wait_for_timeout(200); pg.click('#temaCfg button[data-t=dark]'); pg.keyboard.press('Escape'); pg.wait_for_timeout(300)
    check(G['w']<=30, 'en celular el planeador mide unos 28 px')
    pts=pg.evaluate("(()=>{const g=window.__winds.geo(),o=[];for(let t=0;t<g.cycle;t+=0.02)o.push(window.__winds.pose(t));return o})()")
    W=cielo[1]-cielo[0]; H=cielo[3]-cielo[2]
    check(all(p['x']-G['w']/2>=-1 and p['x']+G['w']/2<=W+1 for p in pts), 'en ningún momento se sale por los costados')
    check(all(p['y']-G['h']/2>=-1 and p['y']+G['h']/2<=H+1 for p in pts), 'en ningún momento se sale de la barra por arriba o abajo')
    xs=[p['x'] for p in pts]
    check(min(xs)<=G['w']/2+3 and max(xs)>=W-G['w']/2-3, 'llega a los dos extremos de la barra')
    # continuidad: nunca da saltos (ni de posición ni de ancho)
    saltos=max(((a['x']-b['x'])**2+(a['y']-b['y'])**2)**.5 for a,b in zip(pts,pts[1:]+pts[:1]))
    check(saltos<=G['v']*0.02*1.05, 'velocidad pareja: no frena ni da saltos (max %.2f px por cuadro)'%saltos)
    check(max(abs(abs(a['sx'])-abs(b['sx'])) for a,b in zip(pts,pts[1:]+pts[:1]))<0.12, 'el giro de cara es suave (sin saltos de ancho)')
    check(all(abs(p['sx'])>=0.3 for p in pts), 'nunca desaparece de vista')
    der=[p for p in pts if p['sx']>0]; izq=[p for p in pts if p['sx']<0]
    check(len(der)>0.35*len(pts) and len(izq)>0.35*len(pts), 'va mitad mirando a la derecha y mitad a la izquierda')
    # es un 8: pasa dos veces por el centro, en sentidos contrarios y cruzándose
    cen=[i for i,p in enumerate(pts) if abs(p['x']-(W/2))<2 and abs(p['y']-H/2)<1.5]
    check(any(pts[i]['sx']>0 for i in cen) and any(pts[i]['sx']<0 for i in cen), 'cruza por el centro dos veces, una hacia cada lado')
    arriba=[p['y'] for p in pts if p['x']>W/2+G['D']*0.9]; abajo=min(arriba)<H/2-G['R']*0.8 and max(arriba)>H/2+G['R']*0.8
    check(abajo, 'en cada punta hace un giro redondo (sube y baja)')
    check(pg.evaluate("getComputedStyle(document.querySelector('#vuelo path')).fill")=='rgb(255, 255, 255)', 'el planeador es blanco')
    pg.clock.run_for(2000); pg.wait_for_timeout(100)
    check('translate' in pg.evaluate("document.getElementById('vuelo').style.transform"), 'la animación mueve el planeador')
    # tocar una fila
    pg.locator('.fila').first.click(); pg.wait_for_timeout(1500)
    check(pg.locator('.leaflet-popup').count()==1, 'tocar un lugar de la lista abre su cartel en el mapa')
    pg.screenshot(path='/tmp/winds.png', full_page=False)
    b.close()
check(not errs, 'sin errores de JS: '+str(errs[:3]))
print(f'\n{ok} verificaciones OK, {mal} fallas'); sys.exit(1 if mal else 0)
