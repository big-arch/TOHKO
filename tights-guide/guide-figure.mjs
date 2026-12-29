/* The cut and the shapes are original to TONKO. Distances are in centimetres.
   A closed row is a cross-section from the centre back round to the front and back.
   Rest coordinates are kept separate from the drawable mesh and the skin beneath it. */
import { Mesh, PlaneGeometry, Vector3 } from './vendor/three-r187.mjs';

const PI = Math.PI, tau = PI * 2;
const {sin,cos,abs,exp,max,min,pow} = Math;
const clamp = (x,a=0,b=1) => max(a,min(b,x));
const mix = (a,b,t) => a + (b-a)*t;
const spow = (x,n) => Math.sign(x)*pow(abs(x),n);
const bell = x => exp(-x*x);
const smooth = t => (t=clamp(t),t*t*(3-2*t));

// Shape-preserving cubic Hermite interpolation. Avoid local overshoot at the
// malleolus, the patella, the heel and the tips of the shoes.
function section(rows,t) {
  const u = clamp(t)*(rows.length-1), i = min(Math.floor(u),rows.length-2);
  const a = rows[max(0,i-1)], b = rows[i], c = rows[i+1], d = rows[min(rows.length-1,i+2)];
  const f=u-i, h=f*(1-f);
  const slope=(l,r)=>l*r>0 ? 2*l*r/(l+r) : 0;
  return b.map((v,j)=>{
    const delta=c[j]-v;
    return v+delta*smooth(f) + h*((1-f)*slope(v-a[j],delta)-f*slope(delta,d[j]-c[j]));
  });
}

// y, distance from centre, depth, transverse and sagittal radii, tilt.
// Keep the calf apex higher on the outside and taper the Achilles separately
// from the ankle bones. The same rows describe both the skin and the stocking.
const LEG = [
  [90, 7.33,0, 7.55,9.04,0], [86, 8.1,0, 7.90,9.29,0],
  [79, 8.2,.6, 7.39,8.84,0], [73, 7.6,1.2, 6.63,8.10,0],
  [66, 6.8,1.9, 5.76,7.01,0], [59, 6.2,2.4, 4.91,5.94,0],
  [54.5,5.84,2.7, 4.45,5.12,0], [51.7,5.7,2.94, 4.14,4.62,0],
  [49.2,5.66,2.96, 4.08,4.56,0], [46.5,5.72,2.68, 3.86,4.25,0],
  [44,5.96,1.92, 3.73,4.19,0], [40.7,6.38,1.08, 4.09,4.72,0],
  [36.2,6.9,.26, 4.24,5.09,0], [32.2,7.23,-.46, 4.16,4.97,0],
  [28.3,7.6,-.94, 3.78,4.57,0], [24.3,7.97,-1.19, 3.23,4.00,0],
  [20,8.34,-1.35, 2.76,3.47,0], [15.7,8.65,-1.41, 2.41,3.08,0],
  [12.2,8.88,-1.43, 2.29,2.96,.035], [9.4,9,-1.46, 2.60,3.44,.23],
  [7.8,9.05,-1.37, 2.90,4.06,1.02], [5.52,9.1,-.94, 3.04,5.22,2.54],
  [3.83,9.1,.52, 3.14,5.72,3.74], [3.59,9.1,3.47, 3.43,4.01,3.42],
  [3.19,9.1,7.68, 3.91,2.48,2.95], [2.68,9.1,11.9, 4.50,.88,2.63],
  [2.13,9.03,14.8, 4.55,.32,2.08], [1.78,8.92,17.56, 4.22,0,1.68],
  [1.67,8.48,19.3, 3.38,0,1.51], [1.60,7.71,20.58, 2.02,0,1.21],
  [1.56,7.17,21.12,.01,0,.01]
];
const FOOT = 19/(LEG.length-1);
// Heel origin and outward turn in the ground plane. Used by the shoe last,
// the ankle, ray tests and both contact shadows.
const flatFeet=[[-9.04,-7.25,-.29],[9.04,4.65,.135]];
const stepFeet=[[-9.05,8.9,-.69],[5.65,-4.3,.66]];
export const footprint=(side,shoe)=>(shoe==='pump'?stepFeet:flatFeet)[side===1?1:0];
function footPoint(side,x,y,z,shoe) {
  const [cx,cz,turn]=footprint(side,shoe);
  return [cx+x*cos(turn)+z*sin(turn), y, cz+z*cos(turn)-x*sin(turn)];
}

