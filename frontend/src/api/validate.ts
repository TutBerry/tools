import { validators } from './validators.generated.js';
import { ContractError } from './errors';
export function validateResponse<T>(operation:string,status:number,body:unknown,requestId=''):T {
  const name=operation+':'+status;
  const validator=validators[name];
  if(!validator || !validator(body)) throw new ContractError(name,requestId);
  return body as T;
}
