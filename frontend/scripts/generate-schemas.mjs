import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { parse } from 'yaml';
const spec = parse(readFileSync(new URL('../../docs/api/openapi.yaml', import.meta.url), 'utf8'));
const components = spec.components.schemas;
const schemas = {};
for (const [path, methods] of Object.entries(spec.paths)) {
  for (const [method, operation] of Object.entries(methods)) {
    if (!operation.operationId) continue;
    for (const [status, response] of Object.entries(operation.responses)) {
      if (!status.startsWith('2')) continue;
      const schema = response.content?.['application/json']?.schema;
      if (schema) schemas[operation.operationId + ':' + status] = schema;
    }
  }
}
function normalize(value) {
  if (Array.isArray(value)) return value.map(normalize);
  if (!value || typeof value !== 'object') return value;
  return Object.fromEntries(Object.entries(value).map(([k,v])=>[k,k==='$ref' && typeof v==='string' ? v.replace('#/components/schemas/','#/definitions/') : normalize(v)]));
}
const generated = normalize({ definitions: components, schemas });
mkdirSync(new URL('../src/api/', import.meta.url), {recursive:true});
writeFileSync(new URL('../src/api/schemas.generated.json',import.meta.url), JSON.stringify(generated,null,2)+'\n');