// A relaxed step. Centre lines are independent: the leading knee flexes
// forward while the weight-bearing leg stays over the other heel.
const STEP = [
  [-7.33,0,7.33,0],[-8.1,0,8.1,0],[-7.87,1.16,7.8,.12],[-7.26,2.81,7.14,.32],
  [-6.47,5.35,6.27,.67],[-5.67,8.10,5.53,1.20],[-5.2,9.70,5.03,1.65],
  [-4.94,10.5,4.84,1.84],[-4.84,10.83,4.75,1.80],[-4.94,10.85,4.8,1.48],
  [-5.13,10.68,4.97,.98],[-5.51,10.30,5.13,.03],[-6.15,9.76,5.33,-1.23],
  [-6.74,9.34,5.46,-2.18],[-7.29,9.09,5.54,-2.93],[-7.84,8.95,5.60,-3.55],
  [-8.32,8.85,5.63,-4.02],[-8.70,8.84,5.65,-4.24],[-8.95,8.87,5.65,-4.3]
];
const LIFT=7.15;
// In a pump the heel is raised, the instep slopes, and the metatarsals
// settle back onto the forefoot. Rows below the ankle use shoe-local z.
// Height above floor, shift, z, half-width, half-depth, vertical radius.
const ARCH = [
  [16.55,0,.04,2.37,3.13,.19],[15.03,0,.19,2.56,3.54,.69],
  [13.64,0,.48,2.74,4.08,1.38],[12.31,0,1.90,2.77,4.58,1.05],
  [11.08,0,4.55,2.68,3.42,.55],[8.26,0,7.68,2.85,2.76,.73],
  [4.92,.08,10.14,3.35,2.16,1.28],[2.93,.09,12.32,3.65,1.04,1.72],
  [2.46,0,14.4,3.65,.32,1.58],[2.26,-.20,15.57,3.18,.12,1.38],
  [2.05,-.46,16.79,2.34,0,1.07],[1.92,-.71,17.56,1.28,0,.8],
  [1.79,-.93,17.84,.01,0,.01]
];
const PUMP_LEG=LEG.slice(0,19).concat(ARCH.map(([y,...row])=>[y-LIFT,...row]));

// Join the shin to the foot in one continuous spline. A hard change of
// coordinate frame here would leave a visible ring at the ankle.
const stepPath=STEP.concat(ARCH.map(([,shift,z])=>{
  const [a,,b]=footPoint(-1,-shift,0,z,'pump');
  const [c,,d]=footPoint(1,shift,0,z,'pump');
  return [a,b,c,d];
}));
function legSection(v,side,layer,shoe) {
  const pump=shoe==='pump', sole=soleHeight(shoe);
  const [y,cx,cz,rx,rz,ry]=section(pump?PUMP_LEG:LEG,v);
  const knee=bell((y-49)/12), joint=smooth((14-y)/10);
  const offset=layer ? .065 : 0;
  const weight=smooth((86-y)/78);
  const path=pump&&section(stepPath,v);
  const [,hz,turn]=footprint(side,shoe);
  const x0=pump?path[side===1?2:0]:cx*side+(.8-.018*y)*knee+.45*side*knee;
  const z0=pump?path[side===1?3:1]:mix(0,hz+1.46,weight)+(side===1?2.6:-1.75)*knee;
  const angle=pump?turn*(.51*smooth((87-y)/34)+.49*smooth((46-y)/34)):0;
  return a=>{
    const s=sin(a), c=cos(a), outer=side*s;
    const quad=.34*bell((y-55.5)/4)*max(0,-outer)*max(0,c+.28);
    const bone=.255*bell((y-9+outer*.61)/1.48)*pow(abs(s),5);
    const calf=.29*bell((y-35+outer*1.8)/5.2)*max(0,-outer)*(.8-c*.4);
    const heel=bell((y-11)/5)*max(0,-c)*smooth((FOOT+.06-v)*11);
    const x=v===1?0:(rx+offset+quad+bone+calf-.31*heel)*s;
    const patella=(.39*bell((y-49.7)/2.5)-.11*bell((y-46.6)/1.35))*pow(max(0,c),6);
    const shin=.22*bell((y-32)/9)*pow(max(0,cos(a-side*.19)),10);
    const toe=smooth((v-.8)*7);
    const fy=v===1?y+sole:max(.01,y+sole+ry*c+offset*c*joint);
    const z=(rz+offset*(1-toe))*c+offset*toe+patella+shin-.34*heel;
    const u=94-y+max(0,cz)*joint;
    if(pump){
      return [x0+x*cos(angle)+z*sin(angle),fy,z0+z*cos(angle)-x*sin(angle),u,toe,1];
    }
    const fp=footPoint(side,x+(cx-9.04)*side,fy,cz+z+1.46);
    return [mix(x0+x,fp[0],joint),fy,mix(z0+cz+z,fp[2],joint),u,toe,1];
  };
}

