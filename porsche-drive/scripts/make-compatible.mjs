// Optional one-off tool: install @gltf-transform/{core,extensions,functions},
// meshoptimizer, sharp and gltf-validator with --no-save --package-lock=false.
import {NodeIO} from '@gltf-transform/core';
import {ALL_EXTENSIONS} from '@gltf-transform/extensions';
import {dequantize,prune} from '@gltf-transform/functions';
import {MeshoptDecoder} from 'meshoptimizer';
import sharp from 'sharp';
import fs from 'node:fs/promises';
import validator from 'gltf-validator';

await MeshoptDecoder.ready;
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.decoder':MeshoptDecoder});
const doc=await io.read(new URL('../public/models/porsche-930-web.glb',import.meta.url).pathname);
// Avoid requiring geometry decoders or quantized attribute support in viewers.
for(const ext of [...doc.getRoot().listExtensionsUsed()]){
 if(['EXT_meshopt_compression','KHR_draco_mesh_compression'].includes(ext.extensionName))ext.dispose();
}
await doc.transform(dequantize());
// Use core glTF metallic/roughness materials, without optional material extensions.
for(const ext of [...doc.getRoot().listExtensionsUsed()]){
 if(ext.extensionName.startsWith('KHR_materials_'))ext.dispose();
}
for(const node of [...doc.getRoot().listNodes()]){
 if(['Object_32','Object_140'].includes(node.getName()))node.dispose();
}
for(const material of doc.getRoot().listMaterials()){
 if(material.getName()==='paint')material.setBaseColorFactor([0.2747,0.0091,0.0176,1]).setMetallicFactor(.55).setRoughnessFactor(.28);
}
// Decode all nonstandard texture formats and embed plain PNGs.
for(const texture of doc.getRoot().listTextures()){
 if(!['image/png','image/jpeg'].includes(texture.getMimeType())){
  texture.setImage(new Uint8Array(await sharp(texture.getImage()).png().toBuffer()));
  texture.setMimeType('image/png');
 }
}
for(const ext of [...doc.getRoot().listExtensionsUsed()]){
 if(['EXT_texture_webp','EXT_texture_avif','KHR_texture_basisu'].includes(ext.extensionName))ext.dispose();
}
await doc.transform(prune());
const out=new URL('../downloads/porsche-911-compatible.glb',import.meta.url);
await io.write(out.pathname,doc);
const bytes=await fs.readFile(out);
const report=await validator.validateBytes(new Uint8Array(bytes),{maxIssues:100});
console.log(JSON.stringify({sizeMB:bytes.length/1e6,errors:report.issues.numErrors,warnings:report.issues.numWarnings,issues:report.issues.messages},null,2));
if(report.issues.numErrors)throw Error('GLB validation failed');
const j=JSON.parse(bytes.subarray(20,20+bytes.readUInt32LE(12)));
if(j.extensionsRequired?.some(x=>/meshopt|draco|quantization|webp|basisu|avif/i.test(x)))throw Error('Unexpected required compression extension');
console.log('Required extensions:',j.extensionsRequired||[]);
console.log('Textures:',[...new Set(j.images.map(i=>i.mimeType))]);
