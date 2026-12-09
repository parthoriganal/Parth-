import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

const $=s=>document.querySelector(s);
const canvas=$('#scene');
let renderer;
try{renderer=new THREE.WebGLRenderer({canvas,antialias:true,powerPreference:'high-performance',preserveDrawingBuffer:true});}catch(e){$('#load-label').textContent='This film needs a browser with WebGL 2 enabled.';throw e;}
renderer.setPixelRatio(Math.min(devicePixelRatio,1.65));renderer.setSize(innerWidth,innerHeight);
renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;
renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.05;
const scene=new THREE.Scene();scene.background=new THREE.Color('#697683');scene.fog=new THREE.FogExp2('#737b83',.013);
const camera=new THREE.PerspectiveCamera(38,innerWidth/innerHeight,.1,480);
const composer=new EffectComposer(renderer);composer.addPass(new RenderPass(scene,camera));
const bloom=new UnrealBloomPass(new THREE.Vector2(innerWidth,innerHeight),.22,.5,1.1);composer.addPass(bloom);composer.addPass(new OutputPass());
scene.add(new THREE.HemisphereLight('#b6cce0','#5c4841',1.6));
const sun=new THREE.DirectionalLight('#ffd2a3',3.2);sun.position.set(-22,22,40);sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);Object.assign(sun.shadow.camera,{left:-20,right:20,top:24,bottom:-24,near:1,far:100});sun.shadow.bias=-.0003;sun.shadow.normalBias=.025;scene.add(sun);
const fill=new THREE.DirectionalLight('#b4d1ee',1.5);fill.position.set(12,9,-10);scene.add(fill);
const car=new THREE.Group();car.position.x=2.4;scene.add(car);
const street=new THREE.Group();scene.add(street);
const wheels=[],paintMaterials=[];
const boxGeo=new THREE.BoxGeometry(1,1,1);
const material=(c,props={})=>new THREE.MeshStandardMaterial({color:c,roughness:.76,...props});
const stone=material('#7d7a72'),dark=material('#232f36'),curbMat=material('#aaa69a'),brass=material('#6c6654',{metalness:.7,roughness:.3});
function box(parent,x,y,z,w,h,d,mat,shadow=false){let m=new THREE.Mesh(boxGeo,mat);m.position.set(x,y,z);m.scale.set(w,h,d);m.castShadow=shadow;m.receiveShadow=true;parent.add(m);return m;}
let seed=9173;function rand(){seed=(seed*1664525+1013904223)>>>0;return seed/4294967296;}
function canvasTexture(w,h,draw){let c=document.createElement('canvas');c.width=w;c.height=h;let ctx=c.getContext('2d');draw(ctx,w,h);let t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy());return t;}
const roadTex=canvasTexture(512,512,(c,w,h)=>{c.fillStyle='#50565b';c.fillRect(0,0,w,h);for(let i=0;i<65000;i++){let v=45+rand()*65;c.fillStyle=`rgba(${v},${v},${v},.25)`;c.fillRect(rand()*w,rand()*h,1+rand(),1+rand());}for(let i=0;i<8;i++){c.strokeStyle='#252d3322';c.beginPath();c.moveTo(rand()*w,0);c.lineTo(rand()*w,h);c.stroke();}});roadTex.wrapS=roadTex.wrapT=THREE.RepeatWrapping;roadTex.repeat.set(5,80);
const road= new THREE.Mesh(new THREE.PlaneGeometry(19,600),new THREE.MeshPhysicalMaterial({color:'#77818c',map:roadTex,roughness:.34,metalness:.32,clearcoat:.65,clearcoatRoughness:.24}));road.rotation.x=-Math.PI/2;road.position.y=-.035;road.receiveShadow=true;scene.add(road);
box(scene,0,-.25,0,180,.3,600,material('#555f65'));
// The sky is independent of the reflection map so the horizon can be art-directed.
const sky=new THREE.Mesh(new THREE.SphereGeometry(400,32,16),new THREE.ShaderMaterial({side:THREE.BackSide,depthWrite:false,uniforms:{top:{value:new THREE.Color('#243c59')},bottom:{value:new THREE.Color('#e4b498')}},vertexShader:'varying vec3 v; void main(){v=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);}',fragmentShader:'varying vec3 v; uniform vec3 top;uniform vec3 bottom;void main(){float h=normalize(v).y;gl_FragColor=vec4(mix(bottom,top,smoothstep(-0.06,0.75,h)),1.0);}'}));scene.add(sky);
const lineMat=material('#d9cdad',{roughness:.65});
const lane=new THREE.Group();scene.add(lane);
for(let z=-160;z<170;z+=9)box(lane,0,.003,z,.1,.008,3.6,lineMat);
for(let x of [-8.7,8.7])box(scene,x,.001,0,.1,.008,600,lineMat);
const windowTextures=[];
for(let variant=0;variant<5;variant++)windowTextures.push(canvasTexture(256,512,(c,w,h)=>{c.fillStyle=['#746e66','#616569','#8a7b6d','#646c71','#868078'][variant];c.fillRect(0,0,w,h);for(let row=0;row<10;row++){c.fillStyle='#333536';c.fillRect(0,row*51+48,w,3);for(let col=0;col<4;col++){let x=col*64+14,y=row*51+9,lit=rand()>.49;c.fillStyle='#343d43';c.fillRect(x-3,y-3,38,35);c.fillStyle=lit?['#f3c487','#dbac74','#b3bcc0'][Math.floor(rand()*3)]:'#273c4a';c.fillRect(x,y,32,29);c.fillStyle='#3b3d3c';c.fillRect(x+15,y,2,29);c.fillRect(x,y+14,32,2);if(lit){c.fillStyle='#423c3655';c.fillRect(x,y,8,29);}}}}));
const facades=windowTextures.map(t=>new THREE.MeshStandardMaterial({map:t,roughness:.85,emissiveMap:t,emissive:'#ffc591',emissiveIntensity:.2}));
function sign(text,bg='#283d3e',fg='#e7c9a0'){let t=canvasTexture(512,96,c=>{c.fillStyle=bg;c.fillRect(0,0,512,96);c.strokeStyle=fg;c.strokeRect(8,8,496,80);c.fillStyle=fg;c.font='27px Georgia';c.textAlign='center';c.fillText(text,256,58);});return new THREE.MeshStandardMaterial({map:t,emissiveMap:t,emissive:'#f6caa0',emissiveIntensity:.7,roughness:.7});}
const signs=['CAFÉ MINUIT','ATELIER  /  1975','LIBRAIRIE','HOTEL AMBASSADE','BOTANICA','STUDIO NO. 9'].map(t=>sign(t));
const glass=material('#203a45',{metalness:.45,roughness:.23,emissive:'#c48e50',emissiveIntensity:.1});
const lampGlow=material('#ffdda4',{emissive:'#ffbf70',emissiveIntensity:3});
const trunkGeo=new THREE.CylinderGeometry(.12,.18,3.8,6),leafGeo=new THREE.IcosahedronGeometry(1,1);
const leaves=[material('#36443b'),material('#465347'),material('#535a43')];
function tree(parent,x,z){let t=new THREE.Mesh(trunkGeo,material('#554c42'));t.position.set(x,2,z);parent.add(t);for(let i=0;i<4;i++){let l=new THREE.Mesh(leafGeo,leaves[i%3]);l.position.set(x+(rand()-.5)*1.3,4.1+rand()*1.2,z+(rand()-.5)*1.3);l.scale.set(1.1+rand()*.5,1.5,1.2);l.castShadow=true;parent.add(l);}box(parent,x,.2,z,1.7,.4,1.7,dark);}
const segments=[];const segmentLength=40,count=8,total=count*segmentLength;
for(let k=0;k<count;k++){
 const g=new THREE.Group();g.position.z=k*segmentLength-160;street.add(g);segments.push(g);
 for(let side of [-1,1]){
  box(g,side*11,.1,0,4,.25,40,stone);box(g,side*9.05,.08,0,.18,.25,40,curbMat);
  for(let j=0;j<4;j++){
   let z=j*10-15,h=12+Math.floor(rand()*6)*3,x=side*(17+rand()*1.5),w=7+rand()*2;
   let face=facades[Math.floor(rand()*facades.length)];box(g,x,h/2+3,z,w,h,9.7,face,true);
   box(g,x,2,z,w+.12,4,9.7,material(['#55514d','#6b675f','#494c4c'][j%3]),true);
   box(g,x,h+3.15,z,w+.4,.35,10,curbMat);box(g,x,4.1,z,w+.3,.22,10,curbMat);
   const front=side*(Math.abs(x)-w/2-.035);
   for(let door of [-2.9,0,2.9]){box(g,front,1.8,z+door,.055,2.9,2.3,glass);box(g,front-side*.04,1.8,z+door,.07,.06,2.3,brass);}
   // Road-facing signs: thin boxes use the same texture on every face.
   let s=box(g,front-side*.12,3.45,z,.16,.64,7.8,signs[(k+j)%signs.length]);s.rotation.y=Math.PI/2;
   // Place readable sign as a plane on each street-facing facade.
   g.remove(s);const p=new THREE.Mesh(new THREE.PlaneGeometry(7.5,.8),signs[(k+j)%signs.length]);p.position.set(front-side*.1,3.45,z);p.rotation.y=-side*Math.PI/2;g.add(p);
   let awning=box(g,front-side*.65,2.85,z,1.35,.12,8.2,material(j%2?'#6d584d':'#344d49'));awning.rotation.z=side*.13;
   for(let zz of [-4.7,4.7])box(g,front-side*.08,2,z+zz,.2,4,.25,curbMat);
  }
  for(let z of [-10,10]){
   tree(g,side*10.8,z+2);
   box(g,side*9.7,3.1,z,.11,6.2,.11,dark);box(g,side*9.15,6.2,z,1.2,.1,.15,dark);box(g,side*8.65,6.12,z,.6,.08,.32,lampGlow);
   // Subtle glowing pools suggest warm light without dozens of shadow lights.
   const pool=new THREE.Mesh(new THREE.PlaneGeometry(4,7),new THREE.MeshBasicMaterial({color:'#dba86b',transparent:true,opacity:.008,depthWrite:false}));pool.rotation.x=-Math.PI/2;pool.position.set(side*7.7,.012,z);g.add(pool);
   box(g,side*11,.6,z-3,1.2,1.2,.7,dark);
  }
 }
}
// Distant skyline adds depth beyond the repeated street blocks.
for(let i=0;i<45;i++){let h=12+rand()*60;box(scene,(rand()-.5)*240,h/2,-185-rand()*80,8+rand()*15,h,12,material('#64707b'));}
// Contact shadow is attached to the car, separate from the model's baked plane.
const shadowTex=canvasTexture(128,256,(c,w,h)=>{let grad=c.createRadialGradient(w/2,h/2,5,w/2,h/2,h/2);grad.addColorStop(0,'rgba(0,0,0,.75)');grad.addColorStop(.5,'rgba(0,0,0,.45)');grad.addColorStop(1,'rgba(0,0,0,0)');c.fillStyle=grad;c.fillRect(0,0,w,h);});
const contact=new THREE.Mesh(new THREE.PlaneGeometry(3.7,6.8),new THREE.MeshBasicMaterial({map:shadowTex,transparent:true,depthWrite:false}));contact.rotation.x=-Math.PI/2;contact.position.y=.018;car.add(contact);
const headlights=[];
for(let x of [-.65,.65]){
 const light=new THREE.SpotLight('#ffe4b8',20,25,.36,.7,1.5);light.position.set(x,.73,2.26);light.target.position.set(x,.02,18);car.add(light,light.target);headlights.push(light);
 let glow=new THREE.Mesh(new THREE.CircleGeometry(.13,24),lampGlow);glow.position.set(x,.81,2.32);car.add(glow);
 const rear=new THREE.Mesh(new THREE.PlaneGeometry(.4,.07),material('#9f2418',{emissive:'#fa2916',emissiveIntensity:1.6}));rear.position.set(x,.6,-2.16);rear.rotation.y=Math.PI;car.add(rear);
}
const manager=new THREE.LoadingManager();manager.onProgress=(u,n,t)=>{$('#progress').style.width=`${Math.round(n/t*95)}%`;};
let ready=false;
async function load(){
 try{
  const hdr=await new HDRLoader(manager).loadAsync('/environment/venice-sunset.hdr');hdr.mapping=THREE.EquirectangularReflectionMapping;scene.environment=hdr;scene.environmentIntensity=.65;
  $('#load-label').textContent='Uncovering the 930 Turbo…';
  const loader=new GLTFLoader(manager).setMeshoptDecoder(MeshoptDecoder);
  const gltf=await loader.loadAsync('/models/porsche-930-web.glb',e=>{if(e.total)$('#progress').style.width=`${20+e.loaded/e.total*70}%`;});
  const model=gltf.scene;car.add(model);model.updateMatrixWorld(true);
  const parts=[];model.traverse(o=>{if(o.isMesh)parts.push(o);});
  for(const m of parts){
   const name=m.material.name;
   if(m.name==='Object_140'){m.visible=false;continue;}
   m.castShadow=true;m.receiveShadow=false;
   if(name==='paint'){m.material=new THREE.MeshPhysicalMaterial({color:'#8f1824',metalness:.55,roughness:.23,clearcoat:1,clearcoatRoughness:.14});paintMaterials.push(m.material);}
   if(name==='coat')m.visible=false;
   if(name==='glass'){m.material=new THREE.MeshPhysicalMaterial({color:'#61757c',metalness:.15,roughness:.1,transparent:true,opacity:.48,envMapIntensity:1.5,depthWrite:false});}
   if(name==='930_chromes'){m.material.metalness=.9;m.material.roughness=.2;}
   if(name==='930_tire'){m.material.color.set('#343637');m.material.roughness=.9;}
  }
  // Reparent the four complete rim + tire assemblies to world-aligned axle pivots.
  for(const [rim,tire] of [['Object_8','Object_9'],['Object_11','Object_12'],['Object_88','Object_89'],['Object_117','Object_118']]){
   const r=model.getObjectByName(rim),t=model.getObjectByName(tire);if(!r||!t)continue;
   const bounds=new THREE.Box3().setFromObject(t),center=bounds.getCenter(new THREE.Vector3());car.worldToLocal(center);
   const pivot=new THREE.Group();pivot.position.copy(center);car.add(pivot);pivot.attach(r);pivot.attach(t);wheels.push(pivot);
  }
  ready=true;$('#progress').style.width='100%';$('#load-label').textContent='The street is yours.';
  renderer.compile(scene,camera);setTimeout(()=>$('#loading').classList.add('hidden'),350);
  window.__film={ready:true,wheels:wheels.length,meshes:parts.length};
 }catch(e){console.error(e);$('#load-label').textContent='Could not load the film. Please reload to try again.';$('#progress').style.background='#c86e5b';}
}
let cameraSnap=true;
let elapsed=0,last=performance.now(),playing=!matchMedia('(prefers-reduced-motion: reduce)').matches,mode=0,travel=0;
const cameraPos=new THREE.Vector3(10.5,3.1,11),target=new THREE.Vector3(),desired=new THREE.Vector3();
const shots=[{p:[7.6,2.4,8.5],t:[0,.8,.1]},{p:[-6,3.5,-10.5],t:[0,.8,2]},{p:[11,1.9,1],t:[0,.7,.2]}];
function selectCamera(n){mode=n;cameraSnap=true;document.querySelectorAll('[data-camera]').forEach(b=>b.classList.toggle('active',Number(b.dataset.camera)===n));$('#view-name').textContent=['TRACKING SHOT','CHASE CAMERA','SIDE PROFILE','DIRECTOR’S CUT'][n];}
function togglePlay(){playing=!playing;$('#play').textContent=playing?'Ⅱ':'▶';$('#play').setAttribute('aria-label',playing?'Pause animation':'Play animation');if(audioCtx)audioCtx[playing&&soundOn?'resume':'suspend']();}
if(!playing){$('#play').textContent='▶';$('#play').setAttribute('aria-label','Play animation');}
function animate(now){requestAnimationFrame(animate);const dt=Math.min((now-last)/1000,.05);last=now;
 if(ready&&playing){elapsed+=dt;const speed=13.3+Math.sin(elapsed*.25)*.8;travel+=speed*dt;
  for(let i=0;i<segments.length;i++)segments[i].position.z=THREE.MathUtils.euclideanModulo(i*segmentLength-travel+160,total)-160;
  lane.position.z=-travel%9;roadTex.offset.y=travel/600*80;
  for(const w of wheels)w.rotation.x+=speed/.48*dt;
  car.position.y=.035+Math.sin(elapsed*8)*.003;car.rotation.z=Math.sin(elapsed*.5)*.003;
  $('#speed-readout').textContent=Math.round(speed*3.6);$('#time').textContent=`${String(Math.floor(elapsed/60)).padStart(2,'0')}:${String(Math.floor(elapsed%60)).padStart(2,'0')}`;$('#film-progress').style.width=`${elapsed%60/60*100}%`;
 }
 const index=mode===3?Math.floor(elapsed/9)%3:mode;const shot=shots[index];
 desired.set(...shot.p).add(car.position);if(innerWidth<850){desired.set(index===2?-4.2:4.2,6.2,index===1?-25:25).add(car.position);}
 if(cameraSnap){cameraPos.copy(desired);cameraSnap=false;}else cameraPos.lerp(desired,1-Math.exp(-dt*3));camera.position.copy(cameraPos);
 target.set(...shot.t).add(car.position);if(innerWidth<850){target.y+=3.1;}else if(index===0){target.x-=2.2;}
 camera.lookAt(target);composer.render();
}
camera.position.copy(cameraPos);camera.lookAt(0,.8,0);requestAnimationFrame(animate);load();
window.addEventListener('resize',()=>{cameraSnap=true;camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();renderer.setSize(innerWidth,innerHeight);composer.setSize(innerWidth,innerHeight);});
$('#play').onclick=togglePlay;document.querySelectorAll('[data-camera]').forEach(b=>b.onclick=()=>selectCamera(Number(b.dataset.camera)));
document.querySelectorAll('[data-color]').forEach(b=>b.onclick=()=>{paintMaterials.forEach(m=>m.color.set(b.dataset.color));document.querySelectorAll('[data-color]').forEach(e=>e.classList.toggle('selected',e===b));});
$('#credits-open').onclick=()=>$('#credits').showModal();$('#credits-close').onclick=()=>$('#credits').close();
$('#fullscreen').onclick=async()=>{try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen();}catch{notify('Fullscreen is not available in this embedded preview.');}};
document.addEventListener('keydown',e=>{if($('#credits').open||e.target.tagName==='BUTTON')return;if(e.code==='Space'){e.preventDefault();togglePlay();}if(/^[1-4]$/.test(e.key))selectCamera(Number(e.key)-1);});
let noticeTimer;function notify(text){$('#notice').textContent=text;$('#notice').style.display='block';clearTimeout(noticeTimer);noticeTimer=setTimeout(()=>$('#notice').style.display='none',5000);}
// Three harmonics + filtered noise: an intentionally restrained synthesized engine bed.
let audioCtx,soundOn=false;
$('#sound').onclick=async()=>{try{if(!audioCtx){audioCtx=new AudioContext();const master=audioCtx.createGain();master.gain.value=.035;master.connect(audioCtx.destination);for(const [f,g] of [[79,1],[158,.35],[237,.13]]){const o=audioCtx.createOscillator(),gain=audioCtx.createGain();o.type='sawtooth';o.frequency.value=f;gain.gain.value=g;const filter=audioCtx.createBiquadFilter();filter.type='lowpass';filter.frequency.value=380;o.connect(gain).connect(filter).connect(master);o.start();}const noise=audioCtx.createBuffer(1,audioCtx.sampleRate*2,audioCtx.sampleRate),data=noise.getChannelData(0);for(let i=0;i<data.length;i++)data[i]=(Math.random()*2-1)*.3;const source=audioCtx.createBufferSource();source.buffer=noise;source.loop=true;const low=audioCtx.createBiquadFilter();low.frequency.value=650;source.connect(low).connect(master);source.start();}soundOn=!soundOn;await audioCtx[soundOn&&playing?'resume':'suspend']();$('#sound').textContent=soundOn?'SOUND ON':'SOUND OFF';}catch{notify('Audio is not available in this browser.');}};
let recording=false;
$('#capture').onclick=()=>{
 if(recording||!ready)return;
 if(!canvas.captureStream||!window.MediaRecorder){notify('This browser does not support video capture. Try Chrome or Firefox.');return;}
 const type=['video/webm;codecs=vp9','video/webm;codecs=vp8','video/webm'].find(t=>MediaRecorder.isTypeSupported(t));
 if(!type){notify('WebM recording is not supported in this browser.');return;}
 if(!playing)togglePlay();const stream=canvas.captureStream(30),chunks=[];let recorder;
 try{recorder=new MediaRecorder(stream,{mimeType:type,videoBitsPerSecond:10000000});}catch{stream.getTracks().forEach(t=>t.stop());notify('Video capture could not start.');return;}
 recording=true;$('#capture').textContent='REC ● 20s';notify('Recording 20 seconds of the 3D scene (without interface or audio)…');
 recorder.ondataavailable=e=>{if(e.data.size)chunks.push(e.data);};recorder.onstop=()=>{stream.getTracks().forEach(t=>t.stop());let url=URL.createObjectURL(new Blob(chunks,{type}));const a=document.createElement('a');a.href=url;a.download='after-hours-porsche-911.webm';a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);recording=false;$('#capture').textContent='RECORD ↗';notify('Your film is ready. Keep the model attribution when sharing.');};
 recorder.start();setTimeout(()=>recorder.stop(),20000);
};
