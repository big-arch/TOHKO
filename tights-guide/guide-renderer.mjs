/* A small studio lit by a broad key and two strip lights. All colours below
   are display-referred. No HDR map, remote model or texture is requested. */
import { WebGLRenderer, OrthographicCamera, Scene, Mesh, PlaneGeometry,
  Vector3, ShaderMaterial, DoubleSide } from './vendor/three-r187.mjs';

const vertexShader=`
  attribute vec3 rest;
  attribute vec3 detail;
  varying vec3 P, N, R, D;
  varying vec2 st;
  void main() {
    P=position; R=rest; N=normal; D=detail; st=uv;
    gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
  }
`;
const studio=`
  varying vec3 P, N, R, D;
  varying vec2 st;
  uniform vec3 eye, key, fibre, wool, skin, patent;
  uniform float den,shine,shineB,motif,knit,band,toe,sockTop,shoe,rise,hem,check,pleats,side,part;
  const float TAU=6.2831853;
  float sat(float x) {return clamp(x,0.,1.);}
  float bell(float x){return exp(-x*x);}
  float grain(vec2 p) {
    vec3 r=fract(vec3(p.xyx)*.1031);
    r+=dot(r,r.yzx+33.33);
    return fract((r.x+r.y)*r.z)-.5;
  }
  float line(float x,float w){
    float aa=max(fwidth(x)*.55,.0001);
    float d=abs(fract(x+.5)-.5);
    return (1.-smoothstep(w-aa,w+aa,d))*(1.-smoothstep(.45,1.,aa));
  }
  float strip(vec3 n, vec3 l, float x, float y){
    vec3 h=normalize(l+eye);
    vec3 t=normalize(vec3(h.z,0.,-h.x));
    return pow(sat(dot(n,h)),4.)*bell(dot(n,t)*x)*bell(dot(n,cross(h,t))*y);
  }
  float ao(){
    float shade=mix(.66,1.,smoothstep(-4.,13.,hem-P.y));
    float between=1.-.18*bell(P.x/5.8)*smoothstep(7.,49.,P.y);
    return shade*between*(.84+.16*smoothstep(1.,10.,P.y));
  }
  float lit(vec3 n){return sat(dot(n,key)*.52+.5);}
  vec3 fill(vec3 n){
    return vec3(1.,.945,.895)*(.37+.76*lit(n)) + vec3(.105,.122,.163)*sat(dot(n,vec3(.8,.38,-.32)));
  }
`;
const skinShader=studio+`
  void main() {
    vec3 n=normalize(N);
    float glint=strip(n,key,3.,1.83);
    float knee=bell((D.x-44.)/4.5)*sat(n.z);
    float pores=grain(R.xy*34.+R.z);
    vec3 tint=skin*vec3(1.,1.-.085*knee,1.-.080*knee);
    vec3 c=tint*(.57+.54*lit(n)+.04*n.y)*vec3(1.,.983,.965);
    c+=vec3(.086,.074,.070)*glint + vec3(.085,.062,.05)*pow(1.-sat(dot(n,eye)),3.);
    c+=.018*pores;
    gl_FragColor=vec4(c*ao(),1.);
  }
`;

