const {chromium}=require('playwright')
const {pathToFileURL}=require('node:url')
const assert=require('node:assert/strict')
const {AxeBuilder}=require('@axe-core/playwright')
;(async()=>{
const browser=await chromium.launch({channel:'chrome'})
try{
for(const [width,height] of [[390,844],[1440,900],[320,700],[720,450]]){
 const context=await browser.newContext({viewport:{width,height},reducedMotion:'reduce'})
 const p=await context.newPage()
 await p.goto(pathToFileURL(__dirname+'/index.html').href)
 const snap=async name=>{
 if(width===390){
 const {violations}=await new AxeBuilder({page:p}).withTags(['wcag2a','wcag2aa','wcag21aa','wcag22aa']).analyze()
 assert.deepEqual(violations.map(v=>[v.id,v.nodes.map(n=>n.target)]),[],name)
 }
 assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),name+width)
 if([390,1440].includes(width))await p.screenshot({path:__dirname+'/'+width+'-'+name+'.png',fullPage:true})}
 const btn=async name=>p.getByRole('button',{name}).press('Enter')
 await snap('inicio');await btn('Mapa');await snap('mapa');await btn('Estudar');await snap('trilha')
 await btn('Iniciar');await snap('arena')
 await p.keyboard.press('Tab');await p.keyboard.press('Space');await p.keyboard.press('ArrowDown')
 await btn('Simular');await snap('falha')
 await btn('Tentar novamente');assert(await p.getByLabel('Editor').isChecked())
 await btn('Conferir');await snap('conferencia');await btn('Enviar');await snap('80')
 assert.match(await p.locator('main').innerText(),/80%/);await btn('Rever');await snap('revisao')
 await btn('Voltar');await btn('Iniciar');await p.getByLabel('Leitor').press('Space');await btn('Conferir');await btn('Enviar')
 assert.match(await p.locator('main').innerText(),/81%/);await snap('81');await p.close();console.log(width,'ok')
}
}finally{await browser.close()}
})()
