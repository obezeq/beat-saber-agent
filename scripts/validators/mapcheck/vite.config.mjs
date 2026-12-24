import { defineConfig } from 'vite';
import { fileURLToPath } from 'node:url';
export default defineConfig({
   root: fileURLToPath(new URL('..', import.meta.url)),
   configFile: false,
   publicDir: false,
   ssr: { noExternal: true },
   build: {
      ssr: fileURLToPath(new URL('./cli.ts', import.meta.url)),
      outDir: 'headless/dist',
      emptyOutDir: true,
      minify: false,
      target: 'node22',
      rollupOptions: { output: { entryFileNames: 'mapcheck-cli.mjs', format: 'es' } },
   },
});
