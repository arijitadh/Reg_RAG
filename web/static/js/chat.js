// chat.js
const $ = id => document.getElementById(id);
const form = $("chatForm"), input = $("question"), send = $("send");
let busy = false;

function esc(v){return String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
function addMessage(role,text,data={}){
  $("welcome").style.display="none";
  const row=document.createElement("article"); row.className=`message ${role}`;
  row.innerHTML=`<div class="avatar">${role==="user"?"YOU":"R"}</div><div class="body"><div class="role">${role==="user"?"YOU":"REG_RAG ASSISTANT"}</div><div class="text">${esc(text)}</div><div class="extras"></div></div>`;
  const extra=row.querySelector(".extras");
  if(data.citations?.length){const list=document.createElement("div");list.className="sources";data.citations.forEach(c=>{const b=document.createElement("button");b.className="source";b.textContent=`${c.evidence_id||"Source"} · ${c.article_title||c.article_number||c.clause_number||"Provision"}`;b.onclick=()=>showEvidence(data.evidence);list.appendChild(b)});extra.appendChild(list);}
  if(data.warnings?.length){const w=document.createElement("div");w.className="warning";w.textContent=data.warnings.join(" · ");extra.appendChild(w);}
  if(data.stats){const s=document.createElement("div");s.className="stats";s.textContent=`Retrieved ${data.stats.retrieved_candidates??0} · Reranked ${data.stats.reranked_candidates??0} · Selected evidence ${data.stats.selected_evidence??0}`;extra.appendChild(s);}
  $("messages").appendChild(row);row.scrollIntoView({behavior:"smooth",block:"end"});return row;
}
function showEvidence(items){
  const box=$("evidenceBody");box.innerHTML="";
  if(!items?.length){box.textContent="The API returned no evidence details.";return;}
  items.forEach(x=>{const card=document.createElement("div");card.className="evcard";card.innerHTML=`<header><div class="evid">${esc(x.evidence_id||"Evidence")}</div><div class="evtitle">${esc(x.article_title||x.source_filename||x.document_id||"Regulatory source")}</div><div class="evmeta">${esc(x.source_filename||x.document_id||"")}${x.clause_number?" · Clause "+esc(x.clause_number):""}${x.page_start?" · Page "+esc(x.page_start):""}</div></header><div class="evtext">${x.content?esc(x.content):"Citation metadata returned; full passage text is not currently exposed by the API."}</div>`;box.appendChild(card);});
  $("evidence").classList.add("open");
}
async function health(){try{const r=await fetch("/health");if(!r.ok)throw Error();$("apiStatus").textContent="● API online";$("apiStatus").className="pill ok";}catch{$("apiStatus").textContent="● API unavailable";$("apiStatus").className="pill bad";}}
async function ask(q){
  q=q.trim();if(!q||busy)return;addMessage("user",q);input.value="";input.style.height="auto";busy=true;send.disabled=true;
  const wait=document.createElement("article");wait.className="message";wait.innerHTML='<div class="avatar">R</div><div class="body"><div class="role">REG_RAG ASSISTANT</div><div class="typing">Retrieving evidence and generating response…</div></div>';$("messages").appendChild(wait);wait.scrollIntoView({behavior:"smooth"});
  try{const payload={question:q};if($("documentSelect").value)payload.document_id=$("documentSelect").value;
    const r=await fetch("/chat",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});const d=await r.json();if(!r.ok)throw Error(d.detail||`HTTP ${r.status}`);
    wait.remove();const evidence=[...(d.supporting_evidence||[]),...(d.citations||[])];addMessage("assistant",d.answer||"No answer returned.",{citations:d.citations||[],evidence,warnings:d.warnings||[],stats:d.retrieval_stats});showEvidence(evidence);
  }catch(e){wait.remove();const row=addMessage("assistant","The request could not be completed.");const err=document.createElement("div");err.className="err";err.textContent=e.message;row.querySelector(".extras").appendChild(err);}
  finally{busy=false;send.disabled=false;input.focus();}
}
form.addEventListener("submit",e=>{e.preventDefault();ask(input.value);});
input.addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();form.requestSubmit();}});
input.addEventListener("input",()=>{input.style.height="auto";input.style.height=Math.min(input.scrollHeight,130)+"px";});
document.querySelectorAll("[data-q]").forEach(b=>b.addEventListener("click",()=>ask(b.dataset.q)));
$("newChat").onclick=()=>{$("messages").innerHTML="";$("welcome").style.display="block";$("evidenceBody").textContent="Source references and available evidence will appear here after a response.";input.value="";$("evidence").classList.remove("open");input.focus();};
$("closeEvidence").onclick=()=>$("evidence").classList.remove("open");
health();
