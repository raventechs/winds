/* PanAR · Vista previa con datos de ejemplo.
   Reemplaza a Firebase SOLO en esta carpeta: todo queda en la memoria de la página,
   no se conecta a ninguna base de datos y no lee ni escribe datos reales.
   Al recargar la página vuelve a empezar. */
(function(){
  /* Aislamiento: esta vista no usa el almacenamiento del celular de la app real */
  try{
    var mem={}, ms={getItem:function(k){return Object.prototype.hasOwnProperty.call(mem,k)?mem[k]:null;},setItem:function(k,v){mem[k]=String(v);},removeItem:function(k){delete mem[k];},clear:function(){mem={};},key:function(i){return Object.keys(mem)[i]||null;},get length(){return Object.keys(mem).length;}};
    Object.defineProperty(window,'localStorage',{configurable:true,get:function(){return ms;}});
  }catch(e){}
  try{
    var _open=indexedDB.open.bind(indexedDB);
    indexedDB.open=function(n,v){ return v===undefined?_open('vistaprevia-'+n):_open('vistaprevia-'+n,v); };
  }catch(e){}
})();
(function(){
  var store = {};               // ruta de colección -> { id: datos }
  var listeners = [];           // { colPath, filtros, cb }
  var seq = 0;
  function nid(){ seq++; return 'ej' + Date.now().toString(36) + seq.toString(36) + Math.random().toString(36).slice(2,6); }
  function clone(o){ return o === undefined ? undefined : JSON.parse(JSON.stringify(o, function(k,v){ return (v && v.__ts) ? {__ts:v.__ts} : v; })); }
  function rev(o){ if(o && typeof o === 'object'){ if(o.__ts) return mkTs(o.__ts); for(var k in o) o[k]=rev(o[k]); } return o; }
  function mkTs(ms){ return { __ts: ms, toMillis:function(){return ms;}, toDate:function(){return new Date(ms);}, seconds: Math.floor(ms/1000) }; }
  function colData(p){ return store[p] || (store[p] = {}); }
  function aplicarSpecial(base, datos){
    var out = base || {};
    Object.keys(datos).forEach(function(k){
      var v = datos[k];
      if (v && v.__inc !== undefined){ out[k] = (Number(out[k])||0) + v.__inc; }
      else if (v && v.__server){ out[k] = mkTs(Date.now()); }
      else if (v && typeof v === 'object' && !Array.isArray(v) && !v.__ts && out[k] && typeof out[k]==='object'){ out[k] = aplicarSpecial(out[k], v); }
      else out[k] = v;
    });
    return out;
  }
  function notificar(colPath){ listeners.forEach(function(l){ if(l.colPath===colPath) setTimeout(function(){ l.cb(snapDe(l.q)); },0); }); }
  function docSnap(colPath, id){ var d = colData(colPath)[id]; return { id:id, exists: d!==undefined, data:function(){ return d===undefined?undefined:rev(clone(d)); }, ref: new DocRef(colPath, id) }; }
  function snapDe(q){
    var c = colData(q.colPath), docs = [];
    Object.keys(c).forEach(function(id){
      var d = c[id], ok = q.filtros.every(function(f){ var v=d[f[0]]; if(f[1]==='==') return v===f[2]; if(f[1]==='>=') return v>=f[2]; if(f[1]==='<=') return v<=f[2]; if(f[1]==='<') return v<f[2]; if(f[1]==='>') return v>f[2]; return true; });
      if(ok) docs.push(docSnap(q.colPath, id));
    });
    if (q.lim) docs = docs.slice(0, q.lim);
    return { docs: docs, size: docs.length, empty: !docs.length, forEach:function(fn){ docs.forEach(fn); } };
  }
  function DocRef(colPath, id){ this.colPath=colPath; this.id=id; this.path=colPath+'/'+id; }
  DocRef.prototype.get = function(){ return Promise.resolve(docSnap(this.colPath, this.id)); };
  DocRef.prototype.set = function(datos, opt){ var c=colData(this.colPath); c[this.id] = aplicarSpecial((opt&&opt.merge)?c[this.id]:{}, datos); notificar(this.colPath); return Promise.resolve(); };
  DocRef.prototype.update = function(datos){ var c=colData(this.colPath); c[this.id] = aplicarSpecial(c[this.id]||{}, datos); notificar(this.colPath); return Promise.resolve(); };
  DocRef.prototype.delete = function(){ delete colData(this.colPath)[this.id]; notificar(this.colPath); return Promise.resolve(); };
  DocRef.prototype.collection = function(n){ return new ColRef(this.path + '/' + n); };
  DocRef.prototype.onSnapshot = function(cb){ var self=this; setTimeout(function(){ cb(docSnap(self.colPath,self.id)); },0); return function(){}; };
  function Query(colPath, filtros, lim){ this.colPath=colPath; this.filtros=filtros||[]; this.lim=lim; }
  Query.prototype.where = function(a,op,b){ return new Query(this.colPath, this.filtros.concat([[a,op,b]]), this.lim); };
  Query.prototype.orderBy = function(){ return this; };
  Query.prototype.limit = function(n){ return new Query(this.colPath, this.filtros, n); };
  Query.prototype.get = function(){ return Promise.resolve(snapDe(this)); };
  Query.prototype.onSnapshot = function(cb){ var q=this, l={colPath:q.colPath,q:q,cb:cb}; listeners.push(l); setTimeout(function(){ cb(snapDe(q)); },0); return function(){ listeners.splice(listeners.indexOf(l),1); }; };
  function ColRef(path){ Query.call(this, path, [], 0); this.path=path; }
  ColRef.prototype = Object.create(Query.prototype);
  ColRef.prototype.doc = function(id){ return new DocRef(this.path, id || nid()); };
  ColRef.prototype.add = function(datos){ var r=this.doc(); return r.set(datos).then(function(){ return r; }); };
  var db = {
    collection: function(n){ return new ColRef(n); },
    batch: function(){ var ops=[]; return { set:function(r,d,o){ops.push(function(){return r.set(d,o);}); return this;}, update:function(r,d){ops.push(function(){return r.update(d);}); return this;}, delete:function(r){ops.push(function(){return r.delete();}); return this;}, commit:function(){ ops.forEach(function(f){f();}); return Promise.resolve(); } }; },
    enablePersistence: function(){ return Promise.resolve(); }
  };
  var USER = { uid:'vistaPreviaPanadería'.replace(/[^A-Za-z]/g,'') + 'X1', email:'ejemplo@panaderia.com', displayName:'Panadería de ejemplo', isAnonymous:false, emailVerified:true, metadata:{ creationTime: 'Mon, 01 Sep 2025 10:00:00 GMT' }, providerData:[] };
  var authCbs = [], actual = USER;
  var auth = {
    get currentUser(){ return actual; },
    onAuthStateChanged: function(cb){ authCbs.push(cb); setTimeout(function(){ cb(actual); }, 300); return function(){}; },
    signOut: function(){ actual=null; authCbs.forEach(function(cb){cb(null);}); return Promise.resolve(); },
    signInWithEmailAndPassword: function(){ actual=USER; authCbs.forEach(function(cb){cb(actual);}); return Promise.resolve({user:USER}); },
    signInWithPopup: function(){ return auth.signInWithEmailAndPassword(); },
    signInWithRedirect: function(){ return auth.signInWithEmailAndPassword(); },
    getRedirectResult: function(){ return Promise.resolve({user:null}); },
    signInAnonymously: function(){ return Promise.reject(new Error('No disponible en la vista previa')); },
    setPersistence: function(){ return Promise.resolve(); }
  };
  function GoogleAuthProvider(){} GoogleAuthProvider.prototype.setCustomParameters=function(){}; GoogleAuthProvider.prototype.addScope=function(){};
  var app = { auth:function(){return auth;}, firestore:function(){return db;} };
  var firestoreFn = function(){ return db; };
  firestoreFn.FieldValue = { serverTimestamp:function(){return {__server:true};}, increment:function(n){return {__inc:n};}, delete:function(){return undefined;}, arrayUnion:function(){return [];} };
  firestoreFn.Timestamp = { fromMillis:mkTs, fromDate:function(d){return mkTs(d.getTime());}, now:function(){return mkTs(Date.now());} };
  var authFn = function(){ return auth; }; authFn.GoogleAuthProvider = GoogleAuthProvider; authFn.Auth = { Persistence:{ LOCAL:'local' } };
  window.firebase = { initializeApp:function(){ return app; }, app:function(){return app;}, apps:[app], auth:authFn, firestore:firestoreFn };

  /* Datos de ejemplo: ventas de hoy y la cuenta ya activa (sin carteles de prueba) */
  var base = 'negocios/' + USER.uid;
  colData('usuarios')[USER.uid] = { email:USER.email, demoHasta:null, app:'PanAR' };
  colData(base + '/configuracion').general = { nombre:'Panadería La Espiga', horario:'Lun a Sáb 7:00 a 13:30 y 16:30 a 20:30', pinCajero:'482913', features:{ planMinimo:false, gastosHabilitado:true, stockHabilitado:false, recetasHabilitado:false, botonesDesde:0 } };
  var hoy = new Date().toISOString().slice(0,10), ventas = [
    [[['Pan francés','1 kg',2800,1],['Medialuna de manteca','Docena',3780,1]],'efectivo'],
    [[['Pan francés','1/2 kg',1400,2]],'efectivo'],
    [[['Medialuna de grasa','Media docena',1710,1],['Café con leche','Único',1800,2]],'debito'],
    [[['Torta de chocolate','Porción',2200,2]],'transferencia'],
    [[['Sándwich de miga jamón y queso','Único',2800,3]],'efectivo'],
    [[['Pan lactal casero','1 kg',3200,1],['Vigilante','Unidad',400,4]],'transferencia'],
    [[['Medialuna de manteca','Media docena',1995,1]],'efectivo']
  ];
  ventas.forEach(function(v,i){
    var items = v[0].map(function(x){ return { nombre:x[0], tamano:x[1], precio:x[2], cantidad:x[3], categoria:'' }; });
    var total = items.reduce(function(s,it){ return s+it.precio*it.cantidad; },0);
    var f = new Date(Date.now() - (ventas.length-i)*37*60000);
    colData(base + '/ventas')['v'+i] = { items:items, total:total, metodoPago:v[1], fecha:f.toISOString(), fechaDia:hoy, ts:mkTs(f.getTime()) };
  });
  colData(base + '/gastos').g1 = { desc:'Harina 000 (bolsa 25 kg)', monto:21500, fechaDia:hoy, ts:mkTs(Date.now()-3*3600000) };
  colData(base + '/gastos').g2 = { desc:'Leche y crema', monto:8400, fechaDia:hoy, ts:mkTs(Date.now()-2*3600000) };
  window.__panarVistaPrevia = true;
})();