// Blend adjacent sections around the ankle, where the foot changes direction.
// Use the same parameter-space filter on both meshes despite their different LOD.
function legRow(v,side,layer,shoe){
  const centre=legSection(v,side,layer,shoe);
  const w=.27*smooth((v-.51)/.09)*smooth((.76-v)/.072);
  if(!w||shoe!=='pump')return centre;
  const prev=legSection(v-.019,side,layer,shoe), next=legSection(v+.019,side,layer,shoe);
  return a=>{
    const p=centre(a), l=prev(a), r=next(a);
    for(let i=0;i<3;i++)p[i]+=w*(l[i]+r[i]-2*p[i]);
    return p;
  };
}

const BLOUSE = [
  [166,18,12.2],[136,18,12.2],[123,16.6,11.4],[115,15.14,10.4],
  [109,14.43,10.12],[105.7,14.55,10.25],[104.15,14.3,10.12],[102.4,13.19,9.2],[100,13.05,9.26]
];
function blouseRow(v) {
  const [y,rx,rz]=section(BLOUSE,v);
  return a=>{
    const tuck=.28*sin(14*a+v*3.5)+.32*sin(9*a-1.9*v)+.15*sin(29*a+sin(v*8+a*2));
    const ridge=bell((y-104.9-1.2*sin(a*5))/1.38);
    const r=tuck*(.7+ridge)+.44*ridge+.16*bell(a*9);
    return [(rx+r)*sin(a),y,(rz+r)*cos(a),v,r,1];
  };
}

function skirtRow(v,s) {
  const n=s.folds, len=s.length;
  const y=102-len*v, hip=smooth((102-y)/16);
  const opening=smooth((102-y)/11), spread=(102-y)*.130;
  const rx=13.91+hip*2.74+spread, rz=9.95+hip*1.52+spread;
  return a=>{
    const f=(a+.5*PI)*n+.19*v, edge=Math.atan(3.9*sin(f+.14))/1.34;
    const pleat=sin(f-.65)*.29+edge*.71;
    const r=(.10+opening*.74+v*.35)*pleat + v*v*.36*sin(a*7+.3);
    const twist=(v*v*.012+opening*.016)*cos(f);
    return [(rx+r)*sin(a+twist),y+v*v*(.28*sin(5*a+.2)+.12*cos(9*a))-.11*pleat*opening,
      (rz+r)*cos(a+twist)+.64*v, 102-y, pleat, 1];
  };
}

