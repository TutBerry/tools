import tseslint from 'typescript-eslint';
export default tseslint.config({ignores:['dist/**','node_modules/**','src/api/schemas.generated.json','src/api/validators.generated.js']},...tseslint.configs.recommended);
