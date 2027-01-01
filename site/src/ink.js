// Ink brain: two mirrored hemispheres of ink whose folds drift slowly.
// Only the right half is computed, then mirrored, so symmetry is exact and the cost halves.
// inkBrain(canvas, {speed:1, seed:7, folds:1, grow:true, still:false})
export function inkBrain(cv,o={}){
  const {speed=1,seed=7,folds=1,grow=true,still=false}=o,W=372,H=211,hw=W/2;
  const ctx=cv.getContext('2d'),low=document.createElement('canvas');low.width=W;low.height=H;
  const lx=low.getContext('2d'),im=lx.createImageData(W,H),d=im.data,dpr=Math.min(2,window.devicePixelRatio||1);
  cv.width=774*dpr;cv.height=440*dpr;
  const P=new Uint8Array(512);{let s=seed*9301+49297,a=[...Array(256).keys()];for(let i=255;i>0;i--){s=(s*9301+49297)%233280;const j=s/233280*(i+1)|0;[a[i],a[j]]=[a[j],a[i]]}for(let i=0;i<512;i++)P[i]=a[i&255]}
  const fade=t=>t*t*t*(t*(t*6-15)+10),G=(h,x,y,z)=>{h&=15;const u=h<8?x:y,v=h<4?y:h==12||h==14?x:z;return((h&1)?-u:u)+((h&2)?-v:v)};
  function N(x,y,z){const X=Math.floor(x),Y=Math.floor(y),Z=Math.floor(z);x-=X;y-=Y;z-=Z;const u=fade(x),v=fade(y),w=fade(z),
    A=P[X&255]+(Y&255),B=P[(X+1)&255]+(Y&255),q=Z&255,L=(a,b,t)=>a+(b-a)*t,g=(a,zz)=>P[(P[a&511]+((q+zz)&255))&511];
    return L(L(L(G(g(A,0),x,y,z),G(g(B,0),x-1,y,z),u),L(G(g(A+1,0),x,y-1,z),G(g(B+1,0),x-1,y-1,z),u),v),
             L(L(G(g(A,1),x,y,z-1),G(g(B,1),x-1,y,z-1),u),L(G(g(A+1,1),x,y-1,z-1),G(g(B+1,1),x-1,y-1,z-1),u),v),w)}
  const sm=(a,b,x)=>{x=Math.min(1,Math.max(0,(x-a)/(b-a)));return x*x*(3-2*x)};
  // the ink colours: pale bleed, wet edge, dry core
  const C0=[135,206,235],C1=[4,127,162],C2=[0,52,72];
  const F=new Float32Array(hw*H),B=new Float32Array(hw*H);
  function frame(t){
    const g=grow?1-Math.pow(1-Math.min(1,t/3.4),3):1,z=t*.075;
    // pass 1: the body, and a fold field whose whole-number contours will become the folds
    for(let j=0,k=0;j<H;j++){const y=(j/H-.5)*2.44;
      for(let i=0;i<hw;i++,k++){const x=(i+.5)/hw*2.153;
        const wx=x+N(x*1.7,y*1.7,z)*.11,wy=y+N(x*1.7+9,y*1.7,z+4)*.09;
        // one hemisphere from above: widest behind the middle, narrower at the front
        const wide=.90+.12*wy-.05*wy*wy;
        B[k]=1-Math.hypot(Math.max(0,wx-.02)/wide,wy*1.02);
        const qx=N(x*2+3,y*2,z)*.55,qy=N(x*2,y*2+7,z+5)*.55;
        F[k]=(N((x+qx)*2.1*folds,(y+qy)*2.1*folds,z*.9+2)+.30*N((x+qy)*4.1*folds,(y-qx)*4.1*folds,z*1.2+8))*2.7+.5;
      }}
    // pass 2: distance to the nearest contour, in pixels, so every fold has an even, pen-like width
    for(let j=0,k=0;j<H;j++){const y=(j/H-.5)*2.44;
      for(let i=0;i<hw;i++,k++){const x=(i+.5)/hw*2.153,f=F[k];
        const gx=(i<hw-1?F[k+1]:f)-(i?F[k-1]:f),gy=(j<H-1?F[k+hw]:f)-(j?F[k-hw]:f),gr=Math.hypot(gx,gy)*.5+.018;
        const dist=Math.abs(f-Math.round(f))/gr*.81,body=B[k];
        const press=N(x*3.2,y*3.2,z*1.4+30),fray=N(x*13,y*13,z*2)*.034+N(x*31,y*31,z*2.5)*.026;
        const open=.55+2.3*press+.9*(1-sm(0,.35,body));                       // folds open near the rim
        const fold=(dist-open)*.075,mid=(x*75-.9-2.2*Math.abs(y)**4)*.07; // and the fissure down the middle
        let v=Math.min(body*1.5+.02,fold+.05,mid+.03)+fray-(1-g)*(.22+x*1.05);
        const a0=sm(-.10,.05,v),a1=sm(-.03,.07,v),a2=sm(.07,.19,v+press*.05);
        let r=C0[0]+(C1[0]-C0[0])*a1,gg=C0[1]+(C1[1]-C0[1])*a1,b=C0[2]+(C1[2]-C0[2])*a1;
        r+=(C2[0]-r)*a2;gg+=(C2[1]-gg)*a2;b+=(C2[2]-b)*a2;
        const al=255*a0*(.30+.70*a1);
        for(const X of[hw+i,hw-1-i]){const q=(j*W+X)*4;d[q]=r;d[q+1]=gg;d[q+2]=b;d[q+3]=al}
      }}
    lx.putImageData(im,0,0);ctx.clearRect(0,0,cv.width,cv.height);ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality='high';
    const h=cv.height,w=h*W/H;ctx.filter=`blur(${(.9*dpr).toFixed(1)}px)`;ctx.drawImage(low,(cv.width-w)/2,0,w,h);ctx.filter='none';
  }
  const calm=still||matchMedia('(prefers-reduced-motion:reduce)').matches;
  if(calm){frame(9);return{frame}}
  let t0=null,last=0,vis=true;new IntersectionObserver(e=>vis=e[0].isIntersecting).observe(cv);
  (function loop(n){if(t0===null)t0=n;if(vis&&n-last>40){last=n;frame((n-t0)/1000*speed)}requestAnimationFrame(loop)})(performance.now());
  return{frame}
}