// The top of the two shorts panels follows the inside of the belt.
function shortRow(v,side,s) {
  const y=102-(s.length-7)*v, hip=smooth((102-y)/16), cuff=smooth((85-y)/10);
  // The longer the shorts, the further the leading side follows the bent thigh.
  const step=s.shoe==='pump'&&side===-1?smooth((85-y)/32):0;
  const taper=smooth((82-y)/25);
  const rx=7.05+2.43*hip+.36*cuff-.92*taper, rz=10+1.8*hip-.47*cuff;
  return a=>{
    const pleat=.17*cos(6*a+v*1.9)+.12*sin(3*a-v);
    const x=side*(rx-1.04+.16*cuff-.48*step)+(rx+pleat)*sin(a);
    const z=cos(a)*(rz+pleat)+.75*v+4.28*step;
    const rim=1/Math.max(1,Math.hypot(x/13.7,z/10.05));
    const shape=mix(rim,1,smooth((100-y)/11));
    return [x*shape,y+.12*cos(a*2),z*shape,102-y,pleat,1];
  };
}

// z, half-width, height along the vamp and shift towards the big toe.
const SHOE = [
  [-4.95,.01,5.2,0],[-4.7,1.55,7.7,0],[-3.6,2.94,9.1,0],[-1.7,3.59,9.5,0],
  [1.5,3.98,9.57,0],[4.42,4.05,9.84,0],[7.3,4.22,11.0,0],
  [10.52,4.73,10.24,0],[13.38,5.18,8.51,.06],[16.3,5.36,7.52,.08],
  [19.28,5.17,6.6,-.06],[21.5,4.77,6.29,-.28],[22.85,4.11,5.96,-.51],
  [24.15,2.72,5.46,-.65],[24.87,.96,4.27,-.8],[24.94,.01,3.62,-.80]
];
function shoeRow(v,side,type,flat) {
  const [z,rx,h,offset]=section(SHOE,v);
  const curve=.32*bell((z-5.4)/3.8)+.81*smooth((z-17)/8);
  const heel=type==='heel', welt=type==='welt', leather=type==='leather';
  const top=flat?1.21:2.72, shrink=flat? .19:0;
  const low=leather?top-.22:welt?top-.45:heel ? .03 : flat ? .01 : .82;
  const high=leather ? h-shrink*7.7 : welt ? top+.05 : heel ? 1.2 : top-.21;
  const swell=leather?-.035:welt ? .26 : heel ? 0 : .22;
  return a=>{
    const width=(rx+min(rx,swell))*spow(sin(a),leather ? .81 : .68);
    const c=spow(cos(a),leather ? .74 : .21);
    const lip=smooth((v-.24)/.13)*smooth((.69-v)/.15);
    const rise=.5*(1+c)*(high-low);
    const crown=leather ? .39*c*lip+.15*sin(a*2)*sin(v*18)*lip : 0;
    return [...footPoint(side,width+offset*side,low+curve+rise+crown,z),z,width,c];
  };
}

// The pump is swept from the back of the counter to the pointed toe.
// z, half-width, underside, topline, medial offset. The high arch and toe
// spring belong to the last, so the welt and the outsole follow the upper.
const PUMP = [
  [-5.21,.006,10.18,15.22,0],[-5.10,1.09,10.11,16.15,0],
  [-4.63,1.99,10.08,16.58,0],[-3.81,2.69,9.96,16.86,0],
  [-2.41,3.17,9.98,16.41,0],[-.76,3.37,9.97,14.96,0],
  [1,3.36,9.60,13.12,0],[2.58,3.17,8.80,11.74,0],
  [4.16,2.96,7.33,10.16,-.06],[5.84,2.92,5.11,8.14,-.09],
  [7.52,3.19,2.87,6.27,-.04],[9.1,3.64,1.25,4.89,.09],
  [10.6,4.03,.37,4.46,.16],[12.04,4.22,.055,4.83,.18],
  [13.47,4.22,0,4.89,.09],[14.96,4.03,0,4.66,-.05],
  [16.52,3.66,.10,4.11,-.26],[18.05,3.08,.24,3.58,-.47],
  [19.64,2.36,.45,3.03,-.65],[21.04,1.58,.65,2.47,-.82],
  [22.15,.88,.89,1.97,-.99],[22.83,.37,1.03,1.67,-1.08],
  [23.07,.006,1.16,1.54,-1.11]
];
function pumpRow(v,side,type){
  const [z,rx,base,top,offset]=section(PUMP,v);
  const upper=type==='leather', welt=type==='welt';
  const thickness=.43+.13*bell((z-13)/4);
  const low=base+(upper?thickness-.16:welt?thickness-.2:0);
  const high=upper?max(low+.015,top):base+thickness+(welt ? .015 : -.09);
  const shape=upper ? .84 : .65;
  const opening=smooth((z+4)/3)*smooth((14.6-z)/3);
  return a=>{
    const u=spow(sin(a),shape), c=spow(cos(a),upper&&cos(a)>0 ? .81 : .24);
    const width=u*rx*(upper ? 1 : welt ? .954 : .94);
    // Lift the lateral topline to cup the heel. Leave the instep visible.
    const edge=upper?opening*(.87*u*u-.23*u*side)*max(0,c):0;
    const y=mix(low,high,.5+.5*c)+edge;
    const back=.48*smooth((-z-2)/3)*(upper?1-smooth((y-10.2)/4):1);
    return [...footPoint(side,width+offset*side,y,z+back,'pump'),z,width,c];
  };
}

