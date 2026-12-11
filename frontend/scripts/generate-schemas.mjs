import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { parse } from 'yaml';
import Ajv from 'ajv';
import addFormats from 'ajv-formats';
import standaloneCode from 'ajv/dist/standalone/index.js';
const spec = parse(readFileSync(new URL('../../docs/api/openapi.yaml', import.meta.url), 'utf8'));
const components = spec.components.schemas;
const schemas = {};
for (const methods of Object.values(spec.paths)) {
  for (const operation of Object.values(methods)) {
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

const ajv = new Ajv({ allErrors:true, strict:false, code:{source:true,esm:true} });
addFormats(ajv);
const exportsMap = {};
const names = {};
for (const [name, schema] of Object.entries(generated.schemas)) {
  const exportName = 'validate_' + name.replace(/[^a-zA-Z0-9_]/g,'_');
  ajv.addSchema({...schema,definitions:generated.definitions},name);
  exportsMap[exportName]=name;
  names[name]=exportName;
}
// Standalone generated code may reference CommonJS helpers from ajv-formats.
// Vite bundles these through a static import instead of runtime eval.
let code = standaloneCode(ajv,exportsMap);
const modules = [...new Set([...code.matchAll(/require\("([^"]+)"\)/g)].map(match=>match[1]))];
const imports = modules.map((module,index)=>'import helper'+index+' from '+JSON.stringify(module.endsWith('.js')?module:module+'.js')+';').join('\n');
for(const [index,module] of modules.entries())code=code.replaceAll('require('+JSON.stringify(module)+')','helper'+index);
writeFileSync(new URL('../src/api/validators.generated.js',import.meta.url),'// Generated from OpenAPI; do not edit.\n'+imports+'\n'+code+'\nexport const validators = {'+Object.entries(names).map(([name,value])=>JSON.stringify(name)+':'+value).join(',')+'};\n');
