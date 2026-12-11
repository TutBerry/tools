import { ApiError, ContractError, messages } from './errors';
import { validateResponse } from './validate';
import type { TokenPair } from './types';
let access = '';
let refreshPromise: Promise<void> | null = null;
let generation=0;
const storageKey='tutberry.refresh';
const listeners=new Set<()=>void>();
export function subscribeAuth(fn:()=>void){listeners.add(fn);return ()=>{listeners.delete(fn);};}
function notify(){listeners.forEach(fn=>fn());}
export function hasSession(){return Boolean(access || localStorage.getItem(storageKey));}
export function saveSession(pair:TokenPair){access=pair.access_token;localStorage.setItem(storageKey,pair.refresh_token);notify();}
export function logout(){generation++;access='';localStorage.removeItem(storageKey);notify();}
type Options={method?:string;body?:unknown;auth?:boolean;idempotencyKey?:string;retried?:boolean};
export async function request<T>(path:string,operation:string,options:Options={}):Promise<T>{
  const {method='GET',body,auth=true,idempotencyKey,retried=false}=options;
  const usedToken=access;
  const controller=new AbortController();
  const timer=setTimeout(()=>controller.abort(),10000);
  const headers:Record<string,string>={Accept:'application/json'};
  if(body!==undefined)headers['Content-Type']='application/json';
  if(auth&&usedToken)headers.Authorization='Bearer '+usedToken;
  if(idempotencyKey)headers['Idempotency-Key']=idempotencyKey;
  try {
    let response:Response;
    try{response=await fetch('/api'+path,{method,headers,body:body===undefined?undefined:JSON.stringify(body),signal:controller.signal});}
    catch{throw new ApiError(0,'Не удалось связаться с сервером.');}
    const requestId=response.headers.get('X-Request-Id')??'';
    if(response.status===401&&auth&&!retried&&hasSession()){
      clearTimeout(timer);
      if(!access||access===usedToken)await refreshSession();
      return request<T>(path,operation,{...options,retried:true});
    }
    const payload:unknown=await response.json().catch(()=>null);
    if(!response.ok){
      const problem=payload&&typeof payload==='object'?payload as Record<string,unknown>:{};
      throw new ApiError(response.status,messages[response.status]??'Сервер недоступен. Повторите позже.',String(problem.request_id??requestId),problem.errors&&typeof problem.errors==='object'?problem.errors as Record<string,unknown>:{},response.headers.get('Retry-After')??'');
    }
    if(payload===null)throw new ContractError(operation,requestId);
    return validateResponse<T>(operation,response.status,payload,requestId);
  } finally {clearTimeout(timer);}
}
export function refreshSession():Promise<void>{
  if(refreshPromise)return refreshPromise;
  const token=localStorage.getItem(storageKey), current=generation;
  if(!token)return Promise.reject(new ApiError(401,messages[401]));
  refreshPromise=request<TokenPair>('/token/refresh','refreshAccessToken',{method:'POST',body:{refresh_token:token},auth:false})
    .then(pair=>{if(generation===current)saveSession(pair);})
    .catch(error=>{if(error instanceof ApiError&&error.status===401&&generation===current)logout();throw error;})
    .finally(()=>{refreshPromise=null;});
  return refreshPromise;
}
export async function login(username:string,password:string){const pair=await request<TokenPair>('/token','obtainAccessToken',{method:'POST',body:{username,password},auth:false});generation++;saveSession(pair);}
