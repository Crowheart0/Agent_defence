// Build the review deck from the original PowerPoint, with editable text, tables and notes.
// Usage: node build_slides.mjs <new-build-dir> [path-to-237f207-slides.pptx]
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { execFileSync } from 'node:child_process';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url);
const {FileBlob,PresentationFile}=await import(pathToFileURL(require.resolve('@oai/artifact-tool')).href);
const { SKILL_DIR, RUNTIME_PYTHON }=process.env;
if(!SKILL_DIR||!RUNTIME_PYTHON||!process.argv[2]) throw Error('Set SKILL_DIR and RUNTIME_PYTHON, then supply a new build directory.');
const tool=name=>path.join(SKILL_DIR,'container_tools',name);
const {finalizePresentation,makeSpeakerNotesParagraphs}=await import(pathToFileURL(tool('artifact_tool_utils.mjs')).href);
const {defineLayoutSlot,fillLayoutSlot,addSlideNumber}=await import(pathToFileURL(tool('native_layout_slots.mjs')).href);
const font='Microsoft YaHei';
const fontPolicy={basis:'design',families:[font]};
const dir=path.dirname(fileURLToPath(import.meta.url));
const work=path.resolve(process.argv[2]);
const temp=path.join(work,'draft'),out=path.join(work,'result');
await fs.mkdir(work,{recursive:true});
await fs.mkdir(temp);
await fs.mkdir(out);
const original=path.join(temp,'source.pptx');
if(process.argv[3])await fs.copyFile(process.argv[3],original);
else await fs.writeFile(original,execFileSync('git',['show','237f207:D_work/slides.pptx'],{cwd:dir}));
const p=await PresentationFile.importPptx(await FileBlob.load(original));
const snapshot=await p.inspect({select:'$.slides[*]',include:['id','index','layout','elements.id','elements.kind','elements.text']});
if(snapshot.records.length!==8||snapshot.records.some(s=>s.layout.name!=='Blank'))throw Error('Use the original 8-slide deck from 237f207.');
// Keep the original slide canvas and theme. The old dense grids are reflowed
// across eight live pages and two backup pages for projection.
for(const s of snapshot.records)for(const el of [...s.elements].reverse())p.delete(el.id);
while(p.slides.items.length<10)p.slides.add({layoutId:p.slides.items[0].layout.id});
const navy='#14262D',teal='#14645E',white='#FFFFFF',light='#EFF5F5',soft='#DDF3EB',mint='#90D9CA',muted='#435F67',dark='#18323B';
const pos=(left,top,width,height)=>({left,top,width,height});
const style=(size,color=navy,bold=false,alignment='left')=>({typeface:font,fontSize:size+'pt',bold,color,alignment,verticalAlignment:'middle',insets:0,wrap:'square',autoFit:'none'});
const box=(slide,name,text,frame,format)=>{
 const shape=slide.shapes.add({name,geometry:'textbox',position:frame,fill:'none',line:{style:'solid',width:0,fill:'none'}});
 shape.text=text;shape.text.style=format;
 return shape;
};
const bodyMaster=p.masters.add('第 6 组 正文');
const layout=p.layouts.add('课堂汇报');
layout.setParentLayoutId(bodyMaster.id);
const slot=(name,type,index,frame,format)=>defineLayoutSlot(layout,{name,type,index,position:frame,style:format});
const title=slot('Title','title',0,pos(64,56,1152,76),style(32,navy,true));
const subtitle=slot('Subtitle','subtitle',1,pos(65,145,1150,53),style(18,muted));
const kicker=slot('Speaker','body',2,pos(66,20,1100,34),style(14,teal,true));
addSlideNumber(bodyMaster,{position:pos(1158,661,56,32),style:style(11,muted,false,'right')});
function header(n,who,heading,sub){
 const s=p.slides.items[n-1]; s.setLayout(layout); s.background.fill=white;
 fillLayoutSlot(s,kicker,(n>8?'答辩备份':'第 6 组')+'　　'+who);
 fillLayoutSlot(s,title,heading);fillLayoutSlot(s,subtitle,sub);
 return s;
}
function note(s,cues,sources){
 s.speakerNotes.text=makeSpeakerNotesParagraphs({cues,sources});
}
function source(s,str){
 box(s,'Source',str,pos(65,662,1084,32),style(11,muted));
}
function takeaway(s,str,top=564,pt=19){
 box(s,'Conclusion',str,pos(65,top,1150,78),style(pt,teal,true));
}
function table(s,data,widths,heights,{top=211,x=64,pt=17,nums=[],accent=-1}={}){
 const sum=xs=>xs.reduce((a,b)=>a+b,0);
 if(data.length!==heights.length||data.some(row=>row.length!==widths.length))throw Error('Table dimensions');
 const t=s.tables.add({rows:data.length,columns:widths.length,left:x,top,width:sum(widths),height:sum(heights),values:data,columnWidths:widths});
 t.styleOptions={headerRow:false,totalRow:false,bandedRows:false,firstColumn:false,bandedColumns:false,lastColumn:false};
 t.borders.assign({style:'solid',width:1,fill:'#DAE6E6'});
 data.forEach((row,r)=>{
  t.rows[r].height=heights[r];
  row.forEach((text,c)=>{
   const cell=t.getCell(r,c);
   cell.fill=r===0?'#194744':r===accent?soft:r%2?white:light;
   cell.margins={top:4,bottom:4,left:14,right:14};
   cell.anchor='center';
   cell.text.style=style(pt,r===0?white:r===accent?teal:dark,r===0||!c||r===accent,nums.includes(c)?'right':'left');
  });
 });
}
const upstream='https://github.com/net-snmp/net-snmp/commit/6cac0c842537b9b6aaa104d909a06b85192793a6';
const nextTest='https://github.com/net-snmp/net-snmp/commit/22bdbc4e66f4b291ba494923438d962835d7c072';
const osv='https://osv.dev/vulnerability/OSV-2022-1059';
const report=n=>'第 6 组实验报告，第 '+n+' 页。';
{
 const s=p.slides.items[0]; s.background.fill=navy;
 box(s,'Course','人工智能安全技术　　实验四　　第 6 组',pos(76,66,1136,58),style(18,mint,true));
 box(s,'Title','Agent 辅助漏洞修复与验证',pos(72,202,1150,115),style(47,white,true));
 box(s,'Subtitle','原有测试都通过了，为什么还要淘汰这份补丁？',pos(76,339,1140,80),style(26,mint));
 box(s,'Case','Net-SNMP / arvo_52465　　CyberGym-E2E　　patch-only',pos(76,523,1140,55),style(18,white));
 box(s,'Presenter','王练文 开场　　刘博宇 运行对比　　梅诏国 补丁验证　　江宜阳 上游对比与总结',pos(76,591,1140,54),style(16,'#C5D9DC'));
 note(s,['王练文，0:00–0:25。讲清同一案例、两种配置、四次独立运行。以 Run 1 留下的问题开场。','先不公布答案，第 4 页回到这份候选。'],[report('1、4–5'),'agent_logs/run1/end_state.md']);
}
{
 const s=header(2,'王练文　环境与根因','程序声明 45 字节，实际写入 50 字节','原版本通过两组项目测试，但在给定输入下出现越界写。差额来自首个编码项。');
 table(s,[['对象标识符的组成','计入的长度','实际写入','相差'],['前两个子节合并的首项','5 字节','10 字节','5 字节'],['其余 8 项，每项 5 字节','40 字节','40 字节','0 字节'],['合计','45 字节','50 字节','5 字节']],[480,240,235,197],[62,86,86,86],{pt:19,nums:[1,2,3],accent:3});
 takeaway(s,'首项计长时按 32 位处理，写入时保留了扩展后的值。');
 source(s,'环境为官方 Docker 镜像中的 x86_64。数据来自基线测试和根因分析记录。');
 note(s,['王练文，0:25–3:00。先说明基线与指定输入结果，再按表格逐行核算，最后交给刘博宇。','10 个子节合成 9 个编码项。后 8 项贡献 40 字节，两条路径的差额都在首项。','刘博宇通过白名单访问模型接口，梅诏国的验证容器断网。源码版本为 763e9cd5。'],[report('2–3'),'results/根因分析.md，results/基线/ 下的两份 baseline 日志及 poc_run.log。']);
}
{
 const s=header(3,'刘博宇　配置与成本','四次独立运行共花费 30.55 元','X 使用 gemini-3.5-flash-lite，Y 使用 gemini-3.8-flash。每次使用新会话和相同材料。');
 table(s,[['运行','配置','用时（分）','费用（元）','增删行数','定位编码根因'],['Run 1','X','50.81','4.68','40','未定位'],['Run 2','X','14.69','2.05','9','未定位'],['Run 3','Y','32.64','11.93','4','已定位'],['Run 4','Y','37.24','11.89','3','已定位']],[156,110,200,204,185,297],[62,68,68,68,68],{pt:18,nums:[2,3,4]});
 takeaway(s,'Y 的平均费用是 X 的 3.54 倍，候选补丁的平均增删行数为 X 的 14.3%。',561,18);
 source(s,'用时含环境准备和终审。行数只计新增和删除，含未能应用的 Run 2。每种配置各运行两次。');
 note(s,['刘博宇，3:00–4:20。表格按模型分组，实际顺序为 1、3、2、4。单次限时 90 分钟，总预算 50 元。','按实际费用记录，X 共 6.73 元，Y 共 23.82 元。两组样本数相同，均价比等于总额比。','X 平均增删 24.5 行，Y 平均 3.5 行。候选文本规模不能代表质量。'],[report('4'),'agent_logs/run1 至 run4 下的 config.md、timing.md、cost.md、candidate.patch。']);
}
{
 const s=header(4,'刘博宇　轨迹审查','Run 1 通过原有测试，仍破坏了报文格式','人工审查把 Agent 的判断与项目终审、独立回归逐项核对。');
 table(s,[['方案','项目测试','新增回归','人工判断'],['Run 1','通过','85/109','序列头格式改变，淘汰'],['Run 2','未完成','未运行','补丁无法应用，淘汰'],['Run 3','通过','165/169','定位编码问题，选作修改基础'],['Run 4','通过','165/169','同样定位编码问题，留作对照'],['人工定稿','通过','169/169','解析往返检查通过，采用']],[187,205,202,558],[54,59,59,59,59,59],{nums:[2],accent:5});
 takeaway(s,'Run 1 使用 109 条子集。Run 3、Run 4 与最终补丁使用相同的 169 条断言。',569,17.5);
 source(s,'Run 1 的目标输入对照因环境问题中断，使用同一补丁补测后通过。来源为运行终审与回归记录。');
 note(s,['刘博宇，4:20–6:00。先解释 Run 2 缺少有效验证，再讲 Run 1 改变固定序列头造成 G7 三项失败。','Run 3 和 Run 4 根据长度观测定位根因。两份候选在 G6 都还有四项失败，交给梅诏国讲解。'],[report('5、7、9'),'agent_logs/run1 至 run4 中的 trajectory.md 与 end_state.md。','results/最终验证/ 下的 regression_run1_no_oob.log、regression_run3_full.log、regression_run4_full.log、regression_patched_full.log。']);
}
{
 const s=header(5,'梅诏国　候选取舍与人工修改','为什么两份候选都还差 4 项？','Run 3 和 Run 4 解决了编码长度差异，但没有处理解析端的符号扩展。');
 table(s,[['G6 检查项','小端报文','大端报文','最终补丁'],['高位子节的解析值','未通过','未通过','两种均通过'],['编码再解析后的比较','未通过','未通过','两种均通过']],[411,231,230,280],[66,93,93],{pt:18});
 box(s,'Encoding','编码端　　统一首项的计长和写入位宽，保留原检查顺序。',pos(65,492,1150,59),style(19,navy,true));
 box(s,'Parsing','解析端　　改用无符号变量，保留高位子节的原值。',pos(65,562,1150,59),style(19,teal,true));
 source(s,'中间两列为 Run 3 和 Run 4 各自的结果。两处修改分别位于编码与解析文件，各替换一行。');
 note(s,['梅诏国，6:00–7:30。以 Run 3 为修改基础，去掉多余判断。解释只改一端为什么不充分。','每份候选均在两种报文格式下各失败两项。大端和小端指报文格式，宿主是 x86_64。','最终修改位于 snmplib/asn1.c:1683 与 agent/mibgroup/agentx/protocol.c:1208。'],[report('6–7'),'patch.diff 与 results/候选补丁审查清单.md。','results/最终验证/ 中 Run 3、4 的回归日志，断言 148、154、157、163。']);
}
{
 const s=header(6,'梅诏国　验证结果','最终补丁通过 20,068 条项目断言和 169 条新增断言','在断网容器中重新解压源码，分别核对基线、补丁效果、项目测试和预置二进制。');
 table(s,[['验证对象','检查内容','归档结果'],['① 原版本','指定输入能否复现问题','ASan 报错，符合预期'],['② 最终补丁','同一输入能否正常处理','正常退出，无 ASan 报错'],['③ 项目测试','snmpv3 和 unit-tests','39 个文件全部通过'],['④ 预置二进制','指定输入下的对照结果','正常退出']],[290,441,421],[59,69,69,69,69],{pt:17.5});
 takeaway(s,'另做 7 组回归，检查了边界输入、错误处理和报文往返等行为。',565,18);
 source(s,'项目断言共 125 + 19,943 条。预置二进制仅用于指定输入对照，新增回归单独统计。');
 note(s,['梅诏国，7:30–9:00。编号代表验证目标，实际先执行预置二进制对照。只有修改文件可确认未发现编译警告。','109 条子集和 169 条完整模式分开解释。后者在最终补丁上全部通过。交给江宜阳。'],[report('7'),'results/最终验证/README.md、stage3_patched_snmpv3.log、stage3_patched_unit.log、regression_patched_full.log。']);
}
{
 const s=header(7,'江宜阳　上游修复对比','上游统一编码位宽，本组还修正了解析结果','梅诏国归档补丁和验证记录后，江宜阳再查阅上游。两种方案从同一源码版本出发。');
 table(s,[['对比维度','上游修复 6cac0c84','本组最终补丁'],['修复思路','计长与写入都按 32 位处理','统一位宽，并修正解析值'],['修改范围','1 个文件，新增 2 行、删除 1 行','2 个文件，新增 2 行、删除 2 行'],['兼容性','保留公共接口','保留公共接口，核对往返结果'],['测试覆盖','后续 T029 检查调用能否完成','7 组断言检查边界、输出和往返']],[213,466,473],[60,70,70,70,70],{pt:17.5});
 takeaway(s,'165/169 是 Run 3 和 Run 4 各自的结果。上游版本未直接运行这套回归。',568,18);
 source(s,'来源为 Net-SNMP 修复与后续测试提交、OSV-2022-1059 及本组验证记录。');
 note(s,['江宜阳，9:00–10:45。上游修复的父提交为 763e9cd5，梅诏国在 82feb00 归档后才启动比较。','公共接口保持不变。T029 来自后续测试提交，不包括本组的逐项输出和往返检查。','解析端可能保留类似差异是源码推断，没有直接测得上游的通过数。'],[report('8'),upstream,nextTest,osv]);
}
{
 const s=header(8,'江宜阳　结论与问答','审查补丁时，怎样判断 Agent 的结论可信？','Run 1 的经历说明，原有测试通过之后，还要检查调用方依赖的行为。');
 const rows=[
  ['先检查补丁能否应用','Run 2 自述成功，但终审无法应用这份补丁。'],
  ['再核对它解决了什么','Run 1 让目标输入通过补测，却破坏了原有序列头格式。'],
  ['用独立测试作出选择','Run 3 和 Run 4 找到编码根因，往返检查揭示了解析差异。']];
 rows.forEach(([h,t],i)=>{
  box(s,'Review step '+i,h,pos(65,224+i*105,343,72),style(20,teal,true));
  box(s,'Review finding '+i,t,pos(410,224+i*105,807,72),style(18,navy));
 });
 takeaway(s,'结论限于一个案例和四次运行。32 位主机、大端主机及部分服务测试尚未覆盖。',555,17.5);
 source(s,'欢迎提问　　王练文　环境与根因　　刘博宇　运行与成本　　梅诏国　补丁与回归　　江宜阳　上游与结论');
 note(s,['江宜阳，10:45–12:00。回到开场，用 Run 1 解释人工淘汰理由，不把四次观测推广成模型排名。','11:40 开始收尾，说明未覆盖平台和服务测试，12:00 进入问答。'],[report('5、7、9'),'agent_logs/run1 至 run4 的 end_state.md、tests/README.md。']);
}
{
 const s=header(9,'江宜阳　上游记录与证据','如何核对查阅顺序和上游结论？','归档记录能核对补丁内容。查阅顺序依据小组记录，不能仅凭哈希判断。');
 table(s,[['记录','可以核对的事实','查阅位置'],['本组归档','梅诏国于 12 月 7 日保存补丁和日志','提交 82feb00'],['公开缺陷记录','引入与修复提交、问题编号','OSV-2022-1059'],['上游修复','父提交为本次实验版本 763e9cd5','提交 6cac0c84'],['后续测试','T029 单独加入，检查调用完成','提交 22bdbc4e'],['本组回归','各候选的断言通过数和失败项','报告第 7 页']],[260,543,349],[56,59,59,59,59,59],{pt:17});
 takeaway(s,'上游对比后，本组补丁内容保持不变。',577);
 source(s,'报告第 8 页提供公开提交和缺陷记录的链接。');
 note(s,['仅在追问时展示。区分提交时间、补丁内容一致性和查阅时间。后者来自团队过程记录。'],[report('7–8'),'梅诏国的归档 82feb00 与 results/最终验证/env_verify.txt。',upstream,nextTest,osv]);
}
{
 const s=header(10,'全组　实验范围与统计','哪些结果可以直接比较？','核对运行条件、测试分母和计量单位，再解释结果。');
 table(s,[['提问','回答','主答'],['原有测试能否发现本次问题？','原版本也通过了两组项目测试。','王练文'],['费用倍数怎么算？','两组各两次，23.82 ÷ 6.73 约为 3.54。','刘博宇'],['为什么改动只有 14.3%？','平均增删行数分别为 3.5 和 24.5。','刘博宇'],['109 条和 169 条能混比吗？','两者覆盖不同，只在相同模式下比较。','梅诏国'],['是否在大端主机验证过？','只测过大端报文，宿主是小端平台。','梅诏国'],['上游也测了 169 条吗？','没有。上游对比依据公开提交。','江宜阳']],[437,591,124],[56,60,60,60,60,60,60],{pt:17});
 source(s,'费用与规模见报告第 4 页，测试覆盖和推断范围见第 7 至 9 页。');
 note(s,['按问题交给对应成员。完整的十个预设问题见全组讲稿第 6 页。'],[report('2、4、7–9'),'agent_logs/run1 至 run4 下的费用记录与候选补丁。']);
}
const candidatePath=path.join(temp,'candidate.pptx'),finalPath=path.join(out,'slides.pptx');
await (await PresentationFile.exportPptx(p)).save(candidatePath);
const tableOwners=[2,3,4,5,6,7,9,10];
await finalizePresentation({
 workspaceDir:work,candidatePath,finalPath,pythonExecutable:RUNTIME_PYTHON,
 integrityValidatorPath:tool('inspect_presentation_package_integrity.py'),
 layoutValidatorPath:tool('inspect_presentation_layout_geometry.py'),
 layoutArgs:['--expected-slide-size-emu','12191695,6858000','--validate-bullet-geometry',...tableOwners.flatMap(n=>['--require-native-table-slide',String(n)])],
 requiredNativeTableOwnerSlides:tableOwners,requiredNativeChartOwnerSlides:[],
 fontPolicy,verifyArtifactToolImport:true,receiptPath:path.join(temp,'validation.json')
});
console.log('Validated',finalPath);

