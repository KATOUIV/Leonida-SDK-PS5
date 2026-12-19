// Authoring is local. Code is stored as text and is never executed by Studio.
const StudioProject=(()=>{
 const utf8=new TextEncoder();
 const hud='-- Change HELLO to your own short greeting.\n'+
 'local L = require("@leonida/sdk")\n\n'+
 'L.Events.onDraw(function()\n'+
 '    if not L.SDK.has("graphics.draw") then return end\n'+
 '    local area = L.Graphics.safeArea()\n'+
 '    if not area then return end\n\n'+
 '    local position = L.Math.vec2(area.x + 32, area.y + 32)\n'+
 '    local ink = L.Color.rgba(140, 215, 255, 255)\n'+
 '    if not position or not ink then return end\n'+
 '    L.Draw.text("HELLO", position, ink, {size = 30})\n'+
 'end)\n';
 function valid(info){
  for(const [key,label,max] of [['name','Mod name',80],['author','Author',80],['description','Description',512]]){
   const text=info[key];
   if(typeof text!=='string'||(!text.trim()&&key!=='description')||[...text].length>max||/[\x00-\x1f\x7f-\x9f\ud800-\udfff]/u.test(text))
    throw Error(label+' must be a single line of up to '+max+' characters.');
  }
  if(typeof info.version!=='string'||info.version.length>64||!/^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$/.test(info.version))
   throw Error('Use a version like 1.0.0 without leading zeros.');
  if(!['lua','luau'].includes(info.lang))throw Error('Choose Lua or Luau.');
  if(typeof info.id!=='string'||!/^studio\.mod\.[a-z][a-z0-9-]{0,88}[a-z0-9]$/.test(info.id))throw Error('Invalid project ID.');
 }
 function createId(name){
  const words=name.toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g,'').replace(/[^a-z0-9]+/g,'-').slice(0,44).replace(/^-+|-+$/g,'');
  const unique=Array.from(crypto.getRandomValues(new Uint8Array(6)),b=>b.toString(16).padStart(2,'0')).join('');
  return 'studio.mod.m'+(words?'-'+words:'')+'-'+unique;
 }
 function inspect(draft){
  valid(draft);
  if(!draft.source.trim()||draft.source.includes('\0'))throw Error('Write some code before downloading this project.');
  if(utf8.encode(draft.source).length>base.profile.limits.package.sourceFileBytes)throw Error('This source file is over the SDK limit of 128 KiB.');
  const result=StudioAnalysis.analyze(draft.source);
  const supported=directory.profiles['symbols-v1'];
  const caps=new Set(),notes=result.warnings.map(x=>'Line '+x.line+' · '+x.message);
  const provided=new Set(result.functions.map(fn=>fn.name));
  for(const item of result.items){
   if(item.kind==='native'&&provided.has('N.'+item.name))continue;
   const op=item.kind==='api'&&supported.names.includes(item.name)?(supported.overrides.operations[item.name]||base.operations[item.name]):null;
   if(!op){notes.push('Line '+item.sites[0].line+' · Check '+item.name+' in the reference before export.');continue}
   for(const cap of op.permissions)caps.add(cap);
  }
  if(caps.has('input.focus'))caps.add('input.read');
  if(caps.has('hud.notify'))caps.add('graphics.draw');
  const {id,name,author,version,description,lang}=draft;
  const manifest={id,name,author,version,sdk:base.profile.version,entry:'main.'+lang,permissions:[...caps].sort()};
  if(description)manifest.description=description;
  return {manifest,notes,result};
 }
 // The game download and the editable project each contain exactly two files.
 function zip(entries){
  const body=[],directory=[];
  let offset=0,centralSize=0;
  for(const [filename,content] of entries){
   const name=utf8.encode(filename),data=typeof content==='string'?utf8.encode(content):content;
   let crc=-1;
   for(const byte of data){
    crc^=byte;
    for(let i=0;i<8;i++)crc=(crc>>>1)^((crc&1)?0xedb88320:0);
   }
   const head=new Uint8Array(30),view=new DataView(head.buffer);
   view.setUint32(0,0x04034b50,true);view.setUint16(4,20,true);view.setUint16(6,0x800,true);
   view.setUint16(12,33,true);view.setUint32(14,~crc,true);
   view.setUint32(18,data.length,true);view.setUint32(22,data.length,true);view.setUint16(26,name.length,true);
   const index=new Uint8Array(46),iv=new DataView(index.buffer);
   iv.setUint32(0,0x02014b50,true);iv.setUint16(4,20,true);
   index.set(head.subarray(4),6);iv.setUint32(42,offset,true);
   body.push(head,name,data);directory.push(index,name);
   offset+=head.length+name.length+data.length;centralSize+=index.length+name.length;
  }
  const end=new Uint8Array(22),view=new DataView(end.buffer);
  view.setUint32(0,0x06054b50,true);view.setUint16(8,2,true);view.setUint16(10,2,true);
  view.setUint32(12,centralSize,true);view.setUint32(16,offset,true);
  return new Blob([...body,...directory,end],{type:'application/zip'});
 }
 // Use the same JSON field order, byte escapes and permission order as the desktop exporter.
 function literal(value){
  if(typeof value==='string')return '"'+value.replace(/[\x00-\x1f"\\\x7f]/g,c=>'\\'+String(c.charCodeAt(0)).padStart(3,'0'))+'"';
  if(Array.isArray(value))return '{'+value.map(literal).join(',')+'}';
  return '{'+Object.keys(value).map(k=>'['+literal(k)+']='+literal(value[k])).join(',')+'}';
 }
 function review(draft){
  const {manifest,notes,result}=inspect(draft);
  const tokens=result.tokens.filter(t=>t.kind!=='comment');
  for(let i=0;i<tokens.length;i++){
   const token=tokens[i];
   if(token.kind==='identifier'&&token.text==='require'){
    const start=i+(tokens[i+1]?.text==='('?2:1);
    if(!['"@leonida/sdk"',"'@leonida/sdk'"].includes(tokens[start]?.text))
     notes.push('Line '+token.line+' · Use a single script with the built-in SDK. Other modules are not included.');
   }
  }
  if(manifest.permissions.includes('graphics.assets'))notes.push('This editor supports a single source file. Remove external textures before exporting.');
  if(manifest.permissions.some(c=>!directory.export.allowed.includes(c)))notes.push('Some calls are unavailable for this menu version.');
  if(result.language==='Pseudo')notes.push('Write Lua or Luau before exporting. Pseudocode can only be read.');
  if(notes.length)throw Error(notes.slice(0,4).join('\n'));
  const settings=manifest.permissions.some(c=>c.startsWith('storage.'));
  const parts={SOURCE:draft.source.replace(/^\uFEFF/,'').replace(/\r\n?/g,'\n'),MANIFEST:literal(manifest),
   GRANTS:literal(manifest.permissions),ID:manifest.id,LANG:literal(draft.lang),ENTRY:literal(manifest.entry)};
  const template=directory.export.templates[settings?'settings':'standard'];
  const raw=utf8.encode(template.replace(/%%PROJECT_([A-Z]+)%%/g,(_,k)=>parts[k]));
  if(raw.length>directory.profiles['symbols-v1'].limits.bundleBytes)throw Error('This plugin exceeds the game size limit.');
  let stem=draft.name.normalize('NFKD').replace(/[^a-zA-Z0-9_-]+/g,'-').slice(0,51).replace(/^-+|-+$/g,'')||'MyMod';
  if(/^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])$/i.test(stem))stem='Mod-'+stem;
  return {raw,manifest,filename:stem+'.'+draft.lang};
 }
 async function gameFiles(plan){
  const {manifest,raw,filename}=plan;
  if(!globalThis.crypto?.subtle)throw Error('This browser cannot verify local files. Open Studio in a current version of Safari or Chrome.');
  let flags=0;
  directory.export.permissions.forEach((key,i)=>{if(manifest.permissions.includes(key))flags|=1<<i});
  if(manifest.permissions.includes('world.time')&&directory.profiles['symbols-v1'].names.includes('World.advance'))flags|=1<<17;
  const bytes=new Uint8Array(raw.length+4);
  new DataView(bytes.buffer).setUint32(0,flags,true);bytes.set(raw,4);
  const grant=new Uint8Array(36);grant.set(bytes.subarray(0,4));grant.set(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),4);
  return zip([[filename,raw],[filename+'.grant',grant]]);
 }
 async function readProject(file){
  if(file.size>160*1024)throw Error('Choose a source ZIP made with Save project.');
  const bytes=new Uint8Array(await file.arrayBuffer()),view=new DataView(bytes.buffer);
  const decoder=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true});
  // Accept only the two uncompressed files created by Studio. No paths are extracted.
  let start=0;
  const entries=[];
  for(const pattern of [/^manifest\.json$/,/^main\.luau?$/]){
   if(start+30>bytes.length||view.getUint32(start,true)!==0x04034b50||view.getUint16(start+8,true)!==0)throw Error();
   const length=view.getUint32(start+18,true),offset=start+30+view.getUint16(start+26,true);
   const name=decoder.decode(bytes.subarray(start+30,offset));
   if(!pattern.test(name)||offset+length>bytes.length)throw Error();
   entries.push([name,bytes.slice(offset,offset+length)]);start=offset+length;
  }
  const rebuilt=new Uint8Array(await zip(entries).arrayBuffer());
  if(rebuilt.length!==bytes.length||!bytes.every((b,i)=>rebuilt[i]===b))throw Error();
  const m=JSON.parse(decoder.decode(entries[0][1]));
  const draft={id:m.id,name:m.name,author:m.author,version:m.version,description:m.description??'',
   lang:entries[1][0].slice(5),source:decoder.decode(entries[1][1])};
  if(m.entry!==entries[1][0]||m.sdk!==base.profile.version)throw Error();
  valid(draft);return draft;
 }
 return {valid,createId,hud,inspect,zip,review,gameFiles,readProject};
})();

