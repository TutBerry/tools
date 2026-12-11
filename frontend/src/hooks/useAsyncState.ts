import { useCallback,useRef,useState } from 'react';
export type AsyncState<T>={kind:'idle'|'loading'}|{kind:'success';data:T}|{kind:'error';error:unknown};
export function useAsyncState<T>() {
  const [state,setState]=useState<AsyncState<T>>({kind:'idle'});
  const sequence=useRef(0);
  const run=useCallback(async(loader:()=>Promise<T>)=>{
    const current=++sequence.current;setState({kind:'loading'});
    try{const data=await loader();if(current===sequence.current)setState({kind:'success',data});}
    catch(error){if(current===sequence.current)setState({kind:'error',error});}
  },[]);
  return {state,run};
}
