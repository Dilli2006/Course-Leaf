const $ = s => document.querySelector(s);
const q = $('#question'), result = $('#result'), scope = $('select');
const suggestions=[["PS2 · Hangman","How many guesses do players start with in Hangman?"],["PS1 · House Hunting","What percentage of the house price is the down payment in PS1?"],["PS5 · RSS Feed Filter","What is the trigger configuration filename in PS5?"],["Outside the course","What is the Wi-Fi password for the student lounge?"]];
const turns=[];
let follow=null, busy=false, pageRequest=0;
function add(parent,tag,text,cls=''){
  const e=document.createElement(tag);
  e.textContent=text; e.className=cls; parent.append(e); return e;
}
function action(parent,text,handler,cls='plain'){
  const btn=add(parent,'button',text,cls);btn.type='button';btn.onclick=handler;return btn;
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
  const [code,...rest]=name.replace(/\.[^.]+$/,'').split(' - ');
  const title=rest.join(' - ')||code;
  const a=link($('nav'),name);a.replaceChildren();
  add(a,'span',rest.length?code:'File','file');
  const group=add(a,'span',''); add(group,'b',title);add(group,'small',data.pages[name]+' pages · '+name.split('.').pop().toUpperCase());
  add(a,'span','↗','out').setAttribute('aria-hidden','true');
  a.setAttribute('aria-label','Open '+title+' in a new tab');
  add(scope,'option',rest.length?code+' · '+title:title).value=name;
 });
}
load().catch(()=>$('#state').textContent='Server offline');
function clearContext(){
 follow=null;$('#context').hidden=true;$('#context').replaceChildren();q.placeholder='Ask about a problem set…';
}
function continueFrom(turn,c){
 if(busy)return;
 clearContext();follow=turn.input.question;scope.value=c.source;
 const label=$('#context'); label.hidden=false;
 add(label,'span','Following up on “'+follow+'”');
 action(label,'Cancel',()=>{clearContext();scope.value='';q.focus()});
 q.placeholder='Ask a follow-up about this problem set…';q.focus();
}
scope.onchange=clearContext;
for(const [label,question] of suggestions){
 const button=add($('.examples'),'button','');
 add(button,'span',label,'tag');button.append(question);
 button.onclick=()=>{if(!busy){scope.value='';clearContext();q.value=question;$('form').requestSubmit()}};
}
q.onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();if(!busy)$('form').requestSubmit()}};
const modal=$('dialog'), body=$('#panel');
function panel(title){
 pageRequest++;body.replaceChildren();$('#panel-title').textContent=title;
 if(!modal.open)modal.showModal();
 modal.scrollTop=0;
}
$('#close').onclick=()=>modal.close();
modal.onclose=()=>{pageRequest++};
async function preview(c){
 panel('Source context');
 const ticket=pageRequest;
 link(body,c.source,c.page);
 const page=add(body,'p','Loading page…','page-text');
 try{
  const r=await fetch('/page?'+new URLSearchParams({source:c.source,number:c.page}));
  if(!r.ok)throw new Error();
  const {text}=await r.json();if(ticket!==pageRequest)return;
  const target=c.quote||c.content;
  const at=text.indexOf(target,Math.max(0,c.start_index||0));
  if(at<0){page.textContent=text;return}
  page.textContent=text.slice(0,at);const mark=add(page,'mark',target);
  page.append(text.slice(at+target.length));
  requestAnimationFrame(()=>mark.scrollIntoView({block:'center'}));
 }catch{page.textContent='Could not load this page. Use the PDF link above.'}
}
function passage(parent,c,i){
 const wrap=add(parent,'div','','passage');
 const title='Rank '+(i+1)+' · '+c.source+(c.page?' · p. '+c.page:'');
 if(c.page)action(wrap,title,()=>preview(c));else link(wrap,c.source,c.page);
 add(wrap,'p',c.content);
}
async function request(endpoint,input){
 const response=await fetch(endpoint,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(input)});
 const data=await response.json();
 if(!response.ok)throw new Error(typeof data.detail==='string'?data.detail:'Check your question and try again.');
 return data;
}
async function compare(input){
 panel('Compare retrieval');
 const ticket=pageRequest;
 add(body,'p',input.question,'lab-question');
 const wait=add(body,'p','Searching three FAISS indexes. The first comparison can take a minute…','busy');
 try{
  const data=await request('/compare',input);if(ticket!==pageRequest)return;
  wait.remove();
  add(body,'p','The same question, source filter and BGE model run against each index. Expand a row to review the top matches. No answer is generated here.','explain');
  for(const run of data.runs){
    const row=add(body,'details','','trial');
    const head=add(row,'summary',run.size+' characters · '+run.overlap+' overlap');
    add(head,'span',run.count+' chunks','count');
    const top=run.passages[0];
    if(top)add(head,'small','Best match   '+top.source+(top.page?' · p. '+top.page:''));
    run.passages.forEach((c,i)=>passage(row,c,i));
  }
  body.querySelector('details').open=true;
 }catch{wait.className='';wait.textContent='Comparison unavailable. Check the local server and retry.'}
}
function render(turn){
 const {data,input}=turn;
 const group=add(result,'section','','turn');
 add(group,'div',input.question,'query');
 const box=add(group,'section','','response');
 const row=add(box,'div','','answer-top');
 add(row,'h2',data.claims.length?'Answer':'No supporting evidence');
 add(row,'span',data.model+' · '+(data.cached?'cached':data.seconds+' s'),'note');
 if(!data.claims.length){add(box,'p',data.answer);add(box,'div','Try a question about the rules in one of the four assignments.','explain')}
 for(const c of data.claims){
  add(box,'p',c.text);
  const ref=add(box,'div','','citation');
  link(ref,c.source,c.page);add(ref,'blockquote',c.quote);
  if(c.page)action(ref,'See highlighted passage',()=>preview(c));
 }
 const details=add(box,'details','');add(details,'summary','Inspect '+data.passages.length+' retrieved passages');
 data.passages.forEach((c,i)=>passage(details,c,i));
 const tools=add(box,'div','','tools');
 if(data.claims.length)action(tools,'Ask a follow-up',()=>continueFrom(turn,data.claims[0]),'follow');
 action(tools,'Compare retrieval',()=>compare(input));
 const copy=action(tools,'Copy answer',async()=>{
  try{await navigator.clipboard.writeText(transcript(turn));copy.textContent='Copied'}
  catch{copy.textContent='Use Export instead'}
  setTimeout(()=>copy.textContent='Copy answer',2000)
 });
 return group;
}
function transcript({data,input}){
 return ['Question: '+input.question,input.previous?'Previous question: '+input.previous:'','Answer: '+data.answer,
 ...data.claims.map(c=>c.source+(c.page?' · p. '+c.page:'')+'\n“'+c.quote+'”'),data.model].filter(Boolean).join('\n\n')
}
$('#export').onclick=()=>{
 const text='Courseleaf · MIT OCW 6.0001 · Fall 2016\n'+$('.official').href+'\n\n'+turns.map(transcript).join('\n\n---\n\n');
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([text],{type:'text/plain;charset=utf-8'}));a.download='courseleaf-notes.txt';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
}
function active(on){
 document.querySelector('main').classList.toggle('active',on);
 $('#samples').hidden=on;$('#new').hidden=!on;$('#export').hidden=!on;
}
$('#new').onclick=()=>{
 turns.length=0;result.replaceChildren();clearContext();$('#status').textContent='';q.value='';scope.value='';active(false);q.focus()
};
const inputs=()=>({question:q.value.trim(),source:scope.value||null,previous:follow});
$('#lab').onclick=()=>{if(q.value.trim().length<2){q.value='When was PS5 due?';scope.value='';clearContext()}compare(inputs())};
$('form').onsubmit=async e=>{
 e.preventDefault();if(busy)return;
 const input=inputs(),status=$('#status');
 if(input.question.length<2){status.textContent='Enter at least two characters.';q.focus();return}
 busy=true;$('#ask').disabled=true;$('#new').disabled=true;$('#lab').disabled=true;q.readOnly=true;scope.disabled=true;
 status.className='busy';status.textContent='Searching the handouts and checking the answer locally…';
 status.scrollIntoView({block:'nearest'});
 try{
 const data=await request('/ask',input);
 const turn={data,input};turns.push(turn);const group=render(turn);
 active(true);q.value='';clearContext();status.textContent='';
 group.scrollIntoView({block:'start'});
 }catch(err){status.textContent=err.message+' Check the local service and try again.'}
 finally{status.className='';busy=false;$('#ask').disabled=false;$('#new').disabled=false;$('#lab').disabled=false;q.readOnly=false;scope.disabled=false}
};
active(false);