const fabricShader=studio+`
  void main(){
    // Compare two finishes under one light. The main fitting room uses the same finish on both sides.
    float surfaceShine = side < 0. ? shine : shineB;
    float head=sockTop-R.y;
    if(head<0.)discard;
    vec3 n=normalize(N);
    if(!gl_FrontFacing)n=-n;
    float face=sat(dot(n,eye));
    float edge=pow(1.-face,1.55);
    float circum=(st.x-.5)*TAU;
    // Tangents give the local change of area as the cloth is pulled away.
    float oldArea=length(cross(dFdx(R),dFdy(R)));
    float newArea=length(cross(dFdx(P),dFdy(P)));
    float dilation=clamp(newArea/max(oldArea,1e-6),.78,5.);
    float relief=length(P-R);
    float pull=smoothstep(.03,3.2,relief);
    vec2 cm=vec2((st.x-.5)*36.,D.x);
    vec2 thread=cm*vec2(5.,7.3)*knit;
    float coverage=1.-exp(-.046*pow(den,.91));
    float variations=.051*cos(circum*2.+D.x*.094)+.031*sin(D.x*.49+cos(circum)*3.);
    float depth=coverage*(1.+variations*(1.-coverage));
    float opacity=mix(depth,1.,edge*(.58+.42*depth));
    opacity+=.16*(1.-depth)*(1.-face*face);
    opacity*=inversesqrt(max(1.,dilation+.9*pull));
    // Two interlocking legs of a loop emerge only at useful magnification.
    float wave=.21*cos(thread.y*TAU);
    float warp=max(line(thread.x+wave,.112),line(thread.x-wave,.112));
    float weft=line(thread.y,.094);
    float yarn=(.9*warp+.4*weft)*(1.-smoothstep(.28,.85,max(fwidth(thread.x),fwidth(thread.y))));
    float weave=.16*yarn;
    float printTone=0.;
    if(motif==1.){
      vec2 g=cm/vec2(2.8,2.9);
      g.x+=mod(floor(g.y),2.)*.5;
      float d=length(fract(g)-.5);
      float aa=max(fwidth(d),.002);
      printTone=1.-smoothstep(.082-aa*.55,.082+aa*.55,d);
    } else if(motif==2.){
      float mask=max(line(cm.x*1.26+cm.y,.066),line(cm.x*1.26-cm.y,.066));
      opacity*=.22;
      printTone=mask;
    } else if(motif==3.){
      float seam=min(st.x,1.-st.x)*36.;
      printTone=1.-smoothstep(.105,.138+fwidth(seam)*.42,seam);
    } else if(motif==4.){
      printTone=.42*line(cm.x*1.5,.15);
    }
    float border=0.;
    if(sockTop<90.&&head<6.1) {
      float stepOut=1.-smoothstep(4.90,5.04,head);
      float rim=1.-smoothstep(.72,.84,head);
      border=band==0. ? .58*rim+.21*stepOut : .95*stepOut;
      if(band==2.) {
        vec2 lace=vec2(cm.x*1.58,head*2.);
        float scallop=.46*cos(cm.x*3.14159);
        float flower=sin(lace.x*2.)*cos(lace.y*2.)+.58*cos(lace.x*4.)*sin(lace.y*1.6);
        float petals=smoothstep(-.31,.23,flower);
        border=max(rim,(1.-smoothstep(5.,5.1,head+scallop))*(.25+.67*petals));
        border=max(border,1.-smoothstep(.09,.22,abs(head+scallop-4.87)));
      }
    }
    float tip=toe*smoothstep(.872,.875,1.-st.y);
    float stitch=toe*(1.-smoothstep(.001,.003,abs(1.-st.y-.875)));
    float accent=max(max(printTone,border),max(.61*tip,stitch));
    opacity=mix(opacity,1.,accent*.95);
    float light=strip(n,key,2.7+surfaceShine*4.,1.48+.96*surfaceShine);
    float soft=strip(n,normalize(vec3(.94,.58,.28)),5.3,1.48);
    float rim=strip(n,normalize(vec3(.62,.38,-.97)),7.,2.);
    vec3 c=fibre*fill(n);
    float sparkle=grain(floor(cm*36.));
    c+=vec3(1.,.96,.94)*(.16*lit(n)+.025+.06*(1.-edge))*(.43+.57*(1.-coverage));
    c*=(1.-weave)*(1.-.27*accent);
    c+=vec3(1.,.966,.937)*((.012+.39*surfaceShine*surfaceShine)*light+(.016+.135*surfaceShine)*soft)
       + vec3(.89,.915,1.)*(.055+.27*surfaceShine)*rim;
    float longGlow=strip(n,normalize(vec3(-.76,.13,.68)),5.9,1.35);
    c+=vec3(.207,.197,.188)*longGlow*surfaceShine;
    c+=sparkle*(.024+.018*surfaceShine+.055*light*surfaceShine);
    float glimmer=strip(n,normalize(vec3(.97,.08,-.52)),10.5,1.9);
    c+=surfaceShine*vec3(.15,.14,.15)*glimmer;
    c*=mix(.69,1.,sqrt(face));
    c*=ao();
    c+=.09*pull+.048*yarn*(.46+light);
    opacity+=.092*yarn*(1.-opacity);
    if(!gl_FrontFacing)opacity*=.51;
    gl_FragColor=vec4(c,sat(opacity));
  }
`;

