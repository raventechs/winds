/* TimbreAR · Solo vista previa: reemplaza a Firebase. No se conecta a ninguna base ni lee ni escribe datos reales. */
const DEP=[['1A','1er Piso'],['1B','1er Piso'],['2A','2do Piso'],['2B','2do Piso'],['3A','3er Piso'],['3B','3er Piso']];
export function initializeApp(c,n){return {name:n||'[DEFAULT]',options:c};}
export function getApps(){return [];} export function getApp(){return {name:'[DEFAULT]'};}
const AUTH={currentUser:null,onAuthStateChanged(cb){setTimeout(()=>cb(null),200);return ()=>{};}};
export function getAuth(){return AUTH;}
export function onAuthStateChanged(a,cb){setTimeout(()=>cb(null),200);return ()=>{};}
export function signInAnonymously(){AUTH.currentUser={uid:'vista-previa',isAnonymous:true};return Promise.resolve({user:AUTH.currentUser});}
function no(){return Promise.reject(new Error('Vista previa: sin conexión a la base'));}
export const signInWithEmailAndPassword=no,createUserWithEmailAndPassword=no,signInWithPopup=no,sendPasswordResetEmail=no;
export function signOut(){return Promise.resolve();}
export class GoogleAuthProvider{setCustomParameters(){}}
export function setPersistence(){return Promise.resolve();} export const browserLocalPersistence={},browserSessionPersistence={};
export function getFirestore(){return {};}
export function collection(db,...p){return {p:p.join('/')};} export function doc(db,...p){return {p:p.join('/')};}
export function query(r){return r;} export function orderBy(){return {};} export function where(){return {};} export function limit(){return {};} export function startAfter(){return {};}
function snapDocs(r){const docs=(r&&/directorio$/.test(r.p))?DEP.map(([e,p])=>({id:e,data:()=>({etiqueta:e,piso:p}),exists:()=>true})):[];return {docs,empty:!docs.length,size:docs.length,forEach:f=>docs.forEach(f)};}
export function getDocs(r){return Promise.resolve(snapDocs(r));}
export function getDoc(r){const ed=r&&/^edificios\/[^/]+$/.test(r.p);return Promise.resolve({id:'x',exists:()=>ed,data:()=>ed?{nombre:'Edificio Las Acacias',direccion:'Av. Siempreviva 742',distribucion:(new URLSearchParams(location.search).get('dist')||'pisos')}:undefined});}
export function onSnapshot(r,cb){setTimeout(()=>{try{const s=snapDocs(r);s.exists=()=>false;s.data=()=>undefined;cb(s);}catch(e){}},0);return ()=>{};}
export const addDoc=no,deleteDoc=no,updateDoc=no,setDoc=no;
export function serverTimestamp(){return new Date();}
export const Timestamp={now:()=>({toDate:()=>new Date(),toMillis:()=>Date.now()}),fromDate:d=>({toDate:()=>d,toMillis:()=>+d})};
export function writeBatch(){return {set(){},update(){},delete(){},commit:no};}
export function increment(n){return n;} export function arrayUnion(){return [];} export function arrayRemove(){return [];} export function deleteField(){return null;}
export function getCountFromServer(){return Promise.resolve({data:()=>({count:0})});}
export function getStorage(){return {};} export function ref(){return {};} export const uploadBytes=no,uploadString=no; export function getDownloadURL(){return no();}
export function getMessaging(){return {};} export function getToken(){return no();} export function onMessage(){return ()=>{};} export function isSupported(){return Promise.resolve(false);}
