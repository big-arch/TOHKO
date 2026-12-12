/* An editorial illustration, not a physical opacity / warmth model.
   Both samples share a camera, light, yarn and cut. Only DEN and tension differ. */
import { WebGLRenderer, Scene, OrthographicCamera, Mesh, PlaneGeometry,
  ShaderMaterial, Vector3, DoubleSide } from './vendor/three-r187.mjs';

const vertexShader = `
  uniform float tension;
  varying vec2 cloth;
  varying vec3 normalV;
  varying float lift;

  // Gathered diagonally, with a broad bend and narrower creases near the edge.
  float heightAt(vec2 p) {
    float x = p.x, y = p.y;
    float t = x + 0.67*y + 0.21*sin(1.8*y - 0.7*x) + 0.085*y*y;
    float v = t*6.0 + 0.52*sin(2.9*t + y*1.7) - 0.45;
    float roll = 0.178*cos(v) - 0.044*cos(2.0*v+0.5);
    float tuck = 0.048*sin(12.0*t+1.5*x-1.3*y)*smoothstep(-1.2,0.85,-y);
    float wide = 0.175*cos(2.1*x-0.65*y+1.15);
    return (roll+tuck)*(1.0-1.38*(tension-1.0)) + wide;
  }
  void main(){
    vec2 p = position.xy;
    float z = heightAt(p);
    vec2 e = vec2(0.003,0.0);
    vec3 n = vec3(heightAt(p-e.xy)-heightAt(p+e.xy),
                  heightAt(p-e.yx)-heightAt(p+e.yx),2.0*e.x);
    normalV = normalize(normalMatrix*n);
    lift = z;
    cloth = vec2(p.x + 0.064*z, p.y - 0.027*z) / tension;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(p,z,1.0);
  }
`;

const fragmentShader = `
  uniform vec3 baseTone;
  uniform float den;
  uniform float tension;
  uniform float side;
  uniform float sweep;
  uniform int motif;
  varying vec2 cloth;
  varying vec3 normalV;
  varying float lift;

  float grain(vec2 p){
    vec3 h = fract(vec3(p.xyx)*vec3(0.1031,0.1030,0.0973));
    h += dot(h,h.yzx+33.33);
    return fract((h.x+h.y)*h.z);
  }
  // Feather the yarn edges over one pixel to limit moiré on small screens.
  float strands(vec2 grid,float radius){
    vec2 d = abs(fract(grid-0.5)-0.5);
    vec2 aa = max(fwidth(grid)*0.65,vec2(0.001));
    vec2 lines = 1.0-smoothstep(vec2(radius)-aa,vec2(radius)+aa,d);
    float keep = 1.0-smoothstep(0.32,0.68,max(aa.x,aa.y));
    return mix(0.5, max(lines.x,lines.y),keep);
  }
  void main(){
    vec3 n = normalize(normalV);
    if(!gl_FrontFacing) n = -n;
    vec3 l = normalize(vec3(mix(-0.54,1.45,side)+sweep,0.88,mix(1.26,0.43,side)));
    vec3 h = normalize(l+vec3(0.0,0.0,1.0));
    float lit = max(dot(n,l),0.0);
    float grazing = 1.0-clamp(n.z,0.0,1.0);
    float shade = smoothstep(-0.36,0.16,lift);
    float fiber = grain(floor(cloth*440.0));
    vec2 bias = mat2(0.91,-0.414,0.414,0.91)*cloth;
    vec2 knit = vec2(bias.x*43.0,bias.y*61.0);
    knit.x += 0.15*sin(knit.y*6.283);
    float thread = strands(knit,0.155);
    float density = (0.18+den*0.013)/tension;
    float cover = 1.0-exp(-density*(1.48+1.95*grazing));
    cover += 0.12*(thread-0.5);
    if(motif==1){
      vec2 cell = bias*4.25;
      cell.x += 0.5*floor(cell.y);
      float r = length(fract(cell)-0.5);
      float dotMask = 1.0-smoothstep(0.120,0.120+max(fwidth(r),0.006),r);
      cover = mix(cover,0.99,dotMask);
    }else if(motif==2){
      float net = strands(vec2(bias.x+bias.y,bias.y-bias.x)*7.6,0.034+0.0014*den);
      cover = mix(0.18*cover,0.985,net);
      thread = net;
    }
    vec3 warm = baseTone * (0.63+0.21*shade+0.16*lit);
    vec3 yarn = vec3(0.036,0.029,0.049) + 0.035*lit;
    vec3 color = mix(warm,yarn,clamp(cover,0.0,1.0));
    float sheen = pow(max(dot(n,h),0.0),mix(14.0,42.0,side));
    float sparkle = 0.74 + 0.36*fiber + 0.22*thread;
    color += vec3(1.0,0.93,0.87) * sheen*(0.16+0.24*side)*sparkle*(0.37+0.63*cover);
    color += vec3(0.28,0.29,0.37)*pow(grazing,2.4)*cover;
    color += (fiber-0.5)*0.055;
    gl_FragColor = vec4(color,1.0);
  }
`;

const tones = {light:[.96,.79,.67],medium:[.78,.55,.41],deep:[.50,.31,.23]};
const patterns = {plain:0, dot:1, net:2};

export function makeFabric(canvas, context) {
  const renderer = new WebGLRenderer({canvas, context, alpha:false, antialias:false});
  const scene = new Scene();
  const camera = new OrthographicCamera(-1,1,1,-1,0.1,10);
  camera.position.z = 4;
  const uniforms = {
    baseTone:{value:new Vector3()}, den:{value:20}, tension:{value:1},
    side:{value:0}, sweep:{value:0}, motif:{value:0}
  };
  const material = new ShaderMaterial({uniforms, vertexShader, fragmentShader, side:DoubleSide});
  const geometry = new PlaneGeometry(4.4,3.8,156,128);
  const fabric = new Mesh(geometry,material);
  scene.add(fabric);
  renderer.setScissorTest(true);
  renderer.debug.onShaderError=()=>{throw new Error('Fabric shader is unavailable');};

  function draw({width,height,angle,tone,knit,light,den,tension,sweep=0}){
    const ratio = Math.min(window.devicePixelRatio || 1,1.75,1280/width);
    const w=Math.max(1,Math.round(width*ratio/2)), h=Math.max(1,Math.round(height*ratio));
    if(canvas.width!==w*2 || canvas.height!==h){
      renderer.setSize(w*2,h,false);
      camera.right=Math.min(1.22,w/h);
      camera.left=-camera.right;
      camera.top=Math.min(1.6,h/w*camera.right);
      camera.bottom=-camera.top;
      camera.updateProjectionMatrix();
    }
    uniforms.baseTone.value.fromArray(tones[tone]);
    uniforms.motif.value=patterns[knit];
    uniforms.side.value=light==='studio'?1:0;
    uniforms.sweep.value=sweep;
    fabric.rotation.y=angle*Math.PI/180;
    for(let i=0;i<2;i++){
      uniforms.den.value=i?den:20;
      uniforms.tension.value=i?tension:1;
      renderer.setViewport(i*w,0,w,h);
      renderer.setScissor(i*w,0,w,h);
      renderer.render(scene,camera);
    }
  }
  function dispose(){
    geometry.dispose();
    material.dispose();
    renderer.dispose();
  }
  return {draw,dispose};
}
