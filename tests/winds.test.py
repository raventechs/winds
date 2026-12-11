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
def respuesta(modo):
    return [{"current":{"time":"2026-12-10T20:00","wind_speed_10m":10+i%20,"wind_gusts_10m":(i*7)%90 if modo=='ok' else 5,"wind_direction_10m":(i*37)%360}} for i in range(N)]
estado={'modo':'ok','falla':False,'llamadas':0}
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={'width':390,'height':800}); pg=ctx.new_page()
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
    # tocar una fila
    pg.locator('.fila').first.click(); pg.wait_for_timeout(1500)
    check(pg.locator('.leaflet-popup').count()==1, 'tocar un lugar de la lista abre su cartel en el mapa')
    pg.screenshot(path='/tmp/winds.png', full_page=False)
    b.close()
check(not errs, 'sin errores de JS: '+str(errs[:3]))
print(f'\n{ok} verificaciones OK, {mal} fallas'); sys.exit(1 if mal else 0)