const clothShader=studio+`
  // 0 = pleats, 1 = shirt, 2 = tailored shorts, 3 = waistband, 4 = buckle, 5 = pencil skirt
  vec3 plaid(vec2 p,vec3 c) {
    float m=line(p.x,.171)+line(p.y,.162);
    vec3 pale=check==1.?vec3(.74,.61,.39):check==2.?vec3(.86,.75,.68):vec3(.96,.90,.74);
    vec3 stripe=check==1.?vec3(.76,.34,.20):check==2.?vec3(.15,.08,.11):vec3(.39,.18,.105);
    c=mix(c,c*.42,m*.39);
    c=mix(c,pale,.24*max(line(p.x-.249,.058),line(p.y-.24,.055)));
    c=mix(c,pale,.71*max(line(p.x-.246,.012),line(p.y-.24,.012)));
    c=mix(c,stripe,.84*max(line(p.x+.31,.018),line(p.y+.31,.018)));
    float threads=line((p.x+p.y)*24.,.19);
    return c+vec3(.045*threads);
  }
  void main(){
    vec3 n=normalize(N);
    if(!gl_FrontFacing)n=-n;
    float sheen=strip(n,key,2.9,1.88);
    float grainy=grain(vec2(st.x*2100.,D.x*37.));
    vec3 c=wool;
    if(part==5.){
      vec2 p=vec2((st.x-.5)*12.,D.x/8.35);
      if(check>0.)c=plaid(p,c);
      float silk=strip(n,key,4.3,1.1);
      float rim=strip(n,normalize(vec3(.83,.2,-.49)),5.,1.7);
      float hemLine=bell((D.y-.77)/.12);
      float dart=D.z+.015;
      float edge=bell(dart*54.)*smoothstep(6.,13.,D.x);
      float seam=bell((dart-.013)*126.)*smoothstep(6.,13.,D.x);
      c=c*(.38+.66*lit(n))+.012*grainy;
      c+=vec3(.13,.12,.14)*silk+vec3(.117,.114,.15)*rim;
      c*=.72+.28*smoothstep(2.,6.,D.x);
      c*=1.-edge*.54;
      c+=.041*seam+.032*hemLine;
      if(!gl_FrontFacing)c*=.25;
    } else if(part==0.||part==2.){
      vec2 p=vec2((st.x-.5)*(part==0.?12.:6.),D.x/8.35);
      if(check>0.)c=plaid(p,c);
      float bottom=st.y*(102.+rise-hem);
      float aoFold=part==0. ? .80+.20*D.y : 1.;
      float thread=line((p.x+p.y*1.6)*18.,.16);
      float seam=(1.-smoothstep(.034,.078,abs(bottom-1.02)))*(.25+.75*line(p.x*14.,.32));
      c=(c*fill(n)+vec3(.035,.039,.061)*sheen)*aoFold;
      c+=grainy*.022+.011*thread+.068*seam;
      c*=mix(.75,1.,smoothstep(98.1,100.,R.y-rise)+smoothstep(1.,4.8,99.4+rise-R.y));
      if(part==2.)c*=.89;
      if(!gl_FrontFacing)c*=.32;
    } else if(part==1.){
      float front=abs(st.x-.5);
      vec3 cream=vec3(.958,.918,.833);
      float seam=1.-smoothstep(.003,.004,abs(front-.019));
      float rib=line(st.x*170.,.22);
      c=cream*(.65+.40*lit(n))*(.94+.049*D.y-.021*rib)+.08*sheen+.025*grainy;
      c*=1.-.17*seam;
      vec2 d=vec2(front*85.,mod(P.y-rise-103.,7.)-3.5);
      float pearl=length(d);
      c*=1.-.42*bell((pearl-.53)/.14);
      c+=vec3(.13)*(1.-smoothstep(.21,.51,pearl));
      c*=.76+.24*smoothstep(102.4,105.,P.y-rise);
    } else if(part==3.){
      c=vec3(.088,.073,.073)*fill(n)+.11*sheen+.018*grainy;
      float thread=1.-smoothstep(.006,.018,abs(abs(st.y-.5)-.424));
      c+=.14*thread*line(st.x*184.,.34);
    } else {
      c=vec3(.98,.747,.455)*(.54+.51*lit(n))+.29*sheen;
      c*=.76+.24*sin(n.z*19.+.47*P.x+P.y);
    }
    gl_FragColor=vec4(c,1.);
  }
`;
const shoeShader=studio+`
  // Upper, welt, sole, heel and small metal keeper
  void main() {
    vec3 n=normalize(N);
    float l=lit(n), z=D.x;
    float gleam=strip(n,key,9.,4.);
    float soft=strip(n,normalize(vec3(.76,.61,.28)),3.7,2.);
    float rim=strip(n,normalize(vec3(.73,.22,-.97)),7.,1.9);
    float g=grain(P.xz*19.);
    vec3 c=vec3(.058,.051,.057);
    if(shoe==3.){
      // Softboxes reflected in patent leather. A slim warm edge
      // light separates the heel from the dark stocking at grazing angles.
      vec3 front=normalize(vec3(-.45,.76,.38));
      float ribbon=strip(n,front,15.,3.6);
      float windowLight=strip(n,normalize(vec3(.78,.61,-.09)),10.,2.8);
      float grazing=pow(1.-abs(dot(eye,n)),3.);
      float ceiling=smoothstep(.12,.88,n.y);
      float polished=.24*soft+.095*ceiling+.29*grazing;
      float spec=.94*gleam+.72*rim+.88*ribbon+.70*windowLight;
      if(part==0.||part==3.){
        c=patent*(.45+.58*l)+.009*l+.006*g;
        c+=vec3(.44,.451,.53)*polished+vec3(.98,.94,.875)*spec;
        if(part==3.){
          float lineLight=bell((dot(n,eye)-.72)*10.)*sat(n.x+.38);
          c+=vec3(.31,.28,.25)*lineLight;
          if(P.y<.44)c=vec3(.044,.036,.042)+.025*l;
          else if(P.y<.69)c=vec3(.79,.575,.313)*(.39+l*.42)+spec*.53;
        }
      }else if(part==1.){
        c=mix(vec3(.037,.026,.021),patent,.72)+.049*l+.085*soft+.15*gleam;
      }else{
        c=mix(vec3(.046,.029,.036),vec3(.27,.038,.063),smoothstep(.4,3.,P.y));
        c*=.58+.54*l;
        c+=.014*g+.033*soft;
      }
      gl_FragColor=vec4(c*(.72+.28*smoothstep(.0,3.,P.y)),1.);
      return;
    }
    if(part==0.){
      if(shoe==1.&&P.y>4.45+.27*abs(D.y)&&z<14.2)discard;
      float strap=shoe==1.?0.:(1.-smoothstep(1.58,1.68,abs(z-10.2)))*smoothstep(.3,.6,D.z);
      float fold=smoothstep(10.,12.,z)*(1.-smoothstep(14.,18.,z))*sin(z*6.+D.y*.9);
      float piping=abs(D.y)*.221+max(z-18.,0.)*.147;
      float stitch=(1.-smoothstep(.014,.044,abs(piping-.98)))*line((z+D.y)*2.75,.37);
      c+=vec3(.044,.043,.048)*l+vec3(.115,.112,.115)*soft+.012*g;
      c+=vec3(.47,.449,.438)*gleam+vec3(.36,.37,.40)*rim;
      c*=1.+fold*.115;
      c=mix(c,vec3(.071,.055,.052)+gleam*.15+soft*.08,strap);
      c+=.23*stitch*smoothstep(.01,.93,D.z);
      c*=.48+.52*smoothstep(.16,.87,D.z);
    } else if(part==4.){
      c=vec3(.926,.696,.387)*(.5+.5*l)+gleam*.6;
    } else {
      c=.72*c+.024*l+.012*g;
      if(part==1.)c+=.084*l+.1*soft+.09*gleam;
      if(part==2.)c+=line(z*2.7,.17)*.027;
    }
    gl_FragColor=vec4(c*(.64+.36*smoothstep(0.,4.,P.y)),1.);
  }
`;
const groundFragment=`
  uniform vec3 key, leftFoot, rightFoot;
  uniform float shoe, toeShift;
  varying vec3 P;
  float shadow(vec2 p, float x, float z, float rot) {
    vec2 v=p-vec2(x,z);
    vec2 q=vec2(cos(rot)*v.x-sin(rot)*v.y,sin(rot)*v.x+cos(rot)*v.y);
    float width=shoe==0.?4.72:5.6;
    float close=length((q-vec2(0.,8.7))/vec2(width,15.3));
    float soft=length((q-vec2(0.,9.))/vec2(9.,23.));
    vec2 projected=v+key.xz*9.-vec2(0.,5.);
    vec2 ax=normalize(key.xz);
    float shade=length(vec2(dot(projected,ax)/30.,dot(projected,vec2(-ax.y,ax.x))/9.6));
    if(shoe==3.){
      // A pump touches the floor only at the ball of the foot and heel tip.
      vec2 toe=(q-vec2(0.,14.1+toeShift))/vec2(4.13,6.15);
      vec2 tip=(q-vec2(0.,-1.44))/vec2(.81,.93);
      float contact=.75*exp(-pow(dot(toe,toe),2.))+.87*exp(-dot(tip,tip));
      float arch=length((q-vec2(0.,6.))/vec2(4.2,12.));
      return contact+.22*exp(-arch*arch)+.19*exp(-soft*soft)+.24*exp(-shade*shade);
    }
    return .66*exp(-pow(close,4.))+.28*exp(-soft*soft)+.26*exp(-shade*shade);
  }
  void main(){
    float a=shadow(P.xz,leftFoot.x,leftFoot.y,leftFoot.z)+shadow(P.xz,rightFoot.x,rightFoot.y,rightFoot.z);
    vec2 d=P.xz+key.xz*30.;
    a+=.19*exp(-dot(d,d)*.00115);
    gl_FragColor=vec4(.15,.096,.085,clamp(a,0.,.88));
  }
`;

