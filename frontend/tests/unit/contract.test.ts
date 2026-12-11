import {describe,it,expect} from 'vitest';
import { validateResponse } from '../../src/api/validate';
import { ContractError } from '../../src/api/errors';
describe('OpenAPI runtime validation',()=>{
  it('accepts empty search result',()=>expect(validateResponse('searchListings',200,{items:[],limit:20})).toEqual({items:[],limit:20}));
  it('rejects renamed required field',()=>expect(()=>validateResponse('searchListings',200,{results:[],limit:20})).toThrow(ContractError));
  it('rejects missing token',()=>expect(()=>validateResponse('obtainAccessToken',200,{access_token:'a',token_type:'Bearer',expires_in:900})).toThrow(ContractError));
});
