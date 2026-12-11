# V-Winds · RavenTechs
Los 10 lugares con más viento ahora en la provincia de Buenos Aires, con semáforo verde/amarillo/rojo configurable.
Un solo archivo (index.html) + PWA. Datos: Open-Meteo. Mapa: OpenStreetMap. Sin claves ni servidor.
Reconstruir index.html: `python3 build.py` (usa parts/). Probar: `python3 tests/winds.test.py`.


## Lugares en el mapa (v1.5)
La lista está en `parts/lugares.json` como `[tipo, nombre, lat, lon, nota, aprox]` con tipo `aero` | `vela` | `kite` | `modelo` (aprox = 1 si la ubicación es aproximada). Para corregir o sumar lugares se edita ese archivo y se corre `python3 build.py`. Aeródromos: coordenadas de OurAirports (dominio público); clubes y spots: fuentes públicas citadas en la conversación de armado. Viento de cada lugar: Open-Meteo, una consulta por los lugares que estén prendidos.
