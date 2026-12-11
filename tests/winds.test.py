import json, sys, pathlib, re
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
            else: r.fulfill(body=json.dumps(respuesta(estado['modo'])), content_type='application/json')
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
    # v1.2: planeador
    check(pg.locator('#cielo .vuelo svg').count()==1, 'hay un planeador en la barra')
    check(pg.evaluate("document.querySelectorAll('#cielo .vuelo').length&&document.getAnimations().filter(a=>a.animationName==='vuelo').length")==1, 'la animación de vuelo está corriendo')
    pg.evaluate("document.getAnimations().forEach(a=>a.pause())")
    box=lambda sel: pg.evaluate("(s)=>{const r=document.querySelector(s).getBoundingClientRect();return [r.left,r.right]}", sel)
    cielo=box('#cielo'); logo=box('.logo'); btn=box('#btnTema')
    check(cielo[0]>=logo[1]-1 and cielo[1]<=btn[0]+1, 'el recorrido va entre la palabra Winds y los botones, sin pisar ninguno')
    pg.evaluate("document.getAnimations().forEach(a=>{if(a.animationName==='vuelo'){a.currentTime=0}})")
    p0=box('#cielo .vuelo')
    pg.evaluate("document.getAnimations().forEach(a=>{if(a.animationName==='vuelo'){a.currentTime=14000*0.46}})")
    p1=box('#cielo .vuelo')
    check(abs(p0[0]-cielo[0])<2 and abs(p1[1]-cielo[1])<2, 'llega de un extremo al otro del espacio libre')
    check(pg.evaluate("getComputedStyle(document.querySelector('.vuelo path')).fill")=='rgb(255, 255, 255)', 'el planeador es blanco')
    pg.screenshot(path='/tmp/winds-planeador.png', clip={'x':0,'y':0,'width':390,'height':70})
    # tocar una fila
    pg.locator('.fila').first.click(); pg.wait_for_timeout(1500)
    check(pg.locator('.leaflet-popup').count()==1, 'tocar un lugar de la lista abre su cartel en el mapa')
    pg.screenshot(path='/tmp/winds.png', full_page=False)
    b.close()
check(not errs, 'sin errores de JS: '+str(errs[:3]))
print(f'\n{ok} verificaciones OK, {mal} fallas'); sys.exit(1 if mal else 0)
