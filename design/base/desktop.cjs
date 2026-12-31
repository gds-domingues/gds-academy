// Execute após pnpm build em apps/web. A API é simulada com dados fictícios.
const {chromium} = require("playwright");
const {AxeBuilder} = require("@axe-core/playwright");
const {spawn} = require("node:child_process");
const path = require("node:path");
const assert = require("node:assert/strict");
require("node:fs").mkdirSync(path.resolve(__dirname,"../../test-results"), {recursive:true});
const data = require("../../fixtures/demo/content/demo_seguranca_mais.json");
const dir = path.resolve(__dirname, "../../apps/web");
const lesson = {...data.lessons[0], id:"one", images:[], reading:{position:1,completed:false,revision:0}};
lesson.sections.forEach(s => s.id=s.anchor);
const chapter = {id:"start", position:1, title:"Controle de acesso", summary:"Escolha as permissões de cada equipe e pratique o **menor privilégio**.", objectives:[]};
const item = {stem:"Como limitar o acesso aos registros?", options:["Definir papéis","Revisar o inventário","Criar um relatório","Solicitar aprovação","Conferir o cadastro"].map((text,i)=>({id:String(i),text}))};
const responses = {
  "courses": {results:[{editions:[{id:"test",book:{title:"Segurança da informação"},enrolled:true}]}]},
  "me/dashboard": {xp:35,level:1,remaining:65,rank:"Explorador",recent:[],chapters:[],attempts:0,passed:0},
  "editions/test/chapters": {results:[chapter,{...chapter,id:"next",title:"Proteção de dados",locked:true,position:2}]},
  "chapters/start/study": {lessons:[lesson]},
  "lessons/one":lesson, notes:{results:[]},
  "attempts/exam": {id:"exam",items:Array.from({length:20},(_,i)=>({...item,slot:i+1}))}
};
async function main(){
  const server=spawn(process.execPath,["node_modules/next/dist/bin/next","start","-H","127.0.0.1","-p","0"],{cwd:dir,windowsHide:true});
  let browser;
  try{
    const url=await new Promise((resolve,reject)=>{
      server.stdout.on("data",chunk=>{const match=String(chunk).match(/http:\/\/127\.0\.0\.1:\d+/);if(match) resolve(match[0])});
      server.stderr.on("data",chunk=>process.stderr.write(chunk));
      server.on("exit",()=>reject(Error("Servidor encerrado")));
      setTimeout(()=>reject(Error("Tempo excedido")),15000).unref();
    });
    browser=await chromium.launch({channel:"chrome"});
    for (const [width,theme] of [[1440,"dark"],[390,"dark"],[320,"light"],[768,"light"],[1024,"dark"],[1280,"light"]]){
      const ctx=await browser.newContext({viewport:{width,height:900},reducedMotion:"reduce"});
      const page=await ctx.newPage();
      await page.addInitScript(t=>localStorage.setItem("gds-theme",t),theme);
      let signed=false;
      await page.route("**/api/v1/**",route=>{
        const key=new URL(route.request().url()).pathname.slice(8);
        const json=key==="session"?{demo:true,signed_in:signed,guest:signed}:responses[key];
        return json?route.fulfill({json}):route.abort();
      });
      for (const [name,route,ready] of [["login","/",".login"],["home","/",".hero-copy"],["trail","/trilha","details"],["reader","/licao?id=one",".study-markdown"],["exam","/arena?id=exam",".choice"]]){
        await page.goto(url+route);
        await page.waitForSelector(ready,{timeout:6000});
        await page.evaluate(()=>document.fonts.ready);
        const overflow=await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth);
        assert.equal(overflow,0,name+" "+width);
        if([1440,390,320].includes(width)){
          await page.screenshot({path:path.resolve(__dirname,"../../test-results/"+name+"-"+width+".png")});
          const scan=await new AxeBuilder({page}).withTags(["wcag2a","wcag2aa","wcag21aa"]).analyze();
          assert.deepEqual(scan.violations.map(v=>[v.id,v.nodes[0].target]),[],name+" "+width);
        }
        if(name==="login"){
          await page.getByRole("button",{name:"Mostrar senha"}).click();
          assert.equal(await page.locator("#password").getAttribute("type"),"text");
          await page.getByRole("button",{name:"Ocultar senha"}).click();
          assert.equal(await page.locator("#password").getAttribute("type"),"password");
        }
        signed=true;
      }
      console.log(width,theme,"5 telas sem rolagem horizontal");
      await ctx.close();
    }
  }finally{server.kill();await browser?.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1});