const cuts={skirt:0,blouse:1,shorts:2,band:3,gold:4,slit:5};
const shoes={leather:0,welt:1,sole:2,heel:3,bit:4};
const lights={studio:[-.63,.58,.54],window:[.88,.26,-.16],evening:[-.98,.24,-.48]};
const fabrics={plain:0,dot:1,net:2,seam:3,rib:4};
const ornaments={plain:0,piping:1,lace:2};
const deg=Math.PI/180;
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
function rgb(target,color){
  const n=parseInt(color.slice(1),16);
  target.set(n>>16&255,n>>8&255,n&255).multiplyScalar(1/255);
}

export function framing(s,model) {
  const foot=model.soleHeight(s.shoe,s.heel), top=model.topEdge(s.kind,s.shoe,s.heel);
  // Target x, y, z, vertical field, then minimum width in cm.
  const wide=s.stance==='wide', step=s.stance==='step';
  const poses={all:[0,53+foot*.5,step?8:6,step?127+foot:124+foot], hem:[0,102+foot-s.length*.55,0,s.length+19],
    band:[0,Math.min(81+foot,top-2),2,36], knee:[0,49+foot,3,43],
    shin:[0,27+foot,1,42], foot:[step?-3:0,s.shoe==='pump'?9.6:9+foot,step?11:9,wide?56:53]};
  const pose=poses[s.view]||poses.all;
  // Both toes should stay in shot even on a tall phone and at a side angle.
  const width={foot:step||wide?72:64,shin:wide?48:40,knee:wide?42:37,band:45,hem:52};
  return [...pose,width[s.view]||pose[3]*.82];
}

