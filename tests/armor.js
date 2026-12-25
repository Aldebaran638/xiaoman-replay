const fs=require('node:fs'),assert=require('node:assert/strict')
const html=fs.readFileSync('outputs/inspect.html','utf8')
const estimate=new Function('age',html.slice(html.indexOf('function armorEstimate'),html.indexOf('function fields()'))+'\nreturn armorEstimate')(t=>t)
const d={initial:150,growth:17,gearTime:10,gearLevel:2,equipment:100,items:['布甲'],pairs:[]}
const paired={...d,t:12,level:2,base:290,pairs:[[12,2,290,100]]}
const changed={...paired,gearTime:40,equipment:0,items:[]}
const table=JSON.parse(fs.readFileSync('outputs/hero_armor.json','utf8'))
const bare=name=>({...d,initial:table[name][0],growth:table[name][1],equipment:0,items:[]})
assert.equal(estimate(d,4,null,44).value,301)
assert.equal(estimate(paired,2,null,13).value,290)
assert.equal(estimate(changed,4,null,44).value,224)
assert.equal(estimate({...changed,equipment:null},4,null,44).value,null)
assert.equal(estimate(bare('鲁班七号'),15,null,44).value,329)
assert.equal(estimate(bare('百里守约'),15,null,44).value,332)
console.log('armor tests passed')
