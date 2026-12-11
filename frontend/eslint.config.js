import tseslint from 'typescript-eslint';
export default tseslint.config({ignores:['dist/**','node_modules/**','src/api/schemas.generated.json']},...tseslint.configs.recommended);
