// Studio is a static reader. Imported text never becomes executable code.
const work=$('workspace');
const sampleText=directory.examples.gauge['main.luau'];
let graphFocus=null,files=[],current=null,initial=true,busy=false,workMode='Source',activeLine=1,selectedName='',fileSerial=0;
const menuName=()=>profile.value==='symbols-v1'?'Leonida Menu v0.7.1':active?.label||'Simulator · all proposed API';
const accessText={
 'player.read':'Can read your character and current vehicle',
 'vehicle.read':'Can read vehicle speed and condition',
 'graphics.draw':'Can draw on your HUD','graphics.assets':'Loads images from the mod',
 'input.read':'Reads controller input','input.focus':'May reserve D-pad, Cross and Circle while a menu is visible and play menu sounds',
 'ped.read':'Reads character state','animation.read':'Reads the current animation',
 'entity.read':'Reads object details','player.health':'Restores health or armor',
 'player.teleport':'Moves your character or vehicle','player.wanted':'Changes your wanted level',
 'player.protect':'Temporarily protects your character','blip.write':'Manages map markers',
 'world.time':'Changes game time','world.read':'Reads the clock and waypoint',
 'vehicle.repair':'Repairs your vehicle','storage.read':'Reads this mod’s settings',
 'storage.write':'Saves this mod’s settings','hud.notify':'Shows notifications'
};
const describe=c=>accessText[c]||base.capabilities[c]||c;
function accessSummary(parent,caps){
 const root=box(parent,'accessSummary');
 el('strong','Access for detected calls',root);
 if(!caps.length)el('p','No additional access detected for these calls.',root);
 for(const cap of caps){
  const line=el('div','',root);line.prepend(icon('check'));el('span',describe(cap),line);
 }
 if(caps.length){
  const d=el('details','',root);el('summary','Developer details · permissions',d);
  el('p','A permission is a line in the mod’s access list. The exporter checks this list once per build. It never prompts on each frame.',d);
  for(const cap of caps)el('p',cap+' · '+describe(cap),d);
 }
}
function settings(){
 modal('Game compatibility');
 el('p','Studio is set up for GTA VI 1.0.2.1 on PS5 with Leonida Menu v0.7.1 and Lua4u v13. Leave this setting as it is for that version.',sheet);
 const line=box(sheet,'pair');el('strong',menuName(),line);
 button(line,'Use recommended',()=>{profile.value='symbols-v1';panel.close();switchProfile()},'action','check');
 const adv=el('details','',sheet);adv.open=profile.value!=='symbols-v1';
 el('summary','Advanced · Change supported features',adv);
 el('p','A profile is the set of features your loader supports. Symbols v1 is the default. Older profiles limit which calls you can use. The full proposal includes simulator-only calls.',adv);
 const l=el('label','Target profile  ',adv);l.append(profile);
 button(adv,'Compare profiles',()=>compare(),'action','compare');
 el('h3','Use several native functions in a mod',adv);
 el('p','Choose your functions, then copy the Lua or Luau code into your script.',adv);
 button(adv,'Generate code',builder,'action','box');
 el('h3','Why does a mod list what it uses?',sheet);
 el('p','A speed display reads the player’s vehicle and its speed, then draws a number. This does not give it the ability to change the weather or teleport you. Studio lists the access it detects for your review.',sheet);
}
function startPage(push=true){
 if(panel.open)panel.close();
 renderSurface(false);
 $('startView').hidden=false;
 $('home').setAttribute('aria-pressed','true');
 $('filters').hidden=true;$('directoryView').hidden=true;
 for(const t of tabs)t.setAttribute('aria-pressed','false');
 if(push)locationFor('start',true);
}
function firstMod(){projectEditor.form()}
function promptGuide(){
 const lang=projectEditor.language();
 modal('Create a mod with AI');
 el('p','Describe your idea, then copy the request into your AI tool. Paste the resulting code into the editor. Studio sends nothing.',sheet);
 const label=el('label','What should your mod do?',sheet);
 const idea=el('textarea','',label);
 idea.maxLength=1200;idea.rows=3;idea.placeholder='Show my speed in km/h only while I am in a vehicle.';
 el('small','Leave this blank to try the speedometer example.',sheet);
 const output=box(sheet,'promptOutput');
 function update(){
  const request=idea.value.trim()||idea.placeholder;
  const prompt=[
   'Help me build my first mod for Leonida Menu v0.7.1, GTA VI 1.0.2.1 on PS5 in story mode.',
   'My idea: '+request,
   'Read README.md and ai/AUTHORING.md in my local Leonida SDK folder. If you cannot read them, ask me to open the SDK folder first.',
   'Use '+lang+' and the symbols-v1 profile. Return one complete script I can paste into the Studio editor. Use local L = require("@leonida/sdk") and call the SDK through L. Use no other files or assets.',
   'Check each operation against the local SDK. Explain any missing features and ask me before changing my idea. Use only the access needed and explain it in simple words.',
   'Explain how to try the mod in simple words. Do not run code, change files or install anything. Studio creates the manifest and exports the script.'
  ].join('\n\n');
  output.replaceChildren();code('Starter prompt',prompt,output);
 }
 idea.oninput=update;update();
 button(sheet,projectEditor.inForm()?'Back to form':'Back to editor',()=>projectEditor.inForm()?firstMod():panel.close(),'chip');
 idea.focus();
}
function manualGuide(){
 modal('Make a small HUD');
 el('h3','1. Pick a name',sheet);
 el('p','Enter your mod name and author, or use Skip to try the defaults. Leave Hello HUD selected.',sheet);
 el('h3','2. Write in Studio',sheet);
 el('p','Select Create mod. Find HELLO in the code and change it to HI. Your draft stays in this browser when storage is available.',sheet);
 el('h3','3. Keep your work',sheet);
 el('p','Choose Save project for an editable copy. Choose Export for PS5 for the game files and installation instructions.',sheet);
 button(sheet,'Start writing',firstMod,'solid','source');
}
$('home').onclick=()=>startPage();
$('firstMod').onclick=firstMod;
$('openReader').onclick=()=>reader();
$('startSearch').onclick=quickSearch;
$('startExample').onclick=()=>loadExample('gauge');
$('startGallery').onclick=()=>gallery();
$('startSpeed').onclick=()=>go('Vehicle.speed');
function renderSurface(isReader){
 $('projectView').hidden=true;$('projectTab').setAttribute('aria-pressed','false');
 $('startView').hidden=true;
 $('home').setAttribute('aria-pressed','false');
 work.hidden=!isReader;
 $('filters').hidden=isReader;$('directoryView').hidden=isReader;
 $('reader').setAttribute('aria-pressed',String(isReader));
 $('compat').textContent=menuName();
 if(isReader)for(const t of tabs)t.setAttribute('aria-pressed','false');
}
function reader(push=true){
 if(panel.open)panel.close();
 renderSurface(true);
 if(push)locationFor('studio',true);
 if(initial){
  initial=false;
  try{current=prepareFile('Gauge.luau',sampleText,true);files=[current]}
  catch(e){notify(e.message)}
 }
 paintWorkspace();
}
function prepareFile(name,text,demo=false){
 const analysis=StudioAnalysis.analyze(text,localIndex);
 const lines=text.split(/\r\n?|\n/),byLine=new Map();
 for(const t of analysis.tokens){
  if(!byLine.has(t.line))byLine.set(t.line,[]);
  byLine.get(t.line).push(t);
 }
 return {id:++fileSerial,name,text,bytes:new TextEncoder().encode(text).length,lines,analysis,byLine,demo};
}
function activeFiles(){return files.filter(f=>!f.demo)}
function displayName(f){return (f.demo?'Example · ':'')+f.name}
function uniqueFileName(original,batch){
 const taken=new Set(batch.map(f=>f.name));
 let name=original,n=1;
 while(taken.has(name))name=original.replace(/(\.[^.]+)$/, ' ('+(++n)+')$1');
 return name;
}
function focusedFn(){
 if(!current)return null;
 let found=null;
 for(const fn of current.analysis.functions){
  if(fn.line<=activeLine&&activeLine<=fn.end&&(!found||fn.line>=found.line))found=fn;
 }
 return found;
}
function jumpLine(f,line=1,name=''){
 current=f;workMode='Source';activeLine=Math.min(f.lines.length,Math.max(1,line));selectedName=name;
 paintWorkspace();
}
function loadExample(id){
 const p=projects.find(p=>p.id===id);
 if(!p)return;
 try{
  const fresh=prepareFile(p.manifest.name+(p.lang==='Luau'?'.luau':'.lua'),p.files[p.manifest.entry],true);
  initial=false;files=[...activeFiles(),fresh];current=fresh;activeLine=1;selectedName='';workMode='Source';reader();
 }catch(e){notify(e.message)}
}
const budget=16*1024*1024;
function acceptFiles(queue){
 if(queue.length+activeFiles().length>24)throw Error('Open up to 24 scripts at a time.');
 let size=activeFiles().reduce((n,f)=>n+f.bytes,0);
 for(const f of queue){
  if(!/\.(lua|luau|pseudo|txt)$/i.test(f.name))throw Error('Choose .lua, .luau, .pseudo or .txt files.');
  if(f.size>8*1024*1024)throw Error('Choose a text file up to 8 MiB.');
  size+=f.size;
 }
 if(size>budget)throw Error('Split the batch into smaller groups of up to 16 MiB.');
}
function checkBatch(batch){
 if(batch.reduce((sum,f)=>sum+f.bytes,0)>budget||batch.reduce((sum,f)=>sum+f.analysis.tokens.length,0)>800000)
  throw Error('This batch is too large. Open fewer files or shorter excerpts.');
}
async function ingest(queue){
 if(!queue.length||busy)return;
 busy=true;
 try{
  acceptFiles(queue);
  const incoming=[];
  for(const f of queue){
   $('workStatus').textContent='Reading '+f.name+'…';
   const script=prepareFile(uniqueFileName(f.name,[...activeFiles(),...incoming]),await f.text());
   script.originalName=f.name;incoming.push(script);
   checkBatch([...activeFiles(),...incoming]);
  }
  files=[...activeFiles(),...incoming];current=incoming[0];activeLine=1;selectedName='';workMode=incoming.length>1?'Migration':'Source';
  if(panel.open)panel.close();
 }catch(e){alertWork(e.message)}
 finally{busy=false;paintWorkspace()}
}
let workError='';
function alertWork(message){workError=message}
function sourcePicker(parent){
 const picker=el('input','',parent);picker.type='file';picker.multiple=true;picker.accept='.lua,.luau,.pseudo,.txt';picker.hidden=true;
 picker.onchange=()=>ingest(Array.from(picker.files));
 button(parent,'Open files',()=>picker.click(),'solid','plus');
}
function pasteText(){
 modal('Read a script');
 el('p','Paste a Lua, Luau or Script Reborn text excerpt. Studio only reads the text. Closing the page clears imported files.',sheet);
 const body=el('textarea','',sheet);body.rows=10;body.spellcheck=false;body.placeholder='Paste code here…';body.setAttribute('aria-label','Script excerpt');
 const row=box(sheet,'toolrow'),err=el('p','',sheet);err.className='bad';
 button(row,'Analyze',()=>{
  try{
   if(!body.value.trim())throw Error('Paste a script first.');
   const name=uniqueFileName('Excerpt-'+(fileSerial+1)+'.txt',activeFiles());
   acceptFiles([{name,size:new TextEncoder().encode(body.value).length}]);
   if(busy)throw Error('Wait for the current import to finish.');
   const f=prepareFile(name,body.value);checkBatch([...activeFiles(),f]);files=[...activeFiles(),f];panel.close();jumpLine(f);
  }catch(e){err.textContent=e.message}
 },'solid','native');
 button(row,'Try sample',()=>{body.value='function speedPanel(vehicle) {\n  NATIVE::GET_ENTITY_SPEED(vehicle);\n  NATIVE::GET_CLOCK_HOURS();\n  NATIVE::GET_ENTITY_MODEL(vehicle);\n}';body.focus()},'action');
 body.focus();
}
function readerHelp(){
 modal('How to use Script reader');
 el('p','Read mods and see which calls Leonida supports. No game, account or extra files required.',sheet);
 el('h3','1. Follow the speedometer',sheet);
 el('p','In Gauge.luau, select L.Events.onTick in Functions. Click speed in the source to see its other uses. Choose Call graph, then Vehicle.speed to read the SDK instructions.',sheet);
 button(sheet,'Show me the speed calculation',()=>{
  loadExample('gauge');
  const fn=current?.analysis.functions.find(fn=>fn.name.includes('onTick'));
  if(fn)jumpLine(current,fn.line);
 },'solid','source');
 el('h3','2. Read your own mod',sheet);
 el('p','Click Open files or drop .lua, .luau, .pseudo or .txt files here. For a snippet, use Paste code and Analyze. Studio keeps the text in this tab until you clear it or reload. It never runs your mod.',sheet);
 el('h3','3. Check what needs work',sheet);
 el('p','Migration lists the calls it recognizes across your files. Click a name to jump to the line. Dynamic calls can be missed.',sheet);
 const more=el('details','',sheet);el('summary','Optional · Script Reborn numeric references',more);
 el('p','If a Script Reborn text export uses numbers in place of native names, you can supply your own nativeinfo.json here.',more);
 button(more,localIndex?'Manage local index':'Load local index',importIndex,'action','book');
}
function importIndex(){
 modal('Script Reborn index');
 el('p','Optional. Open your copy of nativeinfo.json to look up numeric references. Studio only links matching names and namespaces. Loading or clearing an index rescans all open files.',sheet);
 const input=el('input','',sheet);input.type='file';input.accept='.json';input.hidden=true;
 const status=el('p',localIndex?count(localIndex.aliases.size)+' linked names':'No external index loaded.',sheet);
 function swapIndex(value){
  const prior=localIndex;localIndex=value;
  try{
   const next=files.map(f=>({...prepareFile(f.name,f.text,f.demo),originalName:f.originalName}));
   current=next[files.indexOf(current)]||null;files=next;
   panel.close();paintWorkspace();notify(value?count(value.aliases.size)+' linked names':'Index cleared');
  }catch(e){localIndex=prior;status.textContent=e.message}
 }
 input.onchange=async()=>{
  const file=input.files[0];if(!file)return;
  try{
   if(!file.size||file.size>8*1024*1024)throw Error();
   const text=await file.text();if(input.isConnected&&panel.open)swapIndex(indexMetadata(text));
  }catch{status.textContent='Choose a supported nativeinfo.json file up to 8 MiB.'}
 };
 const controls=box(sheet,'toolrow');button(controls,'Load local index',()=>input.click(),'action','book');
 if(localIndex)button(controls,'Unload',()=>swapIndex(null));
}
function paintWorkspace(){
 if(workMode!=='Call graph')graphFocus=null;
 if(work.hidden)return;
 work.replaceChildren();
 const toolbar=box(work,'workbar');
 const left=box(toolbar,'toolrow');
 sourcePicker(left);button(left,'Paste code',pasteText,'action','copy');
 button(left,'How to use',readerHelp,'action','help');
 const modes=box(toolbar,'modes');
 for(const name of ['Source','Call graph','Migration']){
  const b=button(modes,name,()=>{workMode=name;paintWorkspace()},'');
  b.setAttribute('aria-pressed',String(name===workMode));
 }
 const note=el('div',workError,work);note.id='workStatus';note.setAttribute('role','status');
 workError='';
 if(!current){
  const empty=box(work,'emptyStage');
  el('h1','Explore a script',empty);el('p','Drop Lua, Luau or Script Reborn text files here. Studio reads them locally without running them.',empty);
  button(empty,'Open Gauge example',()=>loadExample('gauge'),'solid','book');return;
 }
 if(current.demo){
  const intro=box(work,'introStrip');intro.prepend(icon('book'));
  el('span',current.text===sampleText?'This example shows car speed. Select L.Events.onTick, then Call graph to see how it reads Vehicle.speed. You can also open your own mod.':'You’re reading an example. Pick a function, click a name to find its uses or open your own mod. Nothing runs here.',intro);
 }
 const split=box(work,'worksplit'),side=box(split,'workside');
 const filetitle=box(side,'linebar');el('strong','Files · '+files.length,filetitle);
 if(files.length)button(filetitle,'Clear',()=>{
  if(busy)return;
  files=[];current=null;selectedName='';activeLine=1;workMode='Source';paintWorkspace();
 },'chip');
 const tree=box(side,'filetree');
 for(const f of files){
  const row=box(tree,'fileRow');
  const b=button(row,displayName(f),()=>jumpLine(f),'','native');b.setAttribute('aria-current',String(f===current));
  if(files.length>1)button(row,'',()=>{
   if(busy)return;
   files=files.filter(x=>x!==f);if(f===current)jumpLine(files[0]);else paintWorkspace();
  },'close','close','Close '+displayName(f));
 }
 const title=box(side,'linebar');el('strong','Functions · '+current.analysis.functions.length,title);
 const search=el('input','',side);search.type='search';search.placeholder='Find a function';search.setAttribute('aria-label','Find a function');
 const list=box(side,'funcList');
 function drawList(){
  const q=normalize(search.value);list.replaceChildren();
  const matches=current.analysis.functions.filter(fn=>normalize(fn.name).includes(q));
  const focus=graphFocus==='Top level'?null:focusedFn();
  if(!q)jumpButton(list,'Top level',1,!focus);
  if(!matches.length&&q)el('p','No matching function',list).className='note';
  let i=0;
  function more(){
   const block=matches.slice(i,i+100);i+=block.length;
   for(const fn of block)jumpButton(list,fn.name,fn.line,fn===focus);
   if(i<matches.length){const next=button(list,'More functions',()=>{next.remove();more()},'chip')}
  }
  function jumpButton(parent,name,line,active){
   const b=button(parent,'',()=>{
    if(workMode!=='Call graph')return jumpLine(current,line);
    activeLine=line;selectedName='';graphFocus=name==='Top level'?'Top level':null;paintWorkspace();
   },'jumpFn');
   el('span',name,b);el('small','L'+line,b);b.setAttribute('aria-current',String(active));return b;
  }
  more();
 }
 drawList();search.oninput=drawList;
 const area=box(split,'workarea');
 if(workMode==='Source')sourcePanel(area);
 if(workMode==='Call graph')callGraph(area);
 if(workMode==='Migration')migrationPanel(area);
 const footer=box(work,'workFoot');
 el('span','Local only · Read-only · Drag files here to add a batch',footer);
 el('span','Text analysis · '+count(current.analysis.lines)+' lines · '+count(current.analysis.hits)+' SDK and native calls',footer);
}
work.ondragover=e=>{if(e.dataTransfer.types.includes('Files')){e.preventDefault();e.dataTransfer.dropEffect='copy'}};
work.ondrop=e=>{e.preventDefault();ingest(Array.from(e.dataTransfer.files))};

