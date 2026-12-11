import json, pathlib
root = pathlib.Path(__file__).parent
LOC = [
("La Plata",-34.92,-57.95),("CABA - Buenos Aires",-34.60,-58.38),("Quilmes",-34.72,-58.26),("Lomas de Zamora",-34.76,-58.40),
("La Matanza - San Justo",-34.68,-58.56),("Morón",-34.65,-58.62),("Merlo",-34.67,-58.73),("Moreno",-34.64,-58.79),
("San Isidro",-34.47,-58.53),("Tigre",-34.43,-58.58),("Pilar",-34.46,-58.91),("Escobar",-34.35,-58.79),
("Luján",-34.57,-59.11),("Cañuelas",-35.05,-58.76),("San Vicente",-35.03,-58.42),("Ezeiza",-34.85,-58.52),
("Zárate",-34.10,-59.03),("Campana",-34.16,-58.96),("San Nicolás",-33.33,-60.21),("Pergamino",-33.89,-60.57),
("Junín",-34.59,-60.95),("Chacabuco",-34.64,-60.47),("Chivilcoy",-34.90,-60.02),("Mercedes",-34.65,-59.43),
("Bragado",-35.12,-60.49),("9 de Julio",-35.44,-60.88),("Carlos Casares",-35.62,-61.37),("Trenque Lauquen",-35.97,-62.73),
("Pehuajó",-35.81,-61.90),("General Villegas",-35.03,-63.01),("Lincoln",-34.87,-61.53),("Rojas",-34.20,-60.73),
("Salto",-34.29,-60.25),("Ramallo",-33.48,-60.01),("Lobos",-35.19,-59.09),("Navarro",-34.99,-59.28),
("Saladillo",-35.64,-59.78),("25 de Mayo",-35.43,-60.17),("Azul",-36.78,-59.86),("Olavarría",-36.89,-60.32),
("Tandil",-37.32,-59.13),("Balcarce",-37.84,-58.26),("Necochea",-38.55,-58.74),("Tres Arroyos",-38.38,-60.28),
("Coronel Dorrego",-38.72,-61.29),("Bahía Blanca",-38.72,-62.27),("Punta Alta",-38.88,-62.07),("Coronel Suárez",-37.46,-61.93),
("Tornquist",-38.10,-62.22),("Pigüé",-37.60,-62.40),("Carhué",-37.18,-62.76),("Guaminí",-37.02,-62.42),
("Coronel Pringles",-37.99,-61.36),("Médanos",-38.83,-62.69),("Patagones - Carmen de Patagones",-40.80,-62.98),("Villarino - Pedro Luro",-39.50,-62.68),
("Mar del Plata",-38.00,-57.56),("Miramar",-38.27,-57.84),("Villa Gesell",-37.26,-56.97),("Pinamar",-37.11,-56.86),
("San Clemente del Tuyú",-36.36,-56.72),("Mar del Tuyú",-36.58,-56.68),("Santa Teresita",-36.54,-56.69),("Chascomús",-35.57,-58.01),
("Dolores",-36.31,-57.68),("General Madariaga",-37.00,-57.14),("Lobería",-38.16,-58.78),("Ayacucho",-37.15,-58.49),
("Las Flores",-36.02,-59.10),("General Belgrano",-35.77,-58.50),("Rauch",-36.78,-59.09),("Tapalqué",-36.35,-60.02),
("Bolívar",-36.23,-61.11),("Henderson",-36.31,-61.72),("Daireaux",-36.60,-61.74),("Gral. Alvear (zona Sierra de la Ventana)",-38.15,-61.80),
("Saavedra - Pigüé sur",-37.76,-62.35),("Magdalena",-35.08,-57.52),("Punta Indio",-35.27,-57.23),("Brandsen",-35.17,-58.23),
("General Pueyrredon - Batán",-38.00,-57.73),("Ensenada",-34.86,-57.91)]
# sacar duplicados dudosos / nombres raros
LOC=[l for l in LOC if l[0] not in ("Gral. Alvear (zona Sierra de la Ventana)","Saavedra - Pigüé sur","General Pueyrredon - Batán")]
LOC.append(("Sierra de la Ventana",-38.14,-61.80))
LOC=[(n.replace("CABA - Buenos Aires","Ciudad de Buenos Aires").replace("La Matanza - San Justo","San Justo (La Matanza)").replace("Patagones - Carmen de Patagones","Carmen de Patagones").replace("Villarino - Pedro Luro","Pedro Luro"),a,b) for n,a,b in LOC]
assert len({l[0] for l in LOC})==len(LOC)
t=(root/'parts/app.html').read_text(encoding='utf-8')
css=(root/'parts/leaflet.css').read_text(encoding='utf-8')
js=(root/'parts/leaflet.js').read_text(encoding='utf-8')
out=t.replace('{{LEAFLET_CSS}}',css).replace('{{LEAFLET_JS}}',js).replace('{{LOCALIDADES}}',json.dumps([[n,a,b] for n,a,b in LOC],ensure_ascii=False)).replace('{{LUGARES}}',(root/'parts/lugares.json').read_text(encoding='utf-8'))
(root/'index.html').write_text(out,encoding='utf-8')
print(len(LOC),'localidades',len(out)//1024,'KB')
