
const ad={"暗影战斧": 80, "冷静之靴": 0, "强者破军": 150, "纯净苍穹": 80, "碎星锤": 90, "名刀·司命": 75, "抵抗之靴": 0, "陨星": 35, "日冕": 35, "风暴巨剑": 75, "荆棘护手": 35, "迅捷长矛": 35, "精钢锻刀": 0, "铁剑": 20, "元流结晶": 0, "红玛瑙": 0, "布甲": 0, "附魔之羽": 0, "匕首": 0, "神速之靴": 0}, base=[["1抓取 · 强化", 362], ["11", 3653], ["11 · 强化", 4655], ["12", 1168], ["12 · 强化", 1825], ["21", 556], ["21 · 强化", 709], ["22", 654], ["22 · 强化", 816], ["大招", 463]]
function rate(armor,flat,pct=0){return 600/(600+Math.max(0,armor-flat)*(1-pct))}
function fit(a,b,d,p){if(!b||d<=0)return ['—','—','—'];let k=(b-a)/d;return [b-a,k.toFixed(3),p===''?'待填物穿':(k/rate(400,+p)).toFixed(3)]}
// Measured at level 15, 150 item AD, full-health 15000 HP / 400 armor dummy.
// User screenshots, ascending ranks. No equipment. Tooltip values at capture, not post-armor hits.
const panels={
 ultimate:[375,535,695],
 grab:[294,344,394,444,494,544],
 slam:[428,500,572,644,716,788], hpPct:[10,12,14,16,18,20],
 flurry:[238,278,318,358,398,438],kick:[410,480,550,620,690,760],
 leap:[532,622,712,802,892,982], heal:[200,240,280,320,360,400],
 recovery:[300,360,420,480,540,600], mitigation:[25,30,35,40,45,50],
 legSeconds:[8.5,8.2,7.9,7.6,7.3,7]
}
// Tooltip changes for +150 AD. The displayed 188-point slam increase is rounded.
function tooltip(A,[one,two]){
 const at=(field,rank,k)=>rank?panels[field][rank-1]+k*A:null
 return {grab:at('grab',one,.8),slam:at('slam',one,1.25),flurry:at('flurry',one,.7),
         kick:at('kick',two,1.1),leap:at('leap',two,1.5)}
}
function reference(key,[one,two,ult]){
 const valid=n=>Number.isInteger(n)&&n>=1&&n<=6
 if(key==='A')return true
 if(key.startsWith('边'))return valid(one)
 if(key==='11'||key==='1'||key==='11*')return valid(one)
 if(key==='大招')return Number.isInteger(ult)&&ult>=1&&ult<=3
 if(['22','22*'].includes(key))return valid(two)
 return ['12','12*','21','21*'].includes(key)&&valid(one)&&valid(two)
}
// Bare tooltips already include the player's runes. Never add total hero AD.
function equipmentAD(items,stack=0){
 return items.reduce((t,n)=>t+ad[n],0)+(items.includes('名刀·司命')?3.75*stack:0)
}
function run(items,stack,M,h,armor,seq,scenario,ranks,level=15,shield=0,attack=null){
 const has=n=>items.includes(n), A=equipmentAD(items,stack)
 const flat=100+(has('暗影战斧')?Math.round(90+90*(level-1)/14):0),pct=has('碎星锤')?.3:0
 const immune=scenario??0
 if(!(immune>=0&&immune<=100))throw Error('伤害免疫需在 0 至 100 之间')
 const f=(1-immune/100)*rate(armor,flat,pct), ref=rate(400,100), log=[], notes=new Set()
 function take(hit){
  const absorbed=Math.min(shield,hit)
  shield-=absorbed
  h=Math.max(0,h-(hit-absorbed))
 }
 let potential=0; const start=h
 if(A>150)notes.add('当前物攻超出两组实验范围，结果为外推。')
 for(const key of seq){
  if(!h)break
  if(!reference(key,ranks))throw Error('该等级缺少样本')
  const plus=key.endsWith('*'),n=key.replace(/[*]$/,''),rank=ranks[0]-1
  const panel=tooltip(A,ranks),basePanel=tooltip(0,[6,6])
  let raw,count=1
  if(n==='A'){
   raw=attack??(395+A)
  }else if(n==='边11'){
   // Provisional single slam, no grab or built-in attack.
   raw=(panel.slam+panels.hpPct[rank]*M/100)*(plus?1.25:1)
  }else if(n==='1'){
   raw=[276,309,342,376,409,442][rank]/ref+.8*(A-150)
  }else if(key==='11*'){
   // Enhanced 11: only max-rank bare (4655) and the Han Xin sword series
   // 4540..4990 exist. Other levels are extrapolated from that curve; the
   // max-HP term reuses ordinary 11.
   raw=([4540,4630,4720,4810,4900,4990][rank]/ref)+3.353*(A-150)+panels.hpPct[rank]/100*(M-15000)
   notes.add('强化 11 含自带普攻。除满级裸装外按破军实测曲线外推，最大生命项沿用普通 11。')
  }else if(n==='11'){
   // Full combo measurements include more than the slam tooltip.
   raw=([2081,2439,2793,3145,3495,3841][rank]/ref)+(188/150/ref)*(A-150)+panels.hpPct[rank]/100*(M-15000)
  }else if(n==='12'){
   count=plus?5:4
   // Working rounding model: keep fractional tooltip until each mitigated hit.
   raw=count*panel.flurry*(plus?1.25:1)
   notes.add('12 含顶膝，普通共 4 段，强化共 5 段。')
  }else if(n==='21'){
   // Hypothesis: execution uses missing HP after initial damage. Enhanced
   // first-hit estimates 631 / 768 inferred from full-HP Han Xin totals only.
   raw=plus?(631+137*A/150)/ref+1.25*(panels.kick[ranks[1]-1]-basePanel.kick):panel.kick
   const boost=has('强者破军')&&h<M/2
   const factor=f*(boost?1.3:1)
   const kick=Math.floor(raw*factor+1e-9)
   take(kick)
   const execute=h===0?0:Math.floor((M-h)*(plus?.1875:.15)*factor+1e-9)
   const total=kick+execute
   potential+=total
   take(execute)
   log.push([key,total.toFixed(1),h.toFixed(1),boost?'触发':'—'])
   continue
  }else if(n==='22'){
   // Ordinary 22 uses tooltip directly. Enhanced uses Han Xin calibration only.
   raw=plus?(816+188*A/150)/ref+1.25*(panels.leap[ranks[1]-1]-basePanel.leap):panel.leap
  }else raw=(463+100*A/150)/ref+panels.ultimate[ranks[2]-1]-695
  if(n==='11'&&attack!==null){
   const outer=(panel.slam+panels.hpPct[rank]*M/100)*(plus?1.25:1)
   raw=Math.max(outer,Math.min(raw,1.5*outer))
  }
  for(let j=1;j<=count&&h>0;j++){
   const boost=has('强者破军')&&h<M/2
   const damage=raw/count*f*(boost?1.3:1)
   const hit=(n==='12'||n==='22'||n==='A'||n==='边11')?Math.floor(damage+1e-9):damage
   potential+=hit
   take(hit)
   log.push([key+(count>1?' · '+j:''),hit.toFixed(1),h.toFixed(1),boost?'触发':'—'])
  }
 }
 return {A,flat,pct,h,start,log,notes,potential,shield}
}