// Paint a page of lines instead of making a DOM element for the entire input.
function sourcePanel(area){
 const f=current, a=f.analysis;
 const head=box(area,'linebar headline');
 const filetitle=el('strong',displayName(f),head);filetitle.prepend(icon('native'));
 const jump=box(head,'toolrow');
 const number=el('input','',jump);number.type='number';number.min=1;number.max=f.lines.length;number.value=activeLine;number.setAttribute('aria-label','Go to line');
 const seek=()=>{const line=Number(number.value);if(Number.isInteger(line)&&line>0&&line<=f.lines.length)jumpLine(f,line);else notify('Enter a line from 1 to '+f.lines.length)};
 number.onkeydown=e=>{if(e.key==='Enter')seek()};
 button(jump,'Go',seek,'chip');
 const split=box(area,'editorSplit'),pane=box(split,'editorPane'),source=box(pane,'sourceView'),inspector=box(split,'inspect');
 const first=1+Math.floor((activeLine-1)/100)*100,last=Math.min(first+99,f.lines.length);
 const symbols=new Map(),painted=new Map();
 let used=0;
 for(let line=first;line<=last;line++){
  const row=box(source,'codeLine');painted.set(line,row);
  const marker=button(row,String(line),()=>select(line,''),'lineNo');marker.title='Select line '+line;
  const raw=f.lines[line-1],content=el('span','',row);
  let pos=0;
  if(raw.length<12000&&used<10000)for(const token of f.byLine.get(line)||[]){
   if(token.start>pos)content.append(raw.slice(pos,token.start));
   const span=el('span',token.text,content);
   span.className='tok-'+token.kind;
   if(token.kind==='identifier'&&(/^[A-Z]/.test(token.text)||raw[token.start-1]==='.'))span.classList.add('sdk');
   if(token.kind==='identifier'){
    if(!symbols.has(token.text))symbols.set(token.text,[]);
    symbols.get(token.text).push(span);
    span.onmouseenter=()=>highlight(token.text);span.onmouseleave=()=>highlight(selectedName);
    span.onclick=()=>select(line,token.text);
   }
   pos=token.end;used++;
  }
  content.append(raw.slice(pos));row.onclick=e=>{if(e.target===row||e.target===content)select(line,'')};
 }
 const foot=box(pane,'linebar');
 const prev=button(foot,'Previous',()=>jumpLine(f,first-100),'chip');prev.disabled=first===1;
 el('small',first+'–'+last+' / '+count(f.lines.length),foot);
 const next=button(foot,'Next',()=>jumpLine(f,last+1),'chip');next.disabled=last===f.lines.length;
 let marked='';
 function highlight(text){
  if(marked===text)return;
  for(const node of symbols.get(marked)||[])node.classList.remove('match');
  for(const node of symbols.get(text)||[])node.classList.add('match');
  marked=text;
 }
 function select(line,word){
  if(!work.contains(source))return;
  activeLine=line;selectedName=word;number.value=line;highlight(word);
  for(const [key,row] of painted)row.classList.toggle('at',key===line);
  const fn=focusedFn();
  for(const b of work.querySelectorAll('.jumpFn'))b.setAttribute('aria-current',String(b.lastChild.textContent==='L'+(fn?.line||1)&&b.firstChild.textContent===(fn?.name||'Top level')));
  inspector.replaceChildren();
  if(word){
   const refs=a.references.get(word)||[];
   el('strong','Find references',inspector);
   el('h3',word,inspector);
   el('p',refs.length+' occurrences in this file. Matching names can have different scopes.',inspector).className='note';
   let shown=0;
   const pageRefs=()=>{
    for(const ref of refs.slice(shown,shown+60))button(inspector,'L'+ref.line+' · '+ref.scope,()=>jumpLine(f,ref.line,word),'sideLink');
    shown+=60;
    if(shown<refs.length){const more=button(inspector,'Show more',()=>{more.remove();pageRefs()},'chip')}
   };
   button(inspector,'Back to overview',()=>select(activeLine,''),'chip');pageRefs();return;
  }
  el('strong',fn?'Current function':'File overview',inspector);
  if(fn)el('h3',fn.name,inspector);
  el('p',fn?'Lines '+fn.line+'–'+fn.end:a.functions.length+' functions · '+a.language,inspector).className='note';
  el('p','Select a name in the code to find every use.',inspector).className='note';
  const calls=a.items.filter(x=>!fn||x.sites.some(s=>s.scope===fn.scope));
  const caps=accessFor(calls);
  if(caps.length)accessSummary(inspector,caps);
  if(calls.length)el('strong','Call reference',inspector);
  for(const it of calls.slice(0,40)){
   const r=resolveItem(it,active);
   if(r.id)button(inspector,it.name,()=>go(r.id),'sideLink','link');
   else el('p',it.name+' · Unknown',inspector).className='note';
  }
  if(a.warnings.length)button(inspector,'Review warnings',()=>{workMode='Migration';paintWorkspace()},'chip');
 }
 select(activeLine,selectedName);
 const activeRow=painted.get(activeLine);
 if(activeRow)source.scrollTop=Math.max(0,activeRow.offsetTop-66);
}
function accessFor(items){
 const caps=new Set();
 for(const it of items){
  const res=resolveItem(it,active);
  const ids=res.status==='Adapter'?active.adapters[it.name].workflowPermissions:
   res.status==='SDK'?data.operations[it.name].permissions:[];
  for(const c of ids||[])caps.add(c);
 }
 for(const cap of caps)if(base.profile.alsoRequires?.[cap])for(const extra of base.profile.alsoRequires[cap])caps.add(extra);
 return [...caps].sort();
}
function callGraph(area){
 const f=current,a=f.analysis,selected=focusedFn();
 const nodes=[{name:'Top level',scope:'Top level',line:1,calls:a.topCalls},...a.functions];
 const node=graphFocus==='Top level'?nodes[0]:selected||nodes[0];
 const head=box(area,'linebar headline');el('strong','Call graph',head);
 button(head,'View source',()=>jumpLine(f,node.line),'action','native');
 el('p','Select a node to follow it. Edges are possible calls in this file, matched by name. Callbacks can also run directly from game events.',area).className='note graphNote';
 const graph=box(area,'graph');
 const callers=box(graph,'nodeCol'),center=box(graph,'nodeCenter'),out=box(graph,'nodeCol');
 const incoming=nodes.filter(n=>n.calls.some(c=>c.name===node.name));
 const names=new Set(node.calls.map(c=>c.name));
 const outgoing=nodes.filter(n=>names.has(n.name));
 const calls=a.items.filter(it=>it.sites.some(s=>s.scope===node.scope));
 function branch(parent,n){
  const b=button(parent,n.name,()=>{activeLine=n.line;selectedName='';graphFocus=n===nodes[0]?'Top level':null;paintWorkspace()},'node');
  el('small','Line '+n.line,b);
 }
 el('strong','Called by',callers);
 for(const n of incoming.slice(0,80))branch(callers,n);
 if(!incoming.length)el('p',node.name.includes('callback')?'Event callback':'No matching caller',callers).className='note';
 const focus=button(center,node.name,()=>jumpLine(f,node.line),'node centerNode');
 el('small','Open line '+node.line,focus);
 el('strong','Calls',out);
 for(const n of outgoing.slice(0,80))branch(out,n);
 for(const it of calls.slice(0,80)){
  const r=resolveItem(it,active);
  const b=button(out,it.name,()=>r.id?go(r.id):jumpLine(f,it.sites.find(s=>s.scope===node.scope).line),'node apiNode');
  el('small',r.status,b);
 }
 if(!calls.length&&!outgoing.length)el('p','No recognized calls',out).className='note';
 if(incoming.length>80||outgoing.length>80||calls.length>80)el('p','Showing the first 80 nodes in each group.',area).className='note';
 const bar=box(area,'graphNav');
 for(const n of nodes.slice(0,80)){
  const b=button(bar,n.name,()=>{activeLine=n.line;selectedName='';graphFocus=n===nodes[0]?'Top level':null;paintWorkspace()},'chip');
  b.setAttribute('aria-pressed',String(n===node));
 }
}
function buildReport(files,p){
 return files.map(f=>{
  const a=f.analysis;
  const calls=a.items.map(it=>{
   const {id,status}=resolveItem(it,p);
   const name=it.name;
   const info=status==='Adapter'?p.adapters[name]:null;
   const guide=lookup.get(name);
   return {name,status,id,lines:it.sites.map(s=>s.line),operation:info?.operation||guide?.operation||null,
    signature:info?.signature||null,advice:info?.guidance||guide?.guidance||null};
  });
  return {file:f.name,originalName:f.originalName||f.name,lines:a.lines,functions:a.functions.length,access:accessFor(a.items),calls,
   suggestions:a.migrations||[],warnings:a.warnings};
 });
}
function migrationPanel(area){
 const reports=buildReport(files,active);
 const all=reports.flatMap((f,i)=>f.calls.map(call=>({call,i})));
 const totalSites=all.reduce((total,row)=>total+row.call.lines.length,0);
 const supported=all.filter(({call:c})=>['SDK','Adapter'].includes(c.status));
 const supportedSites=supported.reduce((total,row)=>total+row.call.lines.length,0);
 const names=new Set(supported.filter(({call:c})=>c.status==='Adapter').map(({call:c})=>c.name));
 const caps=[...new Set(reports.flatMap(r=>r.access))].sort();
 const head=box(area,'linebar headline');el('strong','Migration report',head);
 const actions=box(head,'toolrow');
 button(actions,'Save JSON',()=>{
  const text=JSON.stringify({studio:base.profile.version,profile:profile.value,staticReview:true,permissions:caps,files:reports},null,2);
  const link=el('a','',actions);
  link.href=URL.createObjectURL(new Blob([text],{type:'application/json'}));link.download='Leonida-migration.json';
  link.click();setTimeout(()=>{URL.revokeObjectURL(link.href);link.remove()},3000);
 },'action','book');
 if(names.size)button(actions,'Generate code for '+names.size+' native'+(names.size===1?'':'s'),()=>{names.forEach(n=>cart.add(n));save();syncCart();builder()},'solid','plus');
 const body=box(area,'reportBody'),stats=box(body,'reportCards');
 for(const [key,n] of [['Files',reports.length],['Calls',totalSites],['Supported',supportedSites],['Needs review',totalSites-supportedSites]]){
  const col=box(stats,'metric');el('strong',count(n),col);el('small',key,col);
 }
 el('p','Static check of names per file. Review counts include guides, references and unknown calls. Even a matching name may need new arguments. Check the full project before export.',body).className='note';
 accessSummary(body,caps);
 const technical=el('details','',body);el('summary','Copy detected access for manifest.json',technical);
 code('Merge with your existing list',JSON.stringify({permissions:caps},null,2),technical);
 el('p','Dynamic calls, extra assets and unresolved code may need more access. Review the export plan.',technical).className='note';
 const controls=box(body,'toolrow');
 const file=el('select','',controls);file.setAttribute('aria-label','Report file');file.add(new Option('All files',''));
 reports.forEach((f,i)=>file.add(new Option(f.file,String(i))));
 const status=el('select','',controls);status.setAttribute('aria-label','Report status');
 status.add(new Option('All statuses',''));status.add(new Option('Needs review','review'));
 for(const key of new Set(all.map(({call})=>call.status)))status.add(new Option(key,key));
 const field=el('input','',controls);field.type='search';field.placeholder='Filter by call…';field.setAttribute('aria-label','Filter by call');
 const matches=box(body,'reportCalls');
 function update(){
  matches.replaceChildren();
  const subset=all.filter(({call:c,i})=>(!file.value||i===Number(file.value))&&(!status.value||
   (status.value==='review'?!['SDK','Adapter'].includes(c.status):status.value===c.status))&&normalize(c.name).includes(normalize(field.value)));
  if(!subset.length)el('p','No matching calls in this selection.',matches).className='note';
  let i=0;
  function show(){
   for(const {call:c,i:num} of subset.slice(i,i+80)){
    const row=box(matches,'reportCall');
    const left=box(row,'');
    const line=button(left,c.name,()=>jumpLine(files[num],c.lines[0]),'sideLink');
    line.title='Go to first occurrence';
    el('small',reports[num].file+' · '+c.lines.length+'× · L'+c.lines.slice(0,6).join(', L')+(c.lines.length>6?' …':''),left);
    if(c.operation)el('small','SDK equivalent · '+c.operation,left);
    const jump=button(row,c.status+(c.id?' ↗':''),()=>go(c.id),'chip');jump.disabled=!c.id;
   }
   i+=80;
   if(i<subset.length){const more=button(matches,'Show more',()=>{more.remove();show()},'action')}
  }
  show();
 }
 for(const c of controls.children)c.oninput=update;update();
 for(const [i,r] of reports.entries()){
  if(!r.warnings.length&&!r.suggestions.length)continue;
  const d=el('details','',body);
  el('summary',r.file+' · '+r.warnings.length+' warnings · '+r.suggestions.length+' migration hints',d);
  for(const it of [...r.warnings,...r.suggestions].slice(0,100)){
   button(d,'L'+it.line+' · '+(it.message||it.name+' → '+it.operation),()=>jumpLine(files[i],it.line),'sideLink');
  }
 }
}
$('reader').onclick=()=>reader();
$('compatButton').onclick=settings;