export function createStudio(canvas,gl,model) {
  const renderer=new WebGLRenderer({canvas,context:gl,alpha:true,antialias:true});
  renderer.setClearColor(0,0);
  renderer.debug.onShaderError=(context,program,vertex,fragment)=>{
    throw new Error(context.getShaderInfoLog(fragment)||context.getShaderInfoLog(vertex)||context.getProgramInfoLog(program));
  };
  const scene=new Scene(), camera=new OrthographicCamera(-1,1,1,-1,1,650);
  const values={};
  for(const name of ['eye','key','fibre','wool','skin','patent','leftFoot','rightFoot'])values[name]={value:new Vector3()};
  for(const name of ['den','shine','shineB','motif','knit','band','toe','sockTop','shoe','toeShift','rise','hem','check','pleats'])values[name]={value:0};
  const floor=new PlaneGeometry(510,510);
  floor.rotateX(-Math.PI/2);
  const shadow=new Mesh(floor,new ShaderMaterial({uniforms:values,transparent:true,depthWrite:false,
    vertexShader:'varying vec3 P;void main(){P=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader:groundFragment}));
  shadow.renderOrder=-2;
  scene.add(shadow);
  const body=model.figure(scene,(name,side)=>{
    const hosiery=name==='nylon';
    const fragmentShader=hosiery?fabricShader:name==='skin'?skinShader:
      name in cuts?clothShader:shoeShader;
    const material=new ShaderMaterial({
      vertexShader,fragmentShader,
      uniforms:{...values,side:{value:side},part:{value:cuts[name]??shoes[name]??0}},
      transparent:hosiery,depthWrite:!hosiery,
      side:DoubleSide
    });
    return material;
  });
  let layout=null,grip=null,halfHeight=1;
  const right=new Vector3(),up=new Vector3(),aim=new Vector3();
  function draw(s,frame) {
    const {width,height,dpr,pose,yaw,pitch,zoom,wind,time,power}=frame;
    const w=Math.max(1,Math.round(width*dpr)),h=Math.max(1,Math.round(height*dpr));
    if(canvas.width!==w||canvas.height!==h)renderer.setSize(w,h,false);
    const next=[s.length,s.folds,s.shoe,s.heel,s.cut,s.stance].join('/');
    if(next!==layout) {
      body.cut(s);layout=next;grip=null;
      values.leftFoot.value.fromArray(model.footprint(-1,s.shoe,s.stance));
      values.rightFoot.value.fromArray(model.footprint(1,s.shoe,s.stance));
    }
    const rise=model.soleHeight(s.shoe,s.heel);
    const data={den:s.den,shine:s.gloss/3,shineB:(s.glossB??s.gloss)/3,knit:s.knit,motif:fabrics[s.pattern],
      band:ornaments[s.band],toe:Number(s.toe),sockTop:model.topEdge(s.kind,s.shoe,s.heel),
      shoe:{bare:0,flat:1,loafer:2,pump:3}[s.shoe],rise,toeShift:model.toeShift(s.heel),hem:102+rise-s.length+(s.cut==='shorts'?7:0),
      check:s.check,pleats:s.folds};
    for(const name in data)values[name].value=data[name];
    rgb(values.wool.value,s.wool);rgb(values.fibre.value,s.tint);rgb(values.skin.value,s.skin);
    rgb(values.patent.value,s.patent);
    values.key.value.fromArray(lights[s.light]).normalize();
    const eye=values.eye.value;
    eye.set(Math.sin(yaw*deg)*Math.cos(pitch*deg),Math.sin(pitch*deg),Math.cos(yaw*deg)*Math.cos(pitch*deg));
    halfHeight=.5*Math.max(pose[3],pose[4]*height/width)/zoom;
    camera.left=-halfHeight*width/height;
    camera.right=-camera.left;
    camera.top=halfHeight;
    camera.bottom=-halfHeight;
    camera.updateProjectionMatrix();
    aim.set(pose[0],pose[1],pose[2]);
    camera.position.copy(aim).addScaledVector(eye,300);
    camera.lookAt(aim);
    camera.updateMatrixWorld();
    right.setFromMatrixColumn(camera.matrixWorld,0);up.setFromMatrixColumn(camera.matrixWorld,1);
    model.deform(body.panels,grip,power,wind,time);
    renderer.render(scene,camera);
  }
  function pick(x,y,s) {
    const point=model.hitTest(body.panels,camera,x,y,s);
    return point&&['nylon','skirt','blouse'].includes(point.panel.kind) ? point : null;
  }
  function pull(hit,dx,dy,s) {
    const delta=right.clone().multiplyScalar(dx*halfHeight).addScaledVector(up,dy*halfHeight);
    grip=model.lift(hit,delta,s);
  }
  // Follow an actual point in the current camera. A keyboard tug is possible
  // from either side of the garment, and never acts through an opaque hem.
  function target(s) {
    let last=null;
    for(const side of [-1,1]) {
      const piece=body.panels.find(p=>p.kind==='nylon'&&p.side===side);
      const probe=new Vector3();
      const index={all:13,knee:9,shin:14,foot:17,band:s.kind==='overknee'?6:4,hem:4}[s.view]||13;
      const row=Math.round(index*piece.ny/30);
      const center=new Vector3();
      for(let i=0;i<piece.nx;i++){
        probe.fromBufferAttribute(piece.geo.attributes.rest,row*(piece.nx+1)+i);
        center.add(probe);
      }
      center.multiplyScalar(1/piece.nx).project(camera);
      const x=clamp(center.x,-.84,.84), y=clamp(center.y,-.76,.76);
      const hit=pick(x,y,s);
      if(hit?.panel.kind==='nylon')return hit;
      if(hit)last=hit;
    }
    return last;
  }
  function dispose() {
    body.clear();floor.dispose();shadow.material.dispose();renderer.dispose();
  }
  return {draw,pick,pull,target,dispose};
}
