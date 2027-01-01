import {build} from '/home/user/sito/node_modules/esbuild/lib/main.js';
await build({entryPoints: ['main.js'], bundle: true, outfile: 'b.js', format: 'iife', alias: {'@site': '/home/user/sito_neon/src', three: '/home/user/sito/node_modules/three'}, loader: {'.json': 'json'}, logLevel: 'warning'});
