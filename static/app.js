const $ = s => document.querySelector(s);
const q = $('#question'), result = $('#result'), scope = $('select');
const suggestions=[["PS2 · Hangman","How many guesses do players start with in Hangman?"],["PS1 · House Hunting","What percentage of the house price is the down payment in PS1?"],["PS5 · RSS Feed Filter","What is the trigger configuration filename in PS5?"],["Outside the course","Who won the 2011 Cricket World Cup?"]];
function add(parent,tag,text,cls=''){
  const e=document.createElement(tag);
  e.textContent=text; e.className=cls; parent.append(e); return e;
}
function link(parent,source,page){
 const a=add(parent,'a',source+(page?' · page '+page+' ↗':''));
 a.href='/source/'+encodeURIComponent(source)+(page?'#page='+page:'');
 a.target='_blank';a.rel='noopener';return a;
}
async function load(){
 const response=await fetch('/library');
 if(!response.ok)throw new Error();
 const data=await response.json();
 $('#state').textContent='Local library'; $('#state').className='ready';
 const total=Object.values(data.pages).reduce((a,b)=>a+b,0);
 $('#summary').textContent=total+' pages · '+data.chunks+' passages';
 data.files.forEach(name=>{
  const [code,title]=name.replace('.pdf','').split(' - ');
  const a=link($('nav'),name);a.replaceChildren();
  add(a,'span',code,'file');
  const group=add(a,'span',''); add(group,'b',title);add(group,'small',data.pages[name]+' pages · PDF');
  add(a,'span','↗','out').setAttribute('aria-hidden','true');
  a.setAttribute('aria-label','Open '+title+' PDF in a new tab');
  add(scope,'option',code+' · '+title).value=name;
 });
}
load().catch(()=>$('#state').textContent='Server offline');
for(const [label,question] of suggestions){
 const button=add($('.examples'),'button','');
 add(button,'span',label,'tag');button.append(question);
 button.onclick=()=>{if(!$('#ask').disabled){scope.value='';q.value=question;$('form').requestSubmit()}};
}
q.onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();if(!$('#ask').disabled)$('form').requestSubmit()}};
function render(data){
 const box=add(result,'section','','response');
 const row=add(box,'div','','answer-top');
 add(row,'h2',data.claims.length?'Answer':'No supporting evidence');
 add(row,'span',data.model+' · '+(data.cached?'cached':data.seconds+' s'),'note');
 if(!data.claims.length)add(box,'p',data.answer);
 for(const c of data.claims){
  add(box,'p',c.text);
  const ref=add(box,'div','','citation');
  link(ref,c.source,c.page);add(ref,'blockquote',c.quote);
 }
 const details=add(box,'details','');add(details,'summary','Inspect '+data.passages.length+' retrieved passages');
 data.passages.forEach(c=>{link(details,c.source,c.page);add(details,'p',c.content)});
 const clear=add(result,'button','Clear answer');clear.id='clear';
 clear.onclick=()=>{result.replaceChildren();q.value='';q.focus()};
}
$('form').onsubmit=async e=>{
 e.preventDefault();if($('#ask').disabled)return;
 if(q.value.trim().length<2){result.textContent='Enter at least two characters.';q.focus();return}
 $('#ask').disabled=true;q.readOnly=true;scope.disabled=true;
 result.setAttribute('aria-busy','true');result.className='busy';
 result.textContent='Checking the passages with Qwen on this laptop…';
 try {
 const r=await fetch('/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question:q.value,source:scope.value||null})});
 const data=await r.json();if(!r.ok)throw new Error(typeof data.detail==='string'?data.detail:'Check your question and try again.');
 result.replaceChildren();render(data);
 }catch(err){result.textContent=err.message+' If the app is offline, restart it.'}
 finally{result.className='';result.setAttribute('aria-busy','false');$('#ask').disabled=false;q.readOnly=false;scope.disabled=false;result.scrollIntoView({block:'nearest'})}
};