// Flare into the heel seat, draw the shank inwards, finish at a level tip.
// y, width radius, depth radius, z centre.
const STILETTO = [
  [10.76,2.84,3.49,-1.21],[10.01,2.68,3.33,-1.21],
  [9.53,2.13,2.96,-1.43],[8.78,1.56,2.16,-1.89],
  [7.83,1.10,1.51,-2.08],[6.54,.82,1.02,-2.08],
  [4.45,.59,.63,-1.85],[2,.46,.46,-1.59],
  [.63,.42,.41,-1.46],[.44,.45,.43,-1.44],[.39,.46,.45,-1.44],
  [0,.45,.44,-1.44],[0,0,0,-1.44]
];
function stilettoRow(v,side) {
  const [y,rx,rz,z]=section(STILETTO,v);
  return a=>[...footPoint(side,rx*sin(a),y,z+rz*cos(a),'pump'),z,rx*sin(a),y];
}

// A rounded rectangle swept along a short axis: belt hardware and keeper.
function trimRow(v,cx,cy,cz,w,h,d,foot) {
  const softness=.87+.13*sin(PI*v);
  return a=>{
    const x=cx+w*spow(sin(a),.43)*softness, y=cy+h*(.5-v), z=cz+d*spow(cos(a),.45)*softness;
    return [...(foot?footPoint(foot,x,y,z):[x,y,z]),0,0,1];
  };
}

function joinNormals(geo,nx,ny) {
  geo.computeVertexNormals();
  const normals=geo.attributes.normal.array;
  for(let row=0;row<=ny;row++){
    const i=3*row*(nx+1), j=i+3*nx;
    for(let k=0;k<3;k++)normals[i+k]=normals[j+k]=(normals[i+k]+normals[j+k])*.5;
  }
  geo.attributes.normal.needsUpdate=true;
}

// A grid has a stable UV parametrisation. Neither the textile motif nor the
// seam swims over the skin when the surface is picked up.
export function surface(nx,ny,profile) {
  const geo=new PlaneGeometry(1,1,nx,ny);
  const pos=geo.attributes.position;
  const detail=pos.clone();
  for(let r=0;r<=ny;r++) {
    const row=profile(r/ny);
    for(let c=0;c<=nx;c++) {
      const i=r*(nx+1)+c;
      const [x,y,z,u,w,k]=row(tau*(c/nx-.5));
      pos.setXYZ(i,x,y,z);detail.setXYZ(i,u,w,k);
    }
  }
  geo.setAttribute('rest',pos.clone());
  geo.setAttribute('detail',detail);
  joinNormals(geo,nx,ny);
  geo.computeBoundingSphere();
  return geo;
}

export function topEdge(kind,shoe,heel) {
  return (kind==='stockings'?64.5:kind==='overknee'?56.2:95)+soleHeight(shoe,heel);
}
// The ten-centimetre last lifts the ankle less than the heel seat.
export function soleHeight(shoe,heel=10) {
  return shoe==='pump'?LIFT+(heel-10):shoe==='bare'?0:shoe==='flat'?1.2:2.66;
}
export const toeShift=(heel=10)=>.55*(10-heel);

