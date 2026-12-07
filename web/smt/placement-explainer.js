const stages=[
 ['실장 대기','왼쪽 공급대에서만 부품을 가져와요.'],
 ['부품 집기','노즐이 내려와 공급대의 부품을 하나 집습니다.'],
 ['기판으로 이동','들어 올린 부품을 기판 위 빈자리까지 옮깁니다.'],
 ['첫 부품 놓기','기판 위에 첫 부품을 놓았습니다.'],
 ['다음 부품 집기','공급대로 돌아와 두 번째 부품을 집습니다.'],
 ['두 번째 자리로 이동','이번에는 옆 빈자리로 옮깁니다.'],
 ['두 번째 부품 놓기','두 번째 부품을 놓았습니다. 아직 납땜은 하지 않았어요.']
];
const X=[246,246,515,515,258,562,562], Y=[146,146,106,106,144,96,96], Z=[0,45,0,104,43,0,113];
const pos=[{s:[265,281],b:[534,300]},{s:[277,277],b:[581,299]}];
const $=x=>document.getElementById(x);let i=0,running=false,raf=0,timer=0;
const reduced=matchMedia('(prefers-reduced-motion: reduce)');
function chip(x,y,color){return '<g transform="translate('+x+' '+y+')"><path d="M-13-2 -2-6 14-1 2 4z" fill="'+color+'" stroke="#343c34"/><path d="M-13-2 2 4v3l-15-5zM2 4 14-1v4L2 7z" fill="#344440"/><path d="M-11 2l-5 2m10 0 -4 2m16 0 5 2m0-4 5 2" stroke="#d4b679" stroke-width="2"/></g>';}
function move(x,y,z){$('carriage').setAttribute('transform','translate('+x+' '+y+')');$('shaft').setAttribute('transform','translate(0 '+Math.min(z,63)+') scale(1 '+(1+Math.max(0,z-63)/39)+') translate(0 '+(-51*Math.max(0,z-63)/(39+Math.max(0,z-63)))+')');}
function read(){
 const count=Number(i>=3)+Number(i===6);
 $('count').textContent=count;
 $('stage').textContent=stages[i][0];$('detail').textContent=stages[i][1];
 $('supply').innerHTML=pos.map((p,j)=>(j===0?i===0:i<4)?chip(...p.s,'#415354'):'').join('');
 $('pads').innerHTML=pos.map((p,j)=>'<ellipse cx="'+p.b[0]+'" cy="'+p.b[1]+'" rx="14" ry="7" fill="#daba70" opacity=".72"/>'+(j<count?chip(...p.b,'#40504f'):'')).join('');
 const carried=[1,2,4,5].includes(i);
 $('lamp').setAttribute('fill',carried?'#79f0b6':'#d0dfdb');
 $('traveler').innerHTML=carried?chip(X[i]+19,Y[i]+90+Z[i],'#40504f'):'';
}
function mode(open){
 $('machine').classList.toggle('exploded',open);$('explode').setAttribute('aria-pressed',open);$('mode-label').textContent=open?'분해도 · 부품의 역할':'작동 보기 · 집기 → 이동 → 놓기';
 if(open){$('stage').textContent='부품은 각각 무슨 일을 할까?';$('detail').textContent='레일이 노즐을 옮기고, 노즐은 공급대에서 부품을 집어 기판에 놓습니다.';}}
function reset(){clearTimeout(timer);cancelAnimationFrame(raf);running=false;i=0;$('machine').classList.remove('moving');$('play').disabled=false;$('step').disabled=false;move(X[0],Y[0],Z[0]);read();}
function advance(done){
 const prev=i; i=(i+1)%stages.length;
 $('machine').classList.toggle('moving',[2,5].includes(i)); const dx=i===5?47:0;$('route').setAttribute('transform','translate('+(dx/2)+' '+(-dx/8)+')');
 if(reduced.matches){move(X[i],Y[i],Z[i]);read();done?.();return;}
 $('step').disabled=true;
 const start=performance.now();const carried=[1,2,4,5].includes(prev);
 function loop(now){
 const t=Math.min(1,(now-start)/650), p=t*t*(3-2*t);
 const x=X[prev]+(X[i]-X[prev])*p,y=Y[prev]+(Y[i]-Y[prev])*p;
 const lift=X[i]===X[prev]?Z[prev]+(Z[i]-Z[prev])*p:
 (t<.22?Z[prev]*(1-t/.22):t>.82?Z[i]*((t-.82)/.18):0);
 move(x,y,lift);if(carried)$('traveler').innerHTML=chip(x+19,y+90+lift,'#40504f');
 if(t<1)raf=requestAnimationFrame(loop);else{move(X[i],Y[i],Z[i]);read();$('step').disabled=running;done?.();}
 }
 raf=requestAnimationFrame(loop);
}
$('step').onclick=()=>{if($('machine').classList.contains('exploded')){mode(false);read();if(!reduced.matches){$('step').disabled=true;timer=setTimeout(()=>advance(()=>{$('step').disabled=false;}),960);return;}}advance();};
$('reset').onclick=()=>{reset();mode(false);};
$('explode').onclick=()=>{const was=$('machine').classList.contains('exploded');reset();mode(!was);};
$('play').onclick=()=>{const was=$('machine').classList.contains('exploded');reset();mode(false);running=true;$('play').disabled=true;$('step').disabled=true;function repeat(){if(i===6){running=false;$('play').disabled=false;$('step').disabled=false;return;}advance(()=>timer=setTimeout(repeat,reduced.matches?420:520));}timer=setTimeout(repeat,was&&!reduced.matches?980:100);};
$('ticks').innerHTML=Array.from({length:26},(_,j)=>'<path d="M'+(204+j*17)+' '+(165-j*3.19)+'v3" stroke="#284e48" opacity=".64"/>').join('');
reset();

mode(true);
