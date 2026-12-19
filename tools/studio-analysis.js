// Offline lexical analysis only. Locations use one-based lines and half-open UTF-16 columns.
const StudioAnalysis=(()=>{
  const keywords=new Set(('and break continue do else elseif end false for function goto if in local nil not or '+
    'repeat return then true until while case default switch void int float bool static struct const').split(' '));
  const top='Top level';
  const maxBytes=8*1024*1024;
  const joiner=x=>x==='.'||x===':'||x==='::';
  const numeric=/^_?0x[0-9a-f]{16}$/i;

  function lex(lines,warn){
    const tokens=[],code=[];
    const atom=/[A-Za-z_]\w*|0[xX][\da-fA-F_]+|0[bB][01_]+|\d[\d_]*(?:\.(?!\.)[\d_]*)?(?:[eE][+-]?\d+)?|::|\.\.\.?|==|~=|!=|<=|>=|->|\/\/|./uy;
    const long=/\[(=*)\[/y;
    let mode='',close='',opening=0,pseudo=false,luau=false,lua=false,skipSpace=false;
    const templates=[];
    for(let n=0;n<lines.length;n++){
      const line=n+1,s=lines[n];
      let i=0;
      function emit(kind,start){
        if(tokens.length>=650000)throw Error('Too many tokens. Choose a smaller excerpt.');
        const token={kind,text:s.slice(start,i),line,start,end:i};
        tokens.push(token);
        if(kind!=='comment'&&!templates.length)code.push(token);
      }
      while(i<s.length){
        const start=i;
        if(!mode){
          if(/\s/u.test(s[i])){i++;continue}
          const dash=s.startsWith('--',i) && !(pseudo&&s[i+2]===';');
          long.lastIndex=i+(dash?2:0);
          const open=long.exec(s);
          if(open){
            close=']'+open[1]+']';mode=dash?'comment':'string';opening=line;i=long.lastIndex;
          }else if(s.startsWith('/*',i)){
            close='*/';mode='comment';opening=line;i+=2;
          }else if(dash||(n===0&&i===0&&s.startsWith('#!'))||
              (s.startsWith('//',i)&&(pseudo||!lua||code[code.length-1]?.line!==line))){
            i=s.length;emit('comment',start);continue;
          }else if(s[i]==="'"||s[i]==='"'){
            opening=line;mode='quote';close=s[i++];
          }else if(s.charCodeAt(i)===96){
            // Interpolation expressions and nested templates stay opaque, including their braces.
            if(!templates.length)code.push({kind:'string',text:'',line,start,end:i+1});
            templates.push(0);mode='template';opening=line;luau=lua=true;i++;
          }else{
            atom.lastIndex=i;
            const value=atom.exec(s)[0];i=atom.lastIndex;
            if(templates.length){
              if(value==='{')templates[templates.length-1]++;
              if(value==='}'&&!--templates[templates.length-1])mode='template';
              emit('string',start);continue;
            }
            if(value==='local'||value==='then'||value==='end')lua=true;
            if(value==='continue'||value==='->'&&!pseudo||value==='export'&&/^\s+type\b/.test(s.slice(i,i+32))
              ||value===':'&&lua&&/^\s+\w/.test(s.slice(i,i+32)))luau=true;
            if(value==='void'||value==='::'&&/^[A-Z][A-Z_0-9]*$/.test(code[code.length-1]?.text||''))pseudo=true;
            if(value==='{'&&code[code.length-1]?.text===')'&&!lua)pseudo=true;
            const kind=keywords.has(value)?'keyword':/^[a-zA-Z_]/.test(value)?'identifier':/^\d/.test(value)?'number':'operator';
            emit(kind,start);continue;
          }
        }
        if(mode==='comment'||mode==='string'){
          const k=s.indexOf(close,i),kind=mode;
          if(k<0)i=s.length;
          else{i=k+close.length;mode=''}
          emit(kind,start);
        }else if(mode==='quote'){
          let escaped=false;
          while(i<s.length){
            if(skipSpace&&/\s/.test(s[i])){i++;continue}
            skipSpace=false;
            const c=s[i++];
            if(c===close){mode='';break}
            if(c==='\\'){
              if(i===s.length){escaped=true;break}
              skipSpace=s[i]==='z';
              i++;
            }
          }
          if(mode&&!escaped&&!skipSpace){warn(opening,'Unclosed quoted string.');mode=''}
          emit('string',start);
        }else if(mode==='template'){
          while(i<s.length){
            const c=s[i++];
            if(c==='\\'){if(i<s.length)i++;continue}
            if(c==='{'){templates[templates.length-1]=1;mode='';break}
            if(c.charCodeAt(0)===96){
              emit('string',start);templates.pop();mode='';break;
            }
          }
          if(mode==='template'||templates[templates.length-1]===1&&s[i-1]==='{')emit('string',start);
        }
      }
    }
    if(mode||templates.length)warn(opening,'Unclosed comment or string. Some calls may be hidden.');
    return {tokens,code,language:pseudo?'Pseudo':luau?'Luau':'Lua'};
  }

  function analyze(text,index){
    if(typeof text!=='string'||text.length>maxBytes||text.includes('\0')||new TextEncoder().encode(text).length>maxBytes)
      throw Error('Use a text export up to 8 MiB.');
    const lines=text.split(/\r\n?|\n/,250001);
    if(lines.length>250000)throw Error('Choose a smaller excerpt with up to 250,000 lines.');
    const warnings=[];
    function warn(line,message){
      if(warnings.length<100)warnings.push({line,message});
      else if(warnings.length===100)warnings.push({line,message:'Additional warnings omitted.'});
    }
    const {tokens,code,language}=lex(lines,warn);
    const nativeMap=index?.nativeByLabel||(typeof nativeByLabel!=='undefined'?nativeByLabel:null);
    const catalog=index?.migration||(typeof migration!=='undefined'?migration:null);
    const guides=new Map((catalog?.guides||[]).map(g=>[g.name,g.operation]));
    const framework=new Map((catalog?.framework||[]).map(g=>[g.name,g.operation]));
    const migrations=[];
    const value=i=>code[i]?.text, id=i=>code[i]?.kind==='identifier';
    const functions=[],found=new Map(),references=new Map(),topCalls=[];
    const block=[],opens=[],pairs=new Map(),headers=new Set(),endAt=new Map(),declared=new Set();
    const closing={')':'(',']':'[','}':'{'};
    let active=null,hits=0,callCount=0;
    // Pair delimiters once, so nested calls and multi-line parameter lists remain linear.
    for(let i=0;i<code.length;i++){
      const v=value(i);
      if(v==='('||v==='['||v==='{')opens.push(i);
      else if(Object.hasOwn(closing,v)){
        if(value(opens[opens.length-1])!==closing[v])warn(code[i].line,'Unmatched closing delimiter.');
        else pairs.set(opens.pop(),i);
      }
    }
    if(opens.length)warn(code[opens[0]].line,'Unclosed delimiter. Function ranges may be incomplete.');
    opens.length=0;
    function nameAt(i){
      if(!id(i))return '';
      let first=i,start=value(i);
      while(first>1&&i-first<20&&joiner(value(first-1))&&id(first-2)){
        if(start.length+value(first-2).length>256)return '';
        start=value(first-2)+value(first-1)+start;first-=2;
      }
      return start.length<=256?start:'';
    }
    function startFunction(name,line,paren,isPseudo){
      if(functions.length>=12000)throw Error('Open a smaller selection of functions.');
      if(paren>=0)headers.add(paren);
      const scope=(name||'Anonymous')+' · L'+line;
      const fn={name:name||'Anonymous',line,end:lines.length,calls:[],scope};
      const frame={previous:active,fn};
      functions.push(fn);active=fn;
      if(name)declared.add(name);
      if(isPseudo){
        const end=pairs.get(pairs.get(paren)+1);
        if(end!==undefined)endAt.set(end,frame);
        else warn(line,'Unclosed function body.');
      }else block.push(frame);
    }
    function finish(frame,line){
      if(frame?.fn){frame.fn.end=line;active=frame.previous}
    }
    function item(kind,name,token,scope){
      if(++hits>60000)throw Error('Too many calls. Open a shorter excerpt.');
      if(kind==='native'&&guides.has(name))migrations.push({name,operation:guides.get(name),line:token.line,scope});
      const key=kind+' '+name;
      let record=found.get(key);
      if(!record){record={kind,name,sites:[]};found.set(key,record)}
      record.sites.push({line:token.line,scope});
    }
    function call(i,scope){
      const raw=value(i-1),sep=value(i-2),prefix=value(i-3);
      if(!raw||(!id(i-1)&&!numeric.test(raw)))return;
      if(raw.length>128||(joiner(sep)&&prefix?.length>128)){warn(code[i-1].line,'Long identifier skipped.');return}
      if(++callCount>120000)throw Error('Too many call sites. Open a shorter excerpt.');
      if(sep==='.'&&id(i-3)&&value(i-4)==='.'&&value(i-5)==='L'&&!joiner(value(i-6))){
        item('api',prefix+'.'+raw,code[i-5],scope);return;
      }
      if(!joiner(value(i-4))&&((prefix==='N'&&sep==='.')||
          (sep==='::'&&/^[A-Z][A-Z_0-9]*$/.test(prefix||'')))){
        const token=code[i-3];
        let name=raw;
        if(numeric.test(raw)){
          name=index?.aliases?.get(raw.replace(/^_/,'').toLowerCase());
          if(!name){
            item('unresolved','Unresolved ID',token,scope);
            warn(token.line,'Numeric native ID has no confirmed match in the local index.');return;
          }
        }
        if(!/^[A-Z_][A-Za-z0-9_]*$/.test(name))return;
        const native=nativeMap?.get(name);
        if(sep==='::'&&prefix!=='NATIVE'&&native&&native.namespace!==prefix){
          item('unresolved','Namespace mismatch',token,scope);
          warn(token.line,'Native namespace does not match the catalog.');return;
        }
        if(nativeMap&&!native)warn(token.line,'Native name is absent from the catalog.');
        item('native',name,token,scope);return;
      }
      let name=nameAt(i-1);
      if(sep===':'&&prefix===')'&&value(i-4)==='('&&nameAt(i-5)==='game.player.ped')
        name='game.player.ped():'+raw;
      const operation=framework.get(name)||(!joiner(sep)&&guides.get(name));
      if(operation)migrations.push({name,operation,line:code[i-1].line,scope});
      if(name)(active?active.calls:topCalls).push({name,line:code[i-1].line});
    }
    for(let i=0;i<code.length;i++){
      const t=code[i],v=t.text,prev=value(i-1);
      if(v==='function'){
        let p=i+1;
        if(id(p)){
          p++;
          while(p-i<24&&(value(p)==='.'||value(p)===':')&&id(p+1))p+=2;
        }
        let name=p>i+1?nameAt(p-1):prev==='='?nameAt(i-2):'';
        if(prev==='='){
          // A typed local can have a function type, table or generic before the assignment.
          for(let k=i-2;k>=0&&i-k<64&&code[k].line===code[i-2].line;k--){
            if(['=',';','function'].includes(value(k)))break;
            if(value(k)==='local'&&id(k+1)&&value(k+2)===':'){name=value(k+1);break}
          }
        }
        if(value(p)==='<'){
          let depth=1;
          while(++p<code.length&&p-i<64&&depth){
            if(value(p)==='>')depth--;
            else if(value(p)==='<')depth++;
          }
        }
        if(value(p)==='('){
          const owner=opens[opens.length-1];
          if(!name&&owner!==undefined){
            const label=nameAt(owner-1);
            if(label)name=label+' callback';
          }
          startFunction(name,t.line,p,value(pairs.get(p)+1)==='{');
        }else warn(t.line,'Function header could not be recognized.');
      }
      if(id(i)){
        if(value(i+1)==='('&&!headers.has(i+1)&&value(pairs.get(i+1)+1)==='{'&&!joiner(prev)){
          startFunction(v,t.line,i+1,true);
        }
        if(v.length<=256){
          if(!references.has(v))references.set(v,[]);
          references.get(v).push({line:t.line,start:t.start,end:t.end,scope:active?.scope||top});
        }
      }
      if(v==='('){
        opens.push(i);
        if(!headers.has(i))call(i,active?.scope||top);
      }else if(v===')')opens.pop();
      else if(v==='if'&&!['=','return','(',',','['].includes(prev)&&
          !(language==='Pseudo'&&value(i+1)==='('&&value(pairs.get(i+1)+1)!=='then')){
        block.push({kind:'if'});
      }else if((v==='do'&&value(i+1)!=='{')||v==='repeat')block.push({kind:v});
      else if(v==='end'||v==='until'){
        if(block.length)finish(block.pop(),t.line);
        else warn(t.line,'Unmatched block terminator.');
      }else if(endAt.has(i))finish(endAt.get(i),t.line);
    }
    for(const frame of block)if(frame.fn)warn(frame.fn.line,'Function has no closing end.');
    // A name match is a possible call edge, never proof of a runtime binding.
    const local=call=>declared.has(call.name);
    for(const fn of functions)fn.calls=fn.calls.filter(local);
    return {functions,items:[...found.values()],lines:lines.length,hits,tokens,references,
      topCalls:topCalls.filter(local),warnings,language,migrations};
  }
  return {analyze};
})();