// Apply the same change of pitch to the stocking, foot and shoe. The ball
// stays on the ground and moves forward as the arch flattens. The heel tip
// stays planted. Everything above the ankle follows the pelvis as one unit.
function lowerPump(profile,side,drop,stem){
  const [x,z,turn]=footprint(side,'pump');
  const sx=sin(turn),sz=cos(turn), reach=toeShift(10-drop);
  return v=>{
    const row=profile(v);
    return a=>{
      const p=row(a);
      if(stem)p[1]-=drop*clamp((p[1]-.69)/9.25);
      else{
        const along=(p[0]-x)*sx+(p[2]-z)*sz;
        const t=smooth((along-2)/10)*(1-smooth((p[1]-4.6)/11.4));
        p[1]-=drop*(1-t);
        p[0]+=t*reach*sx;
        p[2]+=t*reach*sz;
      }
      return p;
    };
  };
}

export function figure(scene,material) {
  const panels=[];
  let rise=0,drop=0;
  function add(kind,nx,ny,profile,side=0) {
    // Clothing coordinates start at the waist. Shift the entire garment,
    // including its rest mesh, so the picked panel stays under the cursor.
    const garment=['skirt','shorts','blouse','gold','band'].includes(kind);
    let placed=profile;
    if(garment&&rise)placed=v=>{
      const row=profile(v);
      return a=>{const point=row(a);point[1]+=rise;return point;};
    };
    else if(!garment&&drop)placed=lowerPump(profile,side,drop,kind==='heel');
    const geo=surface(nx,ny,placed);
    const obj=new Mesh(geo,material(kind,side));
    obj.name=kind+(side?' '+side:'');
    if(kind==='nylon')obj.renderOrder=3;
    const part={kind,nx,ny,side,obj,geo,normals:geo.attributes.normal.array.slice()};
    panels.push(part);
    scene.add(obj);
  }
  function clear() {
    for(const p of panels){
      scene.remove(p.obj);
      p.geo.dispose();
      p.obj.material.dispose();
    }
    panels.length=0;
  }
  function cut(s) {
    clear();
    const flat=s.shoe==='flat';
    rise=soleHeight(s.shoe,s.heel);
    drop=s.shoe==='pump'?LIFT-rise:0;
    for(const side of [-1,1]){
      add('skin',52,120,v=>legRow(v,side,false,s.shoe),side);
      add('nylon',72,180,v=>legRow(v,side,true,s.shoe),side);
      if(s.shoe==='pump'){
        for(const name of ['sole','welt','leather']){
          add(name,name==='leather'?56:32,88,v=>pumpRow(v,side,name),side);
        }
        add('heel',32,60,v=>stilettoRow(v,side),side);
      }else if(s.shoe!=='bare'){
        for(const name of ['sole','leather','welt']){
          add(name,40,62,v=>shoeRow(v,side,name,flat),side);
        }
        if(!flat){
          add('heel',32,24,v=>shoeRow(.335*v,side,'heel',false),side);
          add('bit',16,5,v=>trimRow(v,0,11.04,9.64,2.42,.48,.22,side),side);
          for(const dir of [-1,1]){
            add('bit',12,4,v=>trimRow(v,dir*2.35,10.78,9.62,.17,.79,.60,side),side);
          }
        }
      }
      if(s.cut==='shorts')add('shorts',64,34,v=>shortRow(v,side,s),side);
    }
    add('blouse',128,44,blouseRow);
    if(s.cut==='skirt')add('skirt',s.folds*12,38,v=>skirtRow(v,s));
    add('band',96,12,v=>a=>{
      const bevel=.06*sin(v*PI);
      const x=(14.09+v*.79+bevel)*sin(a), z=(10.32+v*.79+bevel)*cos(a);
      return [x,103-3.64*v,z,v,0,1];
    });
    for(const i of [-1,1]){
      add('gold',20,4,v=>trimRow(v,0,101.25+1.24*i,11.02-.24*i,2.32,.27,.21));
      add('gold',16,5,v=>trimRow(v,i*2.2,101.25,10.84+.48*v,.145,2.56,.22));
      // Belt loops follow the slope and curvature of the waistband.
      add('band',16,5,v=>trimRow(v,i*(8.2+.5*v),101.25,8.51+v*.81,.54,4.08,.56));
    }
    add('gold',14,3,v=>trimRow(v,-1.11,101.25,11.31,1.14,.16,.12));
  }
  return {panels,cut,clear};
}

