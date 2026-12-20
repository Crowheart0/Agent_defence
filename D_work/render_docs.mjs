// Run with Node.js, marked and Playwright. Print local HTML only.
import { createRequire } from 'node:module';
import { pathToFileURL, fileURLToPath } from 'node:url';
import fs from 'node:fs/promises';
import path from 'node:path';
const require = createRequire(import.meta.url);
const {chromium} = require('playwright');
const {marked} = await import(pathToFileURL(require.resolve('marked')).href);
const dir = path.dirname(fileURLToPath(import.meta.url));
const browser = await chromium.launch({ headless:true, ...(process.env.CHROME_PATH ? {executablePath:process.env.CHROME_PATH} : {}) });
const css = `@page{size:A4;margin:0} *{box-sizing:border-box} body{font-family:"Microsoft YaHei","Noto Sans CJK SC",sans-serif;color:#162e36;margin:0;background:#edf3f5;font-size:11.5pt;line-height:1.7} .page{background:white;width:210mm;height:297mm;margin:4mm auto;padding:15mm 18mm 13mm;display:flex;flex-direction:column;break-after:page}.page:last-child{break-after:auto}.body{min-height:0;flex:1}header,footer{color:#34645f;font-size:9pt;display:flex;justify-content:space-between}header{border-bottom:1px solid #96bcb4;padding-bottom:2.5mm}footer{border-top:1px solid #96bcb4;padding-top:2.5mm;margin-top:auto}h1{font-size:22pt;margin:6mm 0 3mm;line-height:1.36}h2{font-size:15pt;margin:4mm 0 2mm;color:#08594e}h3{font-size:12pt;margin:4mm 0 1mm;color:#0c7065}p{margin:1.5mm 0 2.3mm}blockquote{background:#ebf5f2;border-left:1.2mm solid #267f75;margin:3mm 0;padding:1.6mm 3mm;font-size:10pt}code{font-family:Consolas,"Microsoft YaHei",monospace;font-size:0.94em;overflow-wrap:anywhere}table{border-collapse:collapse;width:100%;font-size:10pt;line-height:1.55;margin:3mm 0}th,td{text-align:left;vertical-align:top;border-bottom:1px solid #c7d8dc;padding:2.1mm 2mm}td:first-child{white-space:nowrap;font-weight:bold;color:#146356}th{background:#194744;color:white}tbody tr:nth-child(even){background:#f1f6f7}ul,ol{padding-left:5mm;margin:1mm 0}li{margin-bottom:1.4mm}
@media print{body{background:white;print-color-adjust:exact;-webkit-print-color-adjust:exact}.page{margin:0}}`;
try{
 const page=await browser.newPage();
 await page.route(/^https?:/, r=>r.abort());
 await page.emulateMedia({media:'print'});
 for(const name of (process.argv.length>2 ? process.argv.slice(2) : ['report','汇报讲稿','讲稿_江宜阳_3分钟'])){
  const base=path.join(dir,name);
  if(name!=='report'){
   const parts=(await fs.readFile(base+'.md','utf8')).split('<!-- page -->');
   const pages=parts.map((part,i)=>`<section class="page"><header><span>实验四　　第 6 组</span><span>Net-SNMP　　课堂汇报</span></header><div class="body">`+marked.parse(part.trim())+`</div><footer><span>第 6 组　　2026 年 12 月 18 日</span><span>`+(i+1)+' / '+parts.length+'</span></footer></section>').join('\n');
   await fs.writeFile(base+'.html','<!doctype html><html lang="zh-CN"><head><meta charset="UTF-8"><title>实验四 · '+name+'</title><style>'+css+'</style></head><body>'+pages+'</body></html>');
  }
  await page.goto(pathToFileURL(base+'.html').href);
  await page.evaluate(()=>document.fonts.ready);
  const sizes=await page.locator('.page').evaluateAll(s=>s.map(e=>{
   const body=e.querySelector('.body'), b=body.getBoundingClientRect();
   const end=Math.max(...Array.from(body.children,x=>x.getBoundingClientRect().bottom));
   return [Math.floor(b.bottom-end),Math.max(0,body.scrollWidth-body.clientWidth)];
  }));
  console.log(name,'free height, overflow width (px)',JSON.stringify(sizes));
  if(!sizes.length||sizes.some(([h,w])=>h<0||w>1))throw Error('Fix overflow in '+name);
  await page.pdf({path:base+'.pdf',printBackground:true,preferCSSPageSize:true,displayHeaderFooter:false,tagged:true});
 }
}finally{await browser.close()}

