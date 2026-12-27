/* MiAgenda · Solo vista previa: reemplaza a Firebase. No se conecta a ninguna base ni lee ni escribe datos reales. */
const APP=new URLSearchParams(location.search).get('app')==='1';
const d=n=>{const x=new Date();x.setDate(x.getDate()+n);return x.toISOString().split('T')[0];};
const TAREAS=[
 {id:'1',titulo:'Parcial de Historia',materia:'Historia',tipo:'examen',fecha:d(1),hora:'08:00',descripcion:'Unidades 3 y 4'},
 {id:'2',titulo:'TP de Biología',materia:'Biología',tipo:'trabajo',fecha:d(3),hora:'',descripcion:'Entregar en grupo'},
 {id:'3',titulo:'Turno dentista',materia:'Otra',tipo:'compromiso',fecha:d(6),hora:'17:30',descripcion:''},
 {id:'4',titulo:'Cumple de Sofi',materia:'Otra',tipo:'otro',tipoOtro:'Cumpleaños',fecha:d(10),hora:'20:00',descripcion:''}];
const USER={uid:'vista-previa',email:'lucia@ejemplo.com',displayName:'Lucía'};
export function initializeApp(c){return {options:c};}
const AUTH={currentUser:APP?USER:null};
export function getAuth(){return AUTH;}
export function onAuthStateChanged(a,cb){setTimeout(()=>cb(APP?USER:null),150);return ()=>{};}
function no(){return Promise.reject(new Error('Vista previa: sin conexión a la base'));}
export const createUserWithEmailAndPassword=no,signInWithEmailAndPassword=no,signInWithPopup=no;
export function signOut(){return Promise.resolve();} export function updateProfile(){return Promise.resolve();}
export class GoogleAuthProvider{setCustomParameters(){}}
export function getFirestore(){return {};}
export function collection(db,...p){return {p:p.join('/')};} export function doc(db,...p){return {p:p.join('/')};}
export function query(r){return r;} export function orderBy(){return {};}
export function getDoc(r){const u=/^usuarios\/[^/]+$/.test(r.p);return Promise.resolve({id:'x',exists:()=>u,data:()=>u?{uid:USER.uid,nombre:'Lucía',status:'activo',banned:false,features:{}}:undefined});}
export function getDocs(){return Promise.resolve({docs:[],empty:true,size:0,forEach(){}});}
export function onSnapshot(r,cb){setTimeout(()=>{const docs=/tareas$/.test(r.p)?TAREAS.map(t=>({id:t.id,data:()=>t})):[];try{cb({docs,empty:!docs.length,size:docs.length,forEach:f=>docs.forEach(f),exists:()=>false,data:()=>undefined});}catch(e){}},0);return ()=>{};}
export function setDoc(){return Promise.resolve();} export const addDoc=no,updateDoc=()=>Promise.resolve(),deleteDoc=no;
export function serverTimestamp(){return new Date();}
export const Timestamp={now:()=>({toDate:()=>new Date(),toMillis:()=>Date.now()}),fromDate:x=>({toDate:()=>x,toMillis:()=>+x})};
export function arrayUnion(){return [];} export function arrayRemove(){return [];}
export function getMessaging(){return {};} export function getToken(){return no();} export function onMessage(){return ()=>{};} export function isSupported(){return Promise.resolve(false);}
