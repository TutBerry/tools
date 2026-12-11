import type { ReactNode } from 'react';
import { ApiError, ContractError } from '../api/errors';
import type { AsyncState } from '../hooks/useAsyncState';
export function ErrorNotice({error,retry}:{error:unknown;retry?:()=>void}){
  const known=error instanceof ApiError||error instanceof ContractError;
  return <div role="alert" className="notice error"><p>{known?error.userMessage:'Не удалось выполнить операцию.'}</p>{known&&error.requestId&&<p>Код обращения: <code>{error.requestId}</code></p>}{error instanceof ApiError&&error.retryAfter&&<p>Повтор через {error.retryAfter} с</p>}{known&&error.isRetryable&&retry&&<button onClick={retry}>Повторить</button>}</div>;
}
export function AsyncBoundary<T>({state,isEmpty,empty,retry,children}:{state:AsyncState<T>;isEmpty:(data:T)=>boolean;empty:ReactNode;retry:()=>void;children:(data:T)=>ReactNode}){
  if(state.kind==='idle')return null;
  if(state.kind==='loading')return <p role="status">Загрузка…</p>;
  if(state.kind==='error')return <ErrorNotice error={state.error} retry={retry}/>;
  if(state.kind==='success')return isEmpty(state.data)?<div role="status">{empty}</div>:<>{children(state.data)}</>;
  return null;
}
