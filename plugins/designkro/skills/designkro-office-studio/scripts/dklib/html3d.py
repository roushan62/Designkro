"""Self-contained browser 3D preview (three.js, no software install).

The client opens one HTML file and walks the floor.  Nothing to download, no
SketchUp licence, no plugin.  The file works offline except for the three.js
module, which is fetched from a CDN; a local copy can be dropped next to the
file and referenced instead (see docs/WEB-3D.md).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from . import io_utils as io
from .model import build_model

HTML_TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1">
<title>__TITLE__ — 3D preview</title>
<style>
  :root{--ink:#f4f0e8;--muted:#a7a199;--accent:#c8a96a;--panel:rgba(13,14,15,.82);--line:rgba(200,169,106,.28)}
  *{box-sizing:border-box}
  html,body{margin:0;height:100%;overflow:hidden;background:#0d0e0f;color:var(--ink);font-family:Arial,Helvetica,sans-serif}
  #app{position:fixed;inset:0}
  canvas{display:block}
  .panel{position:absolute;background:var(--panel);backdrop-filter:blur(10px);border:1px solid rgba(255,255,255,.08);border-radius:10px}
  #title{left:18px;top:16px;padding:14px 18px;max-width:330px}
  #title h1{font-family:Georgia,serif;font-size:18px;font-weight:400;margin:0 0 4px}
  #title p{margin:0;font-size:11px;color:var(--muted);letter-spacing:.06em;text-transform:uppercase}
  #title .tag{color:var(--accent);margin-top:8px;text-transform:none;letter-spacing:0;font-size:11.5px;line-height:1.4}
  #tools{right:18px;top:16px;padding:10px;display:flex;flex-direction:column;gap:6px;width:186px}
  #tools button{background:transparent;border:1px solid rgba(255,255,255,.12);color:var(--ink);font-size:11.5px;padding:8px 10px;border-radius:6px;cursor:pointer;text-align:left;transition:.15s}
  #tools button:hover{border-color:var(--accent);color:var(--accent)}
  #tools button.on{background:rgba(200,169,106,.16);border-color:var(--accent);color:var(--accent)}
  #tools .sep{height:1px;background:rgba(255,255,255,.1);margin:4px 0}
  #tools .lbl{font-size:9px;letter-spacing:.16em;color:#7d7972;text-transform:uppercase;padding:2px 2px 0}
  #rooms{left:18px;bottom:18px;max-height:38vh;width:250px;overflow:auto;padding:10px}
  #rooms h2{font-size:9px;letter-spacing:.16em;color:#7d7972;text-transform:uppercase;margin:0 0 8px 4px}
  #rooms .room{display:flex;justify-content:space-between;gap:8px;padding:6px 8px;border-radius:5px;font-size:11.5px;cursor:pointer;color:var(--muted)}
  #rooms .room:hover{background:rgba(255,255,255,.06);color:var(--ink)}
  #rooms .room.sel{background:rgba(200,169,106,.18);color:var(--accent)}
  #rooms .room span:last-child{color:#7d7972;font-size:10px;white-space:nowrap}
  #info{right:18px;bottom:18px;width:270px;padding:14px 16px;display:none}
  #info.on{display:block}
  #info h3{font-family:Georgia,serif;font-size:16px;font-weight:400;margin:0 0 2px}
  #info .meta{font-size:10px;letter-spacing:.08em;text-transform:uppercase;color:var(--accent);margin-bottom:8px}
  #info p{font-size:11.5px;line-height:1.5;color:var(--muted);margin:0 0 8px}
  #info .kv{display:flex;justify-content:space-between;font-size:11px;border-top:1px solid rgba(255,255,255,.08);padding:5px 0;color:var(--muted)}
  #info .kv b{color:var(--ink);font-weight:400}
  #info .close{position:absolute;right:10px;top:8px;background:none;border:0;color:#7d7972;cursor:pointer;font-size:16px}
  .label{position:absolute;transform:translate(-50%,-50%);pointer-events:none;font-size:10px;color:#1b1b1b;background:rgba(244,240,232,.86);padding:2px 6px;border-radius:3px;white-space:nowrap;letter-spacing:.02em;box-shadow:0 1px 4px rgba(0,0,0,.25)}
  .label b{font-weight:700}
  .label i{font-style:normal;color:#6b665e;margin-left:4px}
  #hint{position:absolute;left:50%;bottom:16px;transform:translateX(-50%);font-size:10px;color:#6f6b64;letter-spacing:.08em;text-transform:uppercase;pointer-events:none}
  #loader{position:absolute;inset:0;background:#0d0e0f;display:flex;align-items:center;justify-content:center;flex-direction:column;gap:14px;z-index:50;transition:opacity .5s}
  #loader .bar{width:180px;height:2px;background:#222;overflow:hidden}
  #loader .bar i{display:block;height:100%;width:40%;background:var(--accent);animation:s 1.1s infinite ease-in-out}
  @keyframes s{0%{transform:translateX(-100%)}100%{transform:translateX(350%)}}
  #loader p{font-size:11px;letter-spacing:.2em;text-transform:uppercase;color:#7d7972;margin:0}
  #err{position:absolute;inset:0;display:none;align-items:center;justify-content:center;padding:40px;text-align:center;background:#0d0e0f;z-index:60}
  #err div{max-width:460px} #err h2{font-family:Georgia,serif;font-weight:400} #err p{color:var(--muted);font-size:13px;line-height:1.6}
  @media(max-width:760px){
    #rooms{display:none} #info{left:12px;right:12px;bottom:12px;width:auto}
    #tools{width:150px;top:auto;bottom:12px;right:12px} #title{max-width:200px;padding:10px 12px}
    #title h1{font-size:14px} #hint{display:none}
  }
</style>
</head>
<body>
<div id="app"></div>

<div id="title" class="panel">
  <h1>__TITLE__</h1>
  <p>__CLIENT__ · 3D design intent</p>
  <div class="tag">__STYLE__</div>
</div>

<div id="tools" class="panel">
  <div class="lbl">View</div>
  <button data-act="hero" class="on">Hero view</button>
  <button data-act="plan">Plan view</button>
  <button data-act="entry">Entry view</button>
  <div class="sep"></div>
  <div class="lbl">Layers</div>
  <button data-act="labels" class="on">Room labels</button>
  <button data-act="ceiling">Ceiling</button>
  <button data-act="cutaway">Cutaway walls</button>
  <button data-act="night">Night lighting</button>
  <div class="sep"></div>
  <button data-act="shot">Save screenshot</button>
</div>

<div id="rooms" class="panel"><h2>Spaces</h2><div id="roomlist"></div></div>
<div id="info" class="panel"><button class="close" data-act="closeinfo">×</button><h3 id="iname"></h3><div class="meta" id="imeta"></div><p id="idesc"></p><div id="ikv"></div></div>
<div id="hint">drag to orbit · scroll to zoom · right-drag to pan · click a room</div>
<div id="loader"><div class="bar"><i></i></div><p>Building the floor</p></div>
<div id="err"><div><h2>3D preview could not load</h2><p>This file needs an internet connection the first time it is opened, to fetch the three.js library. Reconnect and reload, or use the bundled offline copy described in the README.</p></div></div>

<script type="importmap">
{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js","three/addons/":"https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/"}}
</script>
<script type="module">
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const MODEL = __MODEL__;
const COLORS = __COLORS__;

let scene, camera, renderer, controls, sun, hemi, ambient, interiorLights = [];
let roomGroup, furnGroup, wallGroup, ceilGroup, labelGroup;
let labels = [], rooms = [], selected = null;
let state = { labels: true, ceiling: false, cutaway: false, night: false };
const clock = new THREE.Clock();

function init(){
  scene = new THREE.Scene();
  scene.background = new THREE.Color(0x0d0e0f);
  scene.fog = new THREE.Fog(0x0d0e0f, 120, 320);

  const W = window.innerWidth, H = window.innerHeight;
  camera = new THREE.PerspectiveCamera(45, W/H, 0.1, 2000);
  camera.position.set(...MODEL.camera.start);

  renderer = new THREE.WebGLRenderer({antialias:true, preserveDrawingBuffer:true});
  renderer.setSize(W,H);
  renderer.setPixelRatio(Math.min(devicePixelRatio,2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  document.getElementById('app').appendChild(renderer.domElement);

  controls = new OrbitControls(camera, renderer.domElement);
  controls.target.set(...MODEL.camera.target);
  controls.enableDamping = true;
  controls.dampingFactor = 0.06;
  controls.maxPolarAngle = Math.PI * 0.495;
  controls.minDistance = 2;
  controls.maxDistance = 260;
  controls.update();

  hemi = new THREE.HemisphereLight(0xdfe8f0, 0x4a443c, 0.75); scene.add(hemi);
  ambient = new THREE.AmbientLight(0xffffff, 0.18); scene.add(ambient);
  sun = new THREE.DirectionalLight(0xfff2dd, 2.4);
  sun.position.set(MODEL.shell.w*0.8, 42, MODEL.shell.d*1.4);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048,2048);
  const d = Math.max(MODEL.shell.w, MODEL.shell.d) * 0.9;
  sun.shadow.camera.left = -d; sun.shadow.camera.right = d;
  sun.shadow.camera.top = d; sun.shadow.camera.bottom = -d;
  sun.shadow.camera.far = 260; sun.shadow.bias = -0.0006;
  scene.add(sun);

  scene.environment = makeEnv();

  roomGroup = new THREE.Group(); furnGroup = new THREE.Group();
  wallGroup = new THREE.Group(); ceilGroup = new THREE.Group(); labelGroup = new THREE.Group();
  scene.add(roomGroup, wallGroup, furnGroup, ceilGroup, labelGroup);

  buildFloor();
  MODEL.rooms.forEach(buildRoom);
  MODEL.furniture.forEach(buildFurniture);
  buildCeiling();

  buildRoomList();
  bindUI();
  addEventListener('resize', onResize);
  renderer.domElement.addEventListener('pointerdown', onPick);

  setTimeout(()=>{ const l=document.getElementById('loader'); l.style.opacity=0; setTimeout(()=>l.remove(),500); }, 350);
  animate();
}

function makeEnv(){
  const c = document.createElement('canvas'); c.width = 512; c.height = 256;
  const g = c.getContext('2d');
  const grad = g.createLinearGradient(0,0,0,256);
  grad.addColorStop(0,'#cfe0ee'); grad.addColorStop(0.48,'#e8e2d6'); grad.addColorStop(0.52,'#8a8073'); grad.addColorStop(1,'#3a352f');
  g.fillStyle = grad; g.fillRect(0,0,512,256);
  const tex = new THREE.CanvasTexture(c);
  tex.mapping = THREE.EquirectangularReflectionMapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

/* ---------------- procedural materials ---------------- */
const texCache = {};
function texture(kind, base){
  const key = kind + base;
  if (texCache[key]) return texCache[key];
  const s = 256, c = document.createElement('canvas'); c.width = c.height = s;
  const g = c.getContext('2d');
  g.fillStyle = base; g.fillRect(0,0,s,s);
  if (kind === 'wood') {
    for (let i=0;i<70;i++){
      const y = Math.random()*s;
      g.strokeStyle = `rgba(60,38,20,${0.03+Math.random()*0.10})`;
      g.lineWidth = 0.6 + Math.random()*1.8;
      g.beginPath();
      for (let x=0;x<=s;x+=8) g.lineTo(x, y + Math.sin((x/s)*6.28*(1+Math.random()*0.3)+i)*3);
      g.stroke();
    }
  } else if (kind === 'concrete') {
    for (let i=0;i<9000;i++){
      g.fillStyle = `rgba(0,0,0,${Math.random()*0.06})`;
      g.fillRect(Math.random()*s, Math.random()*s, 1.4, 1.4);
    }
    for (let i=0;i<40;i++){
      g.strokeStyle = `rgba(255,255,255,${Math.random()*0.05})`;
      g.beginPath(); g.moveTo(Math.random()*s, Math.random()*s); g.lineTo(Math.random()*s, Math.random()*s); g.stroke();
    }
  } else if (kind === 'carpet') {
    for (let i=0;i<12000;i++){
      g.fillStyle = `rgba(0,0,0,${Math.random()*0.08})`;
      g.fillRect(Math.random()*s, Math.random()*s, 1, 1);
    }
  } else if (kind === 'fabric') {
    for (let y=0;y<s;y+=3) for (let x=0;x<s;x+=3){
      g.fillStyle = `rgba(0,0,0,${0.02+Math.random()*0.06})`;
      g.fillRect(x,y,2,2);
    }
  } else if (kind === 'metal') {
    for (let y=0;y<s;y+=1){
      g.fillStyle = `rgba(255,255,255,${Math.random()*0.05})`;
      g.fillRect(0,y,s,1);
    }
  }
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(2,2);
  t.colorSpace = THREE.SRGBColorSpace;
  texCache[key] = t;
  return t;
}
function mat(color, rough=0.7, metal=0.0, kind=null){
  const m = new THREE.MeshStandardMaterial({color, roughness:rough, metalness:metal});
  if (kind) { m.map = texture(kind, color); m.map.repeat.set(2,2); }
  return m;
}
const M = {
  wood: mat('#a97c4e', 0.55, 0, 'wood'),
  woodDark: mat('#6b4a32', 0.5, 0, 'wood'),
  woodLight: mat('#c9b79c', 0.6, 0, 'wood'),
  concrete: mat('#b9b3a8', 0.9, 0, 'concrete'),
  carpet: mat('#8f8a80', 0.98, 0, 'carpet'),
  carpetDark: mat('#5f5b55', 0.98, 0, 'carpet'),
  fabric: mat('#6e6a5e', 0.95, 0, 'fabric'),
  fabricGreen: mat('#6e7f5e', 0.95, 0, 'fabric'),
  fabricBlue: mat('#4a5a66', 0.95, 0, 'fabric'),
  leather: mat('#3a2c22', 0.55, 0),
  metal: mat('#3a3d40', 0.35, 0.8, 'metal'),
  metalLight: mat('#9aa0a4', 0.3, 0.85, 'metal'),
  white: mat('#e8e4dc', 0.6, 0),
  stone: mat('#cfc9be', 0.35, 0.05),
  glass: new THREE.MeshPhysicalMaterial({color:0xbfd4de, roughness:0.08, metalness:0, transmission:0.82, thickness:0.4, transparent:true, opacity:0.55, ior:1.45}),
  green: mat('#4f6b45', 0.9, 0),
  greenLight: mat('#7f9a6a', 0.9, 0),
  black: mat('#1b1c1e', 0.6, 0.1),
};

/* ---------------- geometry helpers ---------------- */
function box(w,h,d,material,x=0,y=0,z=0){
  const m = new THREE.Mesh(new THREE.BoxGeometry(w,h,d), material);
  m.position.set(x,y,z); m.castShadow = true; m.receiveShadow = true; return m;
}
function cyl(rt,rb,h,material,x=0,y=0,z=0,seg=16){
  const m = new THREE.Mesh(new THREE.CylinderGeometry(rt,rb,h,seg), material);
  m.position.set(x,y,z); m.castShadow = true; m.receiveShadow = true; return m;
}
function polyShape(poly){
  const s = new THREE.Shape();
  poly.forEach((p,i)=> i ? s.lineTo(p[0],p[1]) : s.moveTo(p[0],p[1]));
  s.closePath(); return s;
}
function roomCenter(poly){
  let x=0,y=0; poly.forEach(p=>{x+=p[0];y+=p[1]}); return [x/poly.length, y/poly.length];
}
function roomBBox(poly){
  const xs = poly.map(p=>p[0]), ys = poly.map(p=>p[1]);
  return {x0:Math.min(...xs), y0:Math.min(...ys), x1:Math.max(...xs), y1:Math.max(...ys)};
}

/* ---------------- build ---------------- */
function buildFloor(){
  const poly = MODEL.shell.polygon;
  const geo = new THREE.ShapeGeometry(polyShape(poly));
  geo.rotateX(-Math.PI/2);
  const m = new THREE.Mesh(geo, M.concrete);
  m.receiveShadow = true; m.position.y = 0;
  roomGroup.add(m);
  // ground plane for context
  const g = new THREE.Mesh(new THREE.PlaneGeometry(600,600), new THREE.MeshStandardMaterial({color:0x2a2926, roughness:1}));
  g.rotation.x = -Math.PI/2; g.position.y = -0.06; g.receiveShadow = true; scene.add(g);
  // slab edge
  const bb = roomBBox(poly);
  const edge = box(bb.x1-bb.x0+0.4, 0.25, bb.y1-bb.y0+0.4, M.concrete, (bb.x0+bb.x1)/2, -0.13, (bb.y0+bb.y1)/2);
  roomGroup.add(edge);
}

function buildRoom(r){
  const poly = r.polygon;
  const bb = roomBBox(poly);
  const color = COLORS[r.type] || '#c9c3b8';
  const isWet = r.type === 'washroom' || r.type === 'pantry';
  const floorMat = isWet ? M.stone : (r.type === 'workstation' || r.type === 'focus' ? M.carpet : M.woodLight);
  // floor finish inset
  const shape = new THREE.ShapeGeometry(polyShape(poly));
  shape.rotateX(-Math.PI/2);
  const floor = new THREE.Mesh(shape, floorMat);
  floor.position.y = 0.01; floor.receiveShadow = true; roomGroup.add(floor);

  // walls
  const h = r.height || 3.2, t = 0.12;
  for (let i=0;i<poly.length;i++){
    const a = poly[i], b = poly[(i+1)%poly.length];
    const dx = b[0]-a[0], dy = b[1]-a[1];
    const len = Math.hypot(dx,dy);
    if (len < 0.2) continue;
    const wall = box(len, h, t, M.white, (a[0]+b[0])/2, h/2, (a[1]+b[1])/2);
    wall.rotation.y = -Math.atan2(dy,dx);
    wallGroup.add(wall);
  }
  // windows on shell edges
  (r.windows||[]).forEach(side=>{
    const seg = windowSeg(bb, side);
    if (!seg) return;
    const len = Math.hypot(seg[2]-seg[0], seg[3]-seg[1]);
    const glass = box(len, h*0.62, 0.06, M.glass, (seg[0]+seg[2])/2, h*0.42, (seg[1]+seg[3])/2);
    glass.rotation.y = -Math.atan2(seg[3]-seg[1], seg[2]-seg[0]);
    roomGroup.add(glass);
    const frame = box(len, 0.08, 0.1, M.metal, (seg[0]+seg[2])/2, h*0.11, (seg[1]+seg[3])/2);
    frame.rotation.y = glass.rotation.y; roomGroup.add(frame);
  });
  // ceiling
  const ceil = new THREE.Mesh(shape.clone(), new THREE.MeshStandardMaterial({color:0xf2eee6, roughness:0.95, side:THREE.DoubleSide}));
  ceil.rotation.x = 0; ceil.position.y = h; ceil.receiveShadow = true; ceilGroup.add(ceil);

  // label
  const c = roomCenter(poly);
  const el = document.createElement('div'); el.className = 'label';
  el.innerHTML = `<b>${r.zone_id}</b> ${r.name}<i>${r.area_m2.toFixed(0)} m²</i>`;
  document.body.appendChild(el);
  labels.push({el, pos: new THREE.Vector3(c[0], 1.55, c[1]), room: r});

  // pick proxy
  const pick = new THREE.Mesh(shape.clone(), new THREE.MeshBasicMaterial({visible:false}));
  pick.position.y = 0.02; pick.userData.room = r; roomGroup.add(pick);
  r._pick = pick;
  rooms.push(r);
}

function windowSeg(bb, side){
  const s = (side||'').toUpperCase();
  if (s.startsWith('N')) return [bb.x0, bb.y1, bb.x1, bb.y1];
  if (s.startsWith('S')) return [bb.x0, bb.y0, bb.x1, bb.y0];
  if (s.startsWith('E')) return [bb.x1, bb.y0, bb.x1, bb.y1];
  if (s.startsWith('W')) return [bb.x0, bb.y0, bb.x0, bb.y1];
  return null;
}

function buildCeiling(){
  const poly = MODEL.shell.polygon;
  const shape = new THREE.ShapeGeometry(polyShape(poly));
  const ceil = new THREE.Mesh(shape, new THREE.MeshStandardMaterial({color:0xefeae1, roughness:0.95, side:THREE.DoubleSide}));
  ceil.rotation.x = Math.PI/2; ceil.position.y = 3.2; ceilGroup.add(ceil);
  ceilGroup.visible = state.ceiling;
}

/* ---------------- furniture ---------------- */
function buildFurniture(f){
  const g = furnitureGroup(f);
  if (!g) return;
  g.position.set(f.x, 0, f.y);
  g.rotation.y = f.rot || 0;
  const s = f.scale || 1;
  g.scale.setScalar(s);
  g.userData.room = f.zone_id;
  furnGroup.add(g);
}

function furnitureGroup(f){
  const k = f.kind, w = f.w, d = f.d, h = f.h;
  const g = new THREE.Group();
  const add = (m)=>{ g.add(m); return m; };
  const legs = (mat, inset=0.06, thick=0.05, hh=h-0.04)=>{
    [[-w/2+inset,-d/2+inset],[w/2-inset,-d/2+inset],[-w/2+inset,d/2-inset],[w/2-inset,d/2-inset]].forEach(p=>{
      add(box(thick,hh,thick,mat,p[0],hh/2,p[1]));
    });
  };
  switch(k){
    case 'desk': case 'sitstand_desk': {
      add(box(w,0.05,d,M.wood,0,h-0.025,0));
      if (k==='sitstand_desk'){ legs(M.metalLight,0.08,0.06,h-0.05); add(box(w-0.2,0.04,0.04,M.metalLight,0,h-0.18,-d/2+0.1)); }
      else { add(box(0.04,h-0.05,d*0.85,M.woodDark,-w/2+0.06,(h-0.05)/2,0)); add(box(0.04,h-0.05,d*0.85,M.woodDark,w/2-0.06,(h-0.05)/2,0)); add(box(w-0.2,0.35,0.03,M.woodDark,0,h*0.45,-d/2+0.06)); }
      add(box(0.5,0.02,0.3,M.black,0,h+0.01,0)); // keyboard
      break;
    }
    case 'chair': case 'exec_chair': {
      add(box(w*0.85,0.08,d*0.85,k==='exec_chair'?M.leather:M.fabric,0,0.45,0));
      add(box(w*0.8,0.55,0.08,k==='exec_chair'?M.leather:M.fabric,0,0.72,-d*0.38));
      add(cyl(0.03,0.03,0.4,M.metal,0,0.22,0,8));
      for(let i=0;i<5;i++){ const a=i*Math.PI*2/5; add(box(0.28,0.03,0.04,M.metal,Math.cos(a)*0.16,0.04,Math.sin(a)*0.16)); }
      break;
    }
    case 'meeting_table': case 'boardroom_table': case 'table': case 'round_table': {
      if (k==='round_table'){ add(cyl(w/2,w/2,0.05,M.wood,0,h-0.025,0,32)); add(cyl(0.06,0.08,h-0.05,M.metal,0,(h-0.05)/2,0,12)); }
      else { add(box(w,0.06,d,M.wood,0,h-0.03,0)); legs(M.metal,0.12,0.06,h-0.06); }
      break;
    }
    case 'sofa': {
      add(box(w,0.18,d,M.fabric,0,0.28,0));
      add(box(w*0.92,0.14,d*0.8,M.fabric,0,0.42,0.02));
      add(box(w,0.5,0.16,M.fabric,0,0.55,-d/2+0.08));
      add(box(0.16,0.34,d,M.fabric,-w/2+0.08,0.45,0));
      add(box(0.16,0.34,d,M.fabric,w/2-0.08,0.45,0));
      break;
    }
    case 'lounge_chair': {
      add(box(w*0.9,0.12,d*0.9,M.fabric,0,0.36,0));
      add(box(w*0.9,0.5,0.1,M.fabric,0,0.62,-d*0.4));
      add(box(0.08,0.36,d*0.9,M.woodDark,-w/2+0.04,0.18,0));
      add(box(0.08,0.36,d*0.9,M.woodDark,w/2-0.04,0.18,0));
      break;
    }
    case 'counter': {
      add(box(w,0.06,d,M.stone,0,h-0.03,0));
      add(box(w-0.1,h-0.1,d-0.1,M.woodDark,0,(h-0.1)/2,0));
      add(box(w,0.1,0.04,M.metal,0,0.05,d/2-0.03));
      break;
    }
    case 'stool': add(cyl(w/2,w/2,0.06,M.wood,0,0.62,0,20)); add(cyl(0.03,0.04,0.6,M.metal,0,0.3,0,10)); break;
    case 'planter': {
      add(cyl(w/2,w*0.4,h*0.8,M.stone,0,h*0.4,0,20));
      for(let i=0;i<7;i++){
        const s = new THREE.Mesh(new THREE.IcosahedronGeometry(0.18+Math.random()*0.12,0), i%2?M.green:M.greenLight);
        s.position.set((Math.random()-0.5)*w*0.7, h*0.8+Math.random()*0.25, (Math.random()-0.5)*d*0.7);
        s.castShadow = true; g.add(s);
      }
      break;
    }
    case 'screen': add(box(w,h,0.06,M.fabricGreen,0,h/2,0)); add(box(0.06,0.04,d,M.metal,-w/2+0.05,0.02,0)); add(box(0.06,0.04,d,M.metal,w/2-0.05,0.02,0)); break;
    case 'locker': case 'shelf': {
      add(box(w,h,d,M.metalLight,0,h/2,0));
      for(let i=1;i<4;i++) add(box(w-0.04,0.02,d-0.04,M.metal,0,h*i/4,0));
      break;
    }
    case 'booth': {
      add(box(w,0.08,d,M.black,0,0.04,0));
      add(box(w,0.08,d,M.fabricGreen,0,h-0.04,0));
      add(box(0.08,h,d,M.fabricGreen,-w/2+0.04,h/2,0));
      add(box(0.08,h,d,M.fabricGreen,w/2-0.04,h/2,0));
      add(box(w,h,0.08,M.fabricGreen,0,h/2,-d/2+0.04));
      add(box(w*0.7,0.5,0.05,M.glass,0,h*0.62,d/2-0.03));
      add(box(w*0.5,0.05,d*0.5,M.wood,0,0.45,0.05));
      break;
    }
    case 'bed': add(box(w,0.22,d,M.fabric,0,0.3,0)); add(box(w*0.9,0.14,d*0.8,M.white,0,0.45,0.05)); add(box(w,0.5,0.1,M.woodDark,0,0.55,-d/2+0.05)); break;
    case 'credenza': add(box(w,h,d,M.woodDark,0,h/2,0)); add(box(w-0.06,0.02,d-0.06,M.metal,0,h*0.55,0)); break;
    case 'whiteboard': add(box(w,0.04,d,M.white,0,0,0)); break;
    case 'reception_desk': {
      add(box(w,0.08,d,M.wood,0,h-0.04,0));
      add(box(w,h-0.1,0.08,M.woodDark,0,(h-0.1)/2,d/2-0.04));
      add(box(0.08,h-0.1,d,M.woodDark,-w/2+0.04,(h-0.1)/2,0));
      add(box(0.08,h-0.1,d,M.woodDark,w/2-0.04,(h-0.1)/2,0));
      add(box(w*0.6,0.02,0.3,M.stone,0,h+0.01,-d*0.15));
      break;
    }
    case 'rack': add(box(w,h,d,M.metal,0,h/2,0)); for(let i=0;i<8;i++) add(box(w*0.9,0.03,d*0.9,M.black,0,0.2+i*0.2,0)); break;
    case 'vanity': add(box(w,0.06,d,M.stone,0,h-0.03,0)); add(box(w-0.1,h-0.12,d-0.08,M.woodDark,0,(h-0.12)/2,0)); add(cyl(0.16,0.16,0.04,M.metalLight,0,h+0.02,0,20)); break;
    case 'wc': add(box(w,0.35,d,M.white,0,0.2,0)); add(box(w*0.8,0.25,d*0.6,M.white,0,0.42,-d*0.1)); break;
    case 'sun_seat': add(box(w,0.12,d,M.fabric,0,0.42,0)); legs(M.woodDark,0.05,0.05,0.4); break;
    default: add(box(w,h,d,M.fabric,0,h/2,0));
  }
  return g;
}

/* ---------------- UI ---------------- */
function buildRoomList(){
  const list = document.getElementById('roomlist');
  rooms.forEach(r=>{
    const el = document.createElement('div'); el.className = 'room';
    el.innerHTML = `<span>${r.zone_id} · ${r.name}</span><span>${r.area_m2.toFixed(0)} m²</span>`;
    el.onclick = ()=>selectRoom(r);
    list.appendChild(el);
  });
}

function selectRoom(r){
  selected = r;
  document.querySelectorAll('#rooms .room').forEach((el,i)=>el.classList.toggle('sel', rooms[i]===r));
  const bb = roomBBox(r.polygon), c = roomCenter(r.polygon);
  const size = Math.max(bb.x1-bb.x0, bb.y1-bb.y0, 6);
  const dist = size * 1.35 + 4;
  animateCamera(new THREE.Vector3(c[0]+dist*0.55, dist*0.62, c[1]+dist*0.55), new THREE.Vector3(c[0], 1.1, c[1]));
  const info = document.getElementById('info');
  document.getElementById('iname').textContent = r.name;
  document.getElementById('imeta').textContent = `${r.zone_id} · ${r.type.replace('_',' ')}`;
  document.getElementById('idesc').textContent = r.intent || 'Design intent space.';
  const kv = document.getElementById('ikv'); kv.innerHTML = '';
  const rows = [['Area', `${r.area_m2.toFixed(1)} m²`], ['Seats', r.capacity || '—'], ['Height', `${r.height.toFixed(1)} m`], ['BOQ refs', (r.boq_refs||[]).join(', ') || '—']];
  rows.forEach(([k,v])=>{ const d=document.createElement('div'); d.className='kv'; d.innerHTML=`<span>${k}</span><b>${v}</b>`; kv.appendChild(d); });
  info.classList.add('on');
}

let camAnim = null;
function animateCamera(pos, target){
  camAnim = {from: camera.position.clone(), to: pos, tFrom: controls.target.clone(), tTo: target, t: 0};
}

function setView(kind){
  const W = MODEL.shell.w, D = MODEL.shell.d;
  if (kind === 'hero') animateCamera(new THREE.Vector3(W*0.5, D*1.35, D*1.75), new THREE.Vector3(W*0.5, 0, D*0.5));
  if (kind === 'plan') animateCamera(new THREE.Vector3(W*0.5, Math.max(W,D)*1.55, D*0.5+0.01), new THREE.Vector3(W*0.5, 0, D*0.5));
  if (kind === 'entry') animateCamera(new THREE.Vector3(W*0.5, 2.2, -D*0.35), new THREE.Vector3(W*0.5, 1.4, D*0.5));
}

function onPick(ev){
  const rect = renderer.domElement.getBoundingClientRect();
  const m = new THREE.Vector2(((ev.clientX-rect.left)/rect.width)*2-1, -((ev.clientY-rect.top)/rect.height)*2+1);
  const ray = new THREE.Raycaster(); ray.setFromCamera(m, camera);
  const hits = ray.intersectObjects(roomGroup.children, false);
  for (const h of hits){ if (h.object.userData.room){ selectRoom(h.object.userData.room); return; } }
}

function bindUI(){
  document.querySelectorAll('#tools button').forEach(b=>{
    b.onclick = ()=>{
      const a = b.dataset.act;
      if (['hero','plan','entry'].includes(a)){
        setView(a);
        document.querySelectorAll('#tools button').forEach(x=>{ if(['hero','plan','entry'].includes(x.dataset.act)) x.classList.toggle('on', x===b); });
      }
      if (a==='labels'){ state.labels=!state.labels; labelGroup.visible=state.labels; b.classList.toggle('on',state.labels); }
      if (a==='ceiling'){ state.ceiling=!state.ceiling; ceilGroup.visible=state.ceiling; b.classList.toggle('on',state.ceiling); }
      if (a==='cutaway'){ state.cutaway=!state.cutaway; wallGroup.scale.y = state.cutaway?0.5:1; b.classList.toggle('on',state.cutaway); }
      if (a==='night'){ state.night=!state.night; applyNight(); b.classList.toggle('on',state.night); }
      if (a==='shot'){ renderer.render(scene,camera); const a2=document.createElement('a'); a2.download='designkro-3d.png'; a2.href=renderer.domElement.toDataURL('image/png'); a2.click(); }
      if (a==='closeinfo'){ document.getElementById('info').classList.remove('on'); }
    };
  });
}

function applyNight(){
  if (state.night){
    scene.background = new THREE.Color(0x07080a); scene.fog.color.set(0x07080a);
    sun.intensity = 0.25; hemi.intensity = 0.18; ambient.intensity = 0.06;
    renderer.toneMappingExposure = 1.25;
    if (!interiorLights.length){
      MODEL.rooms.filter(r=>['reception','workstation','meeting','boardroom','pantry','breakout','md_cabin'].includes(r.type)).slice(0,26).forEach(r=>{
        const c = roomCenter(r.polygon);
        const p = new THREE.PointLight(0xffd9a0, 26, 14, 2);
        p.position.set(c[0], (r.height||3.2)-0.35, c[1]); scene.add(p); interiorLights.push(p);
      });
    }
    interiorLights.forEach(l=>l.visible=true);
  } else {
    scene.background = new THREE.Color(0x0d0e0f); scene.fog.color.set(0x0d0e0f);
    sun.intensity = 2.4; hemi.intensity = 0.75; ambient.intensity = 0.18;
    renderer.toneMappingExposure = 1.05;
    interiorLights.forEach(l=>l.visible=false);
  }
}

function onResize(){
  camera.aspect = innerWidth/innerHeight; camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
}

function animate(){
  requestAnimationFrame(animate);
  const dt = Math.min(clock.getDelta(), 0.05);
  if (camAnim){
    camAnim.t = Math.min(1, camAnim.t + dt*1.6);
    const e = 1 - Math.pow(1-camAnim.t, 3);
    camera.position.lerpVectors(camAnim.from, camAnim.to, e);
    controls.target.lerpVectors(camAnim.tFrom, camAnim.tTo, e);
    if (camAnim.t >= 1) camAnim = null;
  }
  controls.update();
  // labels
  if (state.labels){
    const v = new THREE.Vector3();
    labels.forEach(l=>{
      v.copy(l.pos).project(camera);
      const vis = v.z < 1 && Math.abs(v.x) < 1.1 && Math.abs(v.y) < 1.1;
      l.el.style.display = vis ? 'block' : 'none';
      if (vis){
        l.el.style.left = ((v.x*0.5+0.5)*innerWidth)+'px';
        l.el.style.top = ((-v.y*0.5+0.5)*innerHeight)+'px';
      }
    });
  }
  renderer.render(scene,camera);
}

try { init(); } catch(e){ console.error(e); document.getElementById('err').style.display='flex'; document.getElementById('loader').style.display='none'; }
</script>
</body>
</html>
"""


def write_html3d(project, analysis: dict[str, Any], concept: dict[str, Any], path: str | None = None) -> str:
    model = build_model(project, analysis, concept)
    from .plan_svg import TYPE_COLORS

    html = (
        HTML_TEMPLATE.replace("__TITLE__", io.esc_html(project.project_name))
        .replace("__CLIENT__", io.esc_html(project.client_name))
        .replace("__STYLE__", io.esc_html(concept.get("style_name", "")))
        .replace("__MODEL__", json.dumps(model, ensure_ascii=False))
        .replace("__COLORS__", json.dumps(TYPE_COLORS))
    )
    p = Path(path or project.out_dir / "3d-preview.html")
    io.ensure_dir(p.parent)
    p.write_text(html, encoding="utf-8")
    return str(p)