const projectEditor=(()=>{
 const stage=$('projectView'),tab=$('projectTab'),drafts=new Map();
 const key='leonida.projects.v1:'+location.pathname+':';
 let currentDraft=null,pending,saveStatus,editor,restoreError=false,newInfo=null,fromForm=false;
 const unsaved=new Set();
 try{
  for(const k of Object.keys(localStorage).filter(k=>k.startsWith(key))){
   try{
    const d=JSON.parse(localStorage.getItem(k));
    StudioProject.valid(d);
    if(k!==key+d.id||typeof d.source!=='string'||!Number.isFinite(d.updated))throw Error();
    drafts.set(d.id,d);
   }catch{restoreError=true}
  }
 }catch{restoreError=true}
 const sorted=()=>[...drafts.values()].sort((a,b)=>b.updated-a.updated);
 currentDraft=sorted()[0]||null;
 tab.hidden=!currentDraft;
 function persist(d){
  d.updated=Date.now();
  drafts.set(d.id,d);
  try{
   localStorage.setItem(key+d.id,JSON.stringify(d));unsaved.delete(d.id);
  }catch{unsaved.add(d.id)}
  if(saveStatus)saveStatus.textContent=unsaved.has(d.id)?'Only in this tab · Download a backup':'Saved in this browser';
 }
 addEventListener('beforeunload',event=>{
  if(unsaved.size){event.preventDefault();event.returnValue=''}
 });
 function resume(parent){
  if(restoreError)el('p','Some drafts could not be restored. Select Save project to keep a backup.',parent).className='bad';
  if(!drafts.size)return;
  el('h3','Your drafts',parent);
  const list=box(parent,'projectList');
  for(const d of sorted()){
   const row=box(list,'pair');
   const b=button(row,d.name,()=>open(d),'action','source');
   el('small',d.author+' · v'+d.version+' · '+new Date(d.updated).toLocaleString('en-US'),b);
   button(row,'',()=>removeDraft(d),'square','close','Delete draft '+d.name);
  }
 }
 function removeDraft(d){
  modal('Delete this draft?');
  el('p','This removes “'+d.name+'” from this browser. Downloaded files are unchanged.',sheet);
  const row=box(sheet,'toolrow');
  button(row,'Cancel',firstMod);
  button(row,'Delete draft',()=>{
   try{localStorage.removeItem(key+d.id)}catch{if(!unsaved.has(d.id)){notify('Could not remove the saved draft.');return}}
   drafts.delete(d.id);unsaved.delete(d.id);
   if(currentDraft===d){currentDraft=sorted()[0]||null;tab.hidden=!currentDraft;stage.replaceChildren();startPage()}
   firstMod();
  },'action');
 }
 function form(d=null){
  fromForm=!d;
  modal(d?'Mod details':'New mod');
  el('p',d?'Update the details in manifest.json. The project ID stays the same.':'Give your mod a name. You can change these details later.',sheet);
  if(!d){
   const links=box(sheet,'toolrow');
   button(links,'With AI',promptGuide,'chip','spark');
   button(links,'Step by step',manualGuide,'chip','book');
   importProject(links);
   if(drafts.size)button(links,'My projects',choose,'chip');
  }
  const form=el('form','',sheet);form.className='modForm';
  function field(key,title,hint,max,initial='',wide=false){
   const label=el('label',title,form);if(wide)label.className='wide';
   const input=el('input','',label);
   input.name=key;input.placeholder=hint;input.maxLength=max;input.autocomplete='off';
   input.required=key!=='description';input.value=(d||newInfo)?.[key]??initial;
   return input;
  }
  const name=field('name','Mod name','My first HUD',80,'',true);
  const author=field('author','Author','Your name or nickname',80);
  const version=field('version','Version','1.0.0',64,'1.0.0');
  const description=field('description','Description (optional)','What does your mod do?',512,'',true);
  const lang=el('select','',el('label','Language',form));
  lang.add(new Option('Luau','luau'));lang.add(new Option('Lua 5.4','lua'));lang.value=(d||newInfo)?.lang||'luau';
  let starter;
  if(!d){
   starter=el('select','',el('label','Start with',form));
   starter.add(new Option('Hello HUD','hud'));starter.add(new Option('Base Menu','base-menu'));starter.add(new Option('Empty file','blank'));
   form.oninput=()=>{newInfo={name:name.value,author:author.value,version:version.value,description:description.value,lang:lang.value,starter:starter.value}};
   starter.value=newInfo?.starter||'hud';
   const guide=box(form,'starterGuide wide');
   const picture=el('img','',guide);
   picture.alt='Base Menu in the SDK simulator';
   const about=box(guide,'');
   el('strong','Base Menu · Luau',about);
   el('p','Customize the header, layout, scrolling and sounds. Hold L1 and press R3 with R1 released to open it. Use the D-pad to move or adjust a setting.',about);
   el('small','Simulator preview · Game icons may look different.',about);
   function starterChanged(){
    const menu=starter.value==='base-menu';
    if(menu){lang.value='luau';picture.src='data:image/png;base64,'+directory.menuPreview}
    guide.hidden=!menu;lang.disabled=menu;
    name.placeholder=menu?'Base Menu':'My first HUD';
   }
   starter.onchange=()=>{starterChanged();form.oninput()};
   starterChanged();
  }else el('small','Changing language renames the file. Check your syntax after switching.',form);
  const err=el('div','',form);err.className='bad wide';err.setAttribute('role','alert');
  const row=box(form,'toolrow wide');
  const submit=button(row,d?'Save changes':'Create mod',null,'solid','check');submit.type='submit';
  if(d)button(row,'Cancel',()=>panel.close(),'action');
  else button(row,'Skip',()=>{
   name.value=name.value.trim()||(starter.value==='base-menu'?'Base Menu':'My first mod');author.value=author.value.trim()||'Anonymous';
   version.value=version.value.trim()||'1.0.0';form.requestSubmit();
  },'action');
  if(!d)el('small','Skip fills in a starter name and uses Anonymous for a blank author.',form).className='wide';
  el('small','Drafts are saved in this browser when available. Download your project to keep a copy.',form).className='wide';
  form.onsubmit=e=>{
   e.preventDefault();
   const draft={id:d?.id||StudioProject.createId(name.value),name:name.value.trim(),author:author.value.trim(),
    version:version.value.trim(),description:description.value.trim(),lang:lang.value,
    source:d?d.source:starter.value==='base-menu'?directory.examples['base-menu']['main.luau']:starter.value==='hud'?StudioProject.hud:''};
   try{StudioProject.valid(draft)}catch(ex){err.textContent=ex.message;return}
   if(!d)newInfo=null;
   persist(draft);open(draft);
  };
  name.focus();
 }

 function paint(source,analysis,layer){
  const fragment=document.createDocumentFragment(),rows=source.split('\n');
  let line=1,pos=0;
  for(const t of analysis.tokens){
   while(line<t.line){fragment.append(rows[line-1].slice(pos)+'\n');line++;pos=0}
   const text=rows[line-1];
   if(t.start>pos)fragment.append(text.slice(pos,t.start));
   const span=el('span',t.text,fragment);
   span.className='tok-'+t.kind;
   if(t.kind==='identifier'&&(/^[A-Z]/.test(t.text)||text[t.start-1]==='.'))span.classList.add('sdk');
   pos=t.end;
  }
  fragment.append(rows[line-1].slice(pos));
  if(line<rows.length)fragment.append('\n'+rows.slice(line).join('\n'));
  layer.replaceChildren(fragment,'\n');
 }
 function open(d=currentDraft,push=true){
  if(!d)return firstMod();
  fromForm=false;
  if(panel.open)panel.close();
  if(profile.value!=='symbols-v1'){profile.value='symbols-v1';setup('api')}
  renderSurface(false);
  $('filters').hidden=true;$('directoryView').hidden=true;
  for(const t of tabs)t.setAttribute('aria-pressed','false');
  tab.hidden=false;tab.setAttribute('aria-pressed','true');stage.hidden=false;
  if(push)locationFor('editor',true);
  if(currentDraft!==d&&drafts.has(d.id))persist(d);
  if(currentDraft===d&&editor?.isConnected){editor.focus({preventScroll:true});return}
  currentDraft=d;
  clearTimeout(pending);stage.replaceChildren();
  const bar=box(stage,'projectBar');
  const title=box(bar,'projectTitle');el('h1',d.name,title);
  el('small',d.author+' · v'+d.version,title);
  const actions=box(bar,'toolrow');
  button(actions,'Mod details',()=>form(d),'action');
  button(actions,'My projects',choose,'action','book');
  button(actions,'Save project',download,'action','book');
  button(actions,'Export for PS5',exportGuide,'solid','box');
  const layout=box(stage,'projectLayout');
  const main=box(layout,'projectMain');
  const head=box(main,'projectRow');
  el('strong','main.'+d.lang,head);
  saveStatus=el('small',unsaved.has(d.id)?'Only in this tab · Download a backup':'Saved in this browser',head);
  const wrapper=box(main,'sourceEdit');
  const numbers=el('pre','',wrapper);numbers.className='projectLines';numbers.setAttribute('aria-hidden','true');
  const surface=box(wrapper,'writing');
  const layer=el('pre','',surface);layer.setAttribute('aria-hidden','true');
  const input=el('textarea','',surface);editor=input;
  input.setAttribute('aria-label','Code editor');input.spellcheck=false;input.wrap='off';input.autocapitalize='off';
  input.setAttribute('autocorrect','off');input.setAttribute('autocomplete','off');input.value=d.source;
  input.placeholder='Write or paste your '+(d.lang==='lua'?'Lua':'Luau')+' code here…';
  const foot=box(main,'projectRow');
  const coords=el('small','',foot);const bytes=el('small','',foot);
  const sidebar=box(layout,'projectSide');
  el('h3','Your code',sidebar);
  const status=el('p','',sidebar);status.setAttribute('role','status');
  const tip=el('p','',sidebar);
  const tools=box(sidebar,'toolrow');
  button(tools,'Find a function',quickSearch,'action','search');
  button(tools,'With AI',()=>{fromForm=false;promptGuide()},'action','spark');
  const details=el('details','',sidebar);el('summary','Project files',details);
  const preview=box(details,'projectPreview');
  el('p','Save project keeps your editable code and details. Export for PS5 prepares the files you put on your console.',sidebar).className='note';
  
  function caret(){
   const before=input.value.slice(0,input.selectionStart);
   coords.textContent='Ln '+before.split('\n').length+'   Col '+(before.length-before.lastIndexOf('\n'));
  }
  function scroll(){layer.scrollLeft=input.scrollLeft;layer.scrollTop=input.scrollTop;numbers.scrollTop=input.scrollTop}
  function refresh(){
   clearTimeout(pending);
   const length=new TextEncoder().encode(d.source).length;
   const lines=d.source.split('\n').length;
   bytes.textContent=length.toLocaleString('en-US')+' / 131,072 bytes';
   numbers.textContent=Array.from({length:Math.min(lines,131073)},(_,i)=>i+1).join('\n')+'\n';
   tip.textContent=d.source===StudioProject.hud?'Try changing HELLO to your own greeting.':
    d.source===directory.examples['base-menu']['main.luau']?'To open Base Menu, hold L1 and press R3 with R1 released. Try editing the rows or accent colors.':'';
   status.className='';preview.replaceChildren();surface.classList.remove('painted');
   try{
    const {manifest,notes,result}=StudioProject.inspect(d);
    if(result.tokens.length<10000&&lines<4000){
     paint(d.source,result,layer);surface.classList.add('painted');
    }
    status.textContent=notes.length?notes.slice(0,3).join('\n'):result.hits+' SDK calls detected · '+lines+' lines';
    if(notes.length)status.className='warningText';
    el('p',manifest.entry+' and manifest.json will be saved together. Access is estimated from direct SDK calls. Check it before export.',preview);
    code('manifest.json',JSON.stringify(manifest,null,2),preview);
    scroll();return manifest;
   }catch(e){status.className='warningText';status.textContent=e.message;scroll();return null}
  }
  function saveFile(filename,blob){
   const link=el('a','',stage);
   link.download=filename;link.href=URL.createObjectURL(blob);
   link.click();setTimeout(()=>{URL.revokeObjectURL(link.href);link.remove()},5000);
  }
  function download(){
   const manifest=refresh();
   if(!manifest){notify('Check the message beside your code.');return}
   const filename=d.name.normalize('NFKD').replace(/[^a-zA-Z0-9_-]+/g,'-').replace(/^-+|-+$/g,'')||'LeonidaMod';
   saveFile(filename+'-'+d.version+'-source.zip',StudioProject.zip([['manifest.json',JSON.stringify(manifest,null,2)+'\n'],[manifest.entry,d.source]]));
   notify('Source ZIP prepared. Use Export for PS5 for the game files.');
  }
  function exportGuide(){
   modal('Export for PS5');
   let plan;
   try{plan=StudioProject.review(d)}
   catch(error){
    el('p','Check your code first',sheet).className='bad';
    el('p',error.message,sheet).style.whiteSpace='pre-line';
    button(sheet,'Back to editor',()=>panel.close(),'action');return;
   }
   const name=plan.filename;
   el('h3',d.name+' · v'+d.version,sheet);
   el('p','Read the code before you approve this copy. Studio checks direct calls in one file. It cannot test the mod in game.',sheet);
   const grants=box(sheet,'grantList'),checks=[];
   const decision=label=>{
    const row=el('label','',grants);
    const input=el('input','',row);input.type='checkbox';
    el('span',label,row);checks.push(input);
   };
   for(const cap of plan.manifest.permissions)decision(describe(cap));
   if(!checks.length)decision('I reviewed the source. No additional access was detected.');
   const status=el('p','',sheet);status.setAttribute('role','status');
   const row=box(sheet,'toolrow');
   const approve=button(row,'Download PS5 ZIP',async()=>{
    if(!checks.every(c=>c.checked))return;
    approve.disabled=true;
    try{
     const archive=await StudioProject.gameFiles(plan);
     if(!approve.isConnected||!panel.open)return;
     saveFile(name.slice(0,name.lastIndexOf('.'))+'-PS5.zip',archive);
     modal('Install your mod');
     el('p','1. Unzip the PS5 download. Keep both files together and leave their names unchanged.',sheet);
     el('pre',name+'\n'+name+'.grant',sheet).className='fileNames';
     el('p','2. Stop any previous copy in Leonida Menu. Copy both files into this folder on your PS5.',sheet);
     code('Plugin folder','leonida/plugins/lua4u/',sheet);
     el('p','3. In story mode, open Plugin Loader Menu → Lua/Luau Plugins Menu → Refresh list. Select '+name+' and choose Start script.',sheet);
     el('p','The .grant file records the actions you approved for this exact script. Keep it private. Use Save project to share your source. Export again after changing the code.',sheet).className='note';
     button(sheet,'Back to editor',()=>panel.close(),'action');
    }catch(error){status.textContent=error.message;approve.disabled=false}
   },'solid','box');
   approve.disabled=true;
   checks.forEach(c=>c.onchange=()=>{approve.disabled=!checks.every(x=>x.checked)});
   button(row,'Back to editor',()=>panel.close(),'action');
   el('p','For Leonida Menu v0.7.1 in story mode. The ZIP contains the script and your personal approval file. Nothing is sent to your console.',sheet).className='note';
  }
  input.oninput=()=>{
   d.source=input.value;persist(d);caret();surface.classList.remove('painted');
   clearTimeout(pending);pending=setTimeout(refresh,110);
  };
  input.onscroll=scroll;
  for(const event of ['keyup','select','click','selectionchange'])input.addEventListener(event,caret);
  input.onkeydown=e=>{
   if(e.isComposing)return;
   if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='s'){
    e.preventDefault();persist(d);notify(saveStatus.textContent);return;
   }
   if(e.altKey||e.ctrlKey||e.metaKey||e.shiftKey)return;
   const before=input.value.slice(0,input.selectionStart);
   const prefix=before.slice(before.lastIndexOf('\n')+1);
   const indent=prefix.match(/^[ \t]*/)[0];
   if((e.key==='Tab'&&prefix.trim()==='')||(e.key==='Enter'&&indent)){
    e.preventDefault();
    const insertion=e.key==='Tab'?'    ':'\n'+indent;
    if(!document.execCommand?.('insertText',false,insertion)){
     input.setRangeText(insertion,input.selectionStart,input.selectionEnd,'end');input.oninput();
    }
   }
  };
  refresh();caret();input.focus({preventScroll:true});
 }
 function example(p){
  const m=p.manifest;
  const draft={id:StudioProject.createId(m.name),name:m.name,author:m.author,version:m.version,
   lang:m.entry.slice(5),source:p.files[m.entry],description:m.description||''};
  StudioProject.valid(draft);persist(draft);open(draft);
 }
 function importProject(parent){
  const input=el('input','',parent);input.hidden=true;input.type='file';input.accept='.zip';
  button(parent,'Open project',()=>input.click(),'chip','source');
  input.onchange=async()=>{
   const file=input.files[0];if(!file)return;
   input.value='';
   try{
    const draft=await StudioProject.readProject(file);
    if(!input.isConnected||!panel.open)return;
    const existing=drafts.get(draft.id);
    if(existing){
     modal('This project already has a draft');
     el('p','Keep your current draft of “'+existing.name+'” or open the ZIP as a separate copy.',sheet);
     const row=box(sheet,'toolrow');
     button(row,'Keep current draft',()=>open(existing));
     button(row,'Open a copy',()=>{
      draft.id=StudioProject.createId(draft.name);
      draft.name=[...draft.name].slice(0,73).join('')+' (copy)';
      persist(draft);open(draft);
     },'solid');
    }else{persist(draft);open(draft)}
   }catch{if(input.isConnected&&panel.open)el('p','Choose the original source ZIP from Save project. The PS5 ZIP is for the game.',sheet).className='bad'}
  };
 }
 function choose(){
  modal('My projects');
  const tools=box(sheet,'toolrow');button(tools,'New mod',()=>form(),'solid','plus');importProject(tools);
  resume(sheet);
 }
 tab.onclick=()=>open();
 const language=()=>((fromForm?newInfo:currentDraft)?.lang==='lua'?'Lua 5.4':'Luau');
 return {open,form,choose,example,language,inForm:()=>fromForm};
})();