// Each branch has an explicit cast order and an independent damage timeline.
// The old 11 samples are whole groups. Never stack a grab on those totals.
function recommend({items,M,h,armor,immune,ranks,level,shield,attack,ult,mode}){
 const chosen=new Map(),missing=new Set(),active=ranks.slice(3).includes(3),ready=!!(!active&&ult&&reference('大招',ranks))
 const compare=(a,b)=>{for(let i=0;i<a.length;i++)if(a[i]!==b[i])return a[i]-b[i];return 0}
 const resolve=seq=>run(items,0,M,h,armor,seq,immune,ranks,level,shield,attack)
 function walk(path,seq,one,two,used,prev,depth){
  const fits=one>=0&&two>=0
  if(path.length){
   const r=resolve(seq),kill=r.h===0
   const pairs=path.filter(x=>x.k!=='3'),aa=pairs.filter(x=>x.aa).length
   const grab=pairs.filter(x=>x.grab).length,center=pairs.filter(x=>x.center).length
   const burst=path.some(x=>x.burst)
   const id=pairs.map(x=>x.k).join('/')||'3'
   // A missed ult is useful only if it replenishes a required charge.
   const needs3=[0,1].some(i=>pairs.map(x=>x.k).join('').split(String(i+1)).length-1>(ranks[3+i]??0))
   if((!used||burst||needs3)&&(kill||(!aa&&!center&&!grab&&!burst)||!depth)){
    const cost=[+!fits,+!kill,aa,center,grab,+burst,+used,-r.potential]
    const old=chosen.get(id)
    if(!old||compare(cost,old.cost)<0){
     chosen.set(id,{path,r,kill,aa,grab,center,burst,cost,fits,steps:path.length,end21:path.at(-1).k==='21',
      name:path.map(x=>x.k+(x.plus?'⁺':'')).join(' → '),
      left:Math.ceil(r.h),loss:Math.round(h-r.h),ratio:Math.min(kill?100:99.9,Math.round((h-r.h)/h*1000)/10)})
    }
   }
   if(kill||!fits)return
  }
  if(ready&&!used){
   for(const burst of [false,true])
    walk([...path,{k:'3',burst}],burst?[...seq,'大招']:seq,one+1,two+1,true,prev,depth)
  }
  if(depth>=((used||active)?3:2))return
  for(const k of ['11','12','21','22']){
   if(!reference(k,ranks)){missing.add(k);continue}
   const n=k.split('1').length-1,a=one-n,b=two-(2-n)
   if((a<0||b<0)&&(depth||used))continue
   const plus=prev?mode!=='no'&&prev!==k:mode==='yes'
   const key=k+(plus?'*':'')
   for(const center of k==='11'?[false,true]:[false]){
    const hit=k==='11'&&!center?'边'+key:key
    for(const grab of k[0]==='1'&&!center?[false,true]:[false]){
     for(const aa of attack>0?(k==='11'||k==='12'||k==='22'?['','pre','post']:['','pre']):['']){
      if((a<0||b<0)&&(aa||grab||center))continue
      const before=[...seq,...(grab?['1']:[]),...(aa==='pre'?['A']:[])]
      if((grab||aa==='pre')&&!resolve(before).h)continue
      if(aa==='post'&&!resolve([...before,hit]).h)continue
      walk([...path,{k,plus,center,grab,aa}],[...before,hit,...(aa==='post'?['A']:[])],a,b,used,k,depth+1)
     }
    }
   }
  }
 }
 walk([],[],ranks[3]??0,ranks[4]??0,false,null,0)
 const score=d=>d.kill?[0,+!d.end21,d.aa,d.center,d.grab,+d.burst,d.steps,-d.r.potential]:[1,-d.loss,d.r.shield,d.steps]
 const list=[...chosen.values()].sort((a,b)=>compare(score(a),score(b)))
 return {visible:list.filter(d=>d.fits),hidden:list.filter(d=>!d.fits),missing}
}