// Use the actual frontmost triangle, including the skirt and shoes as occluders.
// Orthographic screen-to-ray picking needs only Vector3 in the slim site bundle.
export function hitTest(panels,camera,x,y,s) {
  const origin=new Vector3(x,y,-1).unproject(camera);
  const dir=camera.getWorldDirection(new Vector3());
  const a=new Vector3(), b=new Vector3(), c=new Vector3(), p=new Vector3(), q=new Vector3(), t=new Vector3();
  const target=new Vector3();
  let nearest=Infinity, item=null;
  for(const panel of panels) {
    const {geo,kind}=panel, idx=geo.index.array, arr=geo.attributes.position.array;
    const bound=geo.boundingSphere;
    t.subVectors(bound.center,origin);
    if(t.lengthSq()-t.dot(dir)**2>bound.radius**2)continue;
    for(let i=0;i<idx.length;i+=3) {
      a.fromArray(arr,idx[i]*3);
      b.fromArray(arr,idx[i+1]*3).sub(a);
      c.fromArray(arr,idx[i+2]*3).sub(a);
      p.crossVectors(dir,c);
      const det=b.dot(p);
      if(abs(det)<1e-8)continue;
      t.subVectors(origin,a);
      const u=t.dot(p)/det;
      if(u<0||u>1)continue;
      q.crossVectors(t,b);
      const v=dir.dot(q)/det;
      if(v<0||u+v>1)continue;
      const d=c.dot(q)/det;
      if(d<=0||d>=nearest)continue;
      target.copy(origin).addScaledVector(dir,d);
      if(kind==='nylon'&&target.y>topEdge(s.kind,s.shoe,s.heel))continue;
      if(kind==='leather'&&s.shoe==='flat'&&target.y>5&&target.z-footprint(panel.side)[1]<13.1)continue;
      nearest=d;
      item={panel,point:target.clone(),normal:p.crossVectors(b,c).normalize()};
    }
  }
  if(item?.normal.dot(dir)>0)item.normal.negate();
  return item;
}

