/* Rodix · Solo vista previa: reemplaza a Firebase en esta carpeta. No se conecta a ninguna base ni lee ni escribe datos reales. Muestra la pantalla de entrada. */
export function initializeApp(c,n){return {name:n||'[DEFAULT]',options:c};}
export function getAuth(){return {currentUser:null};}
export function onAuthStateChanged(a,cb){setTimeout(function(){cb(null);},300);return function(){};}
function no(){return Promise.reject(new Error('Vista previa: sin conexión a la base'));}
export const signInWithEmailAndPassword=no, createUserWithEmailAndPassword=no, signInWithPopup=no;
export function signOut(){return Promise.resolve();}
export class GoogleAuthProvider{setCustomParameters(){}}
export function getFirestore(){return {};}
export function collection(){return {};} export function doc(){return {};} export function query(){return {};}
export function orderBy(){return {};} export function where(){return {};} export function limit(){return {};}
export function onSnapshot(r,cb){setTimeout(function(){try{cb({docs:[],empty:true,size:0,forEach:function(){},exists:function(){return false;},data:function(){return undefined;}});}catch(e){}},0);return function(){};}
export const addDoc=no, deleteDoc=no, updateDoc=no, setDoc=no;
export function getDocs(){return Promise.resolve({docs:[],empty:true,size:0,forEach:function(){}});}
export function getDoc(){return Promise.resolve({exists:function(){return false;},data:function(){return undefined;}});}
export function serverTimestamp(){return new Date();}
export const Timestamp={now:function(){return {toDate:function(){return new Date();},toMillis:function(){return Date.now();}};},fromDate:function(d){return {toDate:function(){return d;},toMillis:function(){return +d;}};}};
export function getApp(){return {name:'[DEFAULT]'};}
export function setPersistence(){return Promise.resolve();}
export const browserLocalPersistence={}, browserSessionPersistence={};
export function sendPasswordResetEmail(){return no();}
export function writeBatch(){return {set(){},update(){},delete(){},commit:no};}
export function increment(n){return n;} export function arrayUnion(){return [];} export function arrayRemove(){return [];}
export function deleteField(){return null;} export function startAfter(){return {};} export function getCountFromServer(){return Promise.resolve({data:function(){return {count:0};}});}
