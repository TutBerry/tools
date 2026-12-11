import Ajv, { type ValidateFunction } from 'ajv';
import addFormats from 'ajv-formats';
import generated from './schemas.generated.json';
import { ContractError } from './errors';
const ajv = new Ajv({allErrors:true,strict:false});
addFormats(ajv);
const validators = new Map<string, ValidateFunction>();
export function validateResponse<T>(operation:string,status:number,body:unknown,requestId=''):T {
  const name=operation+':'+status;
  const schema=(generated.schemas as Record<string,object>)[name];
  if (!schema) throw new ContractError(name,requestId);
  let validator=validators.get(name);
  if(!validator){validator=ajv.compile({...schema,definitions:generated.definitions});validators.set(name,validator);}
  if(!validator(body)) throw new ContractError(name,requestId);
  return body as T;
}
