import { defineConfig } from 'vite';
import { fileURLToPath } from 'node:url';
export default defineConfig({root:fileURLToPath(new URL('.',import.meta.url)),server:{host:'0.0.0.0',port:5180,allowedHosts:true},build:{outDir:'../dist/porsche-drive',emptyOutDir:true},preview:{host:'0.0.0.0',allowedHosts:true}});
