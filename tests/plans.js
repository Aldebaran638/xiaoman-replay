const {recommend,run}=new Function(require('fs').readFileSync('outputs/damage.js','utf8')+'\nreturn {recommend,run}')()
const assert=require('assert').strict
const base={items:['强者破军'],M:15000,armor:400,immune:0,level:15,shield:0,attack:545,ult:true,mode:''}
let count=0,saw3=false,sawA=false
for(let n=0;n<=2;n++)for(let m=0;m<=2;m++)for(const ult of [false,true])for(const h of [500,1800,3900,8000,10800,15000]){
 const ranks=[6,6,3,n,m],plans=recommend({...base,h,ranks,ult}).visible
 const ids=new Set()
 if(plans.some(d=>d.end21&&d.kill))assert(plans[0].end21)
 for(const d of plans){
  let a=n,b=m,u=+ult
  const id=d.path.map(x=>x.k).filter(k=>k!='3').join('/')
  assert(!ids.has(id));ids.add(id)
  for(const x of d.path){
   if(x.k==='3'){assert(u--);a++;b++}
   else for(const k of x.k)assert(k==='1'?--a>=0:--b>=0)
   if(x.k==='21')assert(x.aa!=='post')
  }
  if(!d.kill)assert(!d.aa&&!d.grab&&!d.center)
  if(d.aa===3)sawA=true
  if(d.path.length===4)saw3=true
  count++
 }
}
assert(saw3&&sawA)
console.log(count,'plans passed; 3 AA',sawA)
for(const h of [2000,4500,7500,8500,9500,10000,11000,12000,13000,14000]){
 const d=recommend({...base,h,ranks:[6,6,3,2,2]}).visible.find(d=>d.path.map(x=>x.k).join('').replace('3','')==='221112')
 if(h===11000)assert(d.kill&&d.aa===3)
 if(h===10000)assert(d.kill&&!d.aa)
 if(h===12000)assert(!d.kill&&!d.aa)
}
