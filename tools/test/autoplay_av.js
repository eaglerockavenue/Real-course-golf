(async()=>{const g=__game, S=g.S; const out={};
 for (const [ck,hs] of [['av',[0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17]]]) { for (const hi of hs) {
  await g.startHole(hi,{noFly:true,course:ck}); await new Promise(r=>setTimeout(r,400)); const log=[];
  for(let n=0;n<14;n++){ if(S.mode!=='aim') {break;}
   const c=g.CLUBS[S.club]; const pin=g.holes[S.hi].pin; const d=Math.hypot(pin[0]-S.ball[0],pin[1]-S.ball[1]);
   let p=1; if(c.putter){p=Math.min(1,(d*3.281*1.05)/S.puttRange)} else { const full=c.carry/1.09361; p=Math.min(1,(d-Math.min(12,d*0.06))/full); }
   S.mode='meter'; g.fire(Math.max(0.05,p),(n%3===1)?0.09:0); const r=S.play.res; g.finishShot(); S.play=null;
   log.push([c.s, r.landSurf, r.restSurf, r.events.join('+'), S.strokes]);}
  out[ck+(hi+1)]=[S.scores[ck][hi], S.mode, log.map(x=>x[2]+(x[3]?"!":"")).join(",")];
 }}
 return out;})()