// Compute a local grip in the resting tangent frame. The offset follows the
// pointer in the view plane, with an outward component to clear the leg.
// Only the selected textile deforms, including when the two legs overlap.
export function lift(hit,drag,settings) {
  const {panel,point,normal}=hit, {kind,normals}=panel;
  const fabric=kind==='nylon', blouse=kind==='blouse';
  const strength=settings.tension/100;
  const stretch=(fabric?21.0:blouse?5.5:14.5)*(1.08-.52*strength);
  const displacement=drag.clone(), length=drag.length();
  const amount=stretch*Math.tanh(length/stretch);
  displacement.setLength(amount);
  const dot=displacement.dot(normal);
  displacement.addScaledVector(normal,max(0,amount*.44-dot));
  displacement.y=clamp(displacement.y,fabric?-10:-6,fabric?12:blouse?4:5.5);
  const radius=(fabric?10.9:blouse?12:22)+amount*.21;
  const falloff=fabric ? 1.14+.54*strength:1;
  const weighted=[], rest=panel.geo.attributes.rest.array;
  // A sideways pinch slides to the tangent of the leg. Use the local
  // cross-section, not a rigid offset through the back of the calf.
  const pin=point.clone(), outward=normal.clone();
  const rise=soleHeight(settings.shoe,settings.heel);
  if(fabric&&point.y>12+rise){
    let near=Infinity,row=0;
    const center=new Vector3(), probe=new Vector3();
    for(let r=0;r<=panel.ny;r++){
      const i=r*(panel.nx+1)*3, diff=abs(rest[i+1]-point.y);
      if(diff<near){near=diff;row=i;}
    }
    for(let c=0;c<panel.nx;c++)center.add(probe.fromArray(rest,row+3*c));
    center.multiplyScalar(1/panel.nx);center.y=point.y;
    const towards=displacement.clone();towards.y=0;
    const slide=.93*smooth(towards.length()/9);
    outward.copy(point).sub(center).normalize().lerp(towards.normalize(),slide).normalize();
    pin.copy(center).addScaledVector(outward,point.distanceTo(center));
    displacement.addScaledVector(outward,max(0,.3*amount-outward.dot(displacement)));
  }
  for(let i=0;i<rest.length;i+=3) {
    const dx=rest[i]-pin.x, dy=rest[i+1]-pin.y, dz=rest[i+2]-pin.z;
    const distance=Math.sqrt(dx*dx+dy*dy+dz*dz);
    if(distance>=radius)continue;
    const facing=normals[i]*outward.x+normals[i+1]*outward.y+normals[i+2]*outward.z;
    const side=fabric ? smooth((facing+.09)/.96) : 1;
    const y=rest[i+1]-rise;
    const hem=blouse?smooth((y-103)/6):
      fabric?smooth((y-(settings.shoe==='bare'?-4:settings.shoe==='pump'?6:3))/6):smooth((99-y)/18);
    const w=pow(1-distance/radius,falloff)*side*hem;
    if(w<=0)continue;
    const towards=displacement.x*normals[i]+displacement.y*normals[i+1]+displacement.z*normals[i+2];
    const fold=w*max(0,-towards)+.094*amount*sin((dy*.7+dx*.4+dz*.25)*1.55)*w*(1-w);
    weighted.push(i,w*displacement.x+fold*normals[i],w*displacement.y+fold*normals[i+1],
      w*displacement.z+fold*normals[i+2]);
  }
  return {panel,weighted,amount};
}

export function recoil(seconds,elastic) {
  // Closed-form, independent of frame rate. Contact turns the first overshoot
  // into a much smaller outward ripple instead of passing through the skin.
  const k=seconds*(5.5+elastic*.105);
  return k>=6 ? 0 : abs((cos(k*1.63)+sin(k*1.63)/1.63)*exp(-k));
}

export function deform(panels,grip,scale,wind,time) {
  for(const part of panels){
    const {geo,kind,nx,ny}=part;
    const pull=scale && grip?.panel===part;
    const air=wind && (kind==='skirt'||kind==='blouse');
    if(!pull&&!air&&!part.moved)continue;
    const pos=geo.attributes.position, arr=pos.array, base=geo.attributes.rest.array;
    arr.set(base);
    if(air) {
      const breeze=wind*(.60+.24*sin(time*2.1)+.16*cos(time*3.41+.48));
      const blouse=kind==='blouse';
      for(let r=0;r<=ny;r++) {
        const v=r/ny;
        const free=blouse ? .075*sin(v*PI) : v*v*(1.05+.12*sin(time-v*6));
        const dx=breeze*free, lag=time*4.1-v*3;
        for(let j=0;j<=nx;j++){
          const i=(j+r*(nx+1))*3, a=j*tau/nx;
          const wave=.24*sin(3*a-lag)+.10*sin(7*a+lag*1.46);
          arr[i]+=dx*(.76+wave);
          arr[i+1]+=free*(.15+wave)*wind*.58;
          arr[i+2]+=dx*wave*.64;
        }
      }
    }
    if(pull) {
      const list=grip.weighted;
      for(let j=0;j<list.length;j+=4) {
        const i=list[j];
        arr[i]+=list[j+1]*scale;
        arr[i+1]+=list[j+2]*scale;
        arr[i+2]+=list[j+3]*scale;
      }
    }
    pos.needsUpdate=true;
    if(pull||air)joinNormals(geo,nx,ny);
    else {
      geo.attributes.normal.array.set(part.normals);
      geo.attributes.normal.needsUpdate=true;
    }
    part.moved=Boolean(pull||air);
    geo.computeBoundingSphere();
  }
}
