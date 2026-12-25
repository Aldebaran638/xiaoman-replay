const assert=require('assert'),s=require('fs').readFileSync('outputs/inspect.html','utf8')
const follow=new Function(s.slice(s.indexOf('const idMemory='),s.indexOf('const kfmt'))+';return follow')()
const bar=(x,hero)=>({x,y:200,hero,p:.6,level:4})
follow(1,[bar(100,'a'),bar(300,'b')],1)
let pair=[bar(110),bar(310)]
follow(1,pair,1.25)
assert.deepEqual(pair.map(e=>e.hero),['a','b'])
for (const [id,t,es] of [[1,1.5,[bar(120),bar(125)]],[2,1.6,[bar(120)]],[1,2.3,[bar(130)]],[1,1.6,[{...bar(120),p:.99}]]]){
 follow(id,es,t);assert(!es.some(e=>e.hero))
}
console.log('tracking OK')
