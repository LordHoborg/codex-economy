"""Static local UI. All untrusted content is rendered as text, never HTML."""
HTML = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Economy Studio</title><style>
:root{color-scheme:light dark;--border:#8885;--accent:#27846f}*{box-sizing:border-box}
body{margin:0;font:15px system-ui,sans-serif;line-height:1.55;background:Canvas;color:CanvasText}
header{padding:16px 24px;border-bottom:1px solid var(--border);display:flex;align-items:center;gap:12px;flex-wrap:wrap}
h1{font-size:20px;margin:0}h2{font-size:16px;margin:0 0 8px}p{margin:6px 0}
small,.muted{opacity:.75;font-size:13px}main{display:grid;grid-template-columns:310px minmax(0,1fr);min-height:calc(100vh - 70px)}
aside{padding:18px;border-right:1px solid var(--border)}section{padding:18px;min-width:0}
label{display:block;font-size:13px;margin:7px 0 3px}input,textarea,select,button{font:inherit;border:1px solid var(--border);border-radius:7px;padding:8px;background:Canvas;color:CanvasText}
input:not([type=checkbox]),textarea,select{width:100%}textarea{resize:vertical;min-height:65px}button{cursor:pointer}button:disabled{opacity:.4;cursor:default}
.primary{background:var(--accent);color:white;border-color:transparent}.row{display:flex;gap:7px;align-items:center;flex-wrap:wrap}
.row>*{flex:1;min-width:0}.row button{flex:0 0 auto}details{border-top:1px solid var(--border);padding:11px 0;margin-top:8px}summary{cursor:pointer;font-weight:600}
#transcript{max-height:53vh;min-height:180px;overflow:auto;padding-right:6px}
.message{border:1px solid var(--border);padding:12px;margin:8px 0;border-radius:10px;overflow-wrap:anywhere;white-space:pre-wrap;unicode-bidi:plaintext}
.message.user{background:#27846f12}.message .meta{font-size:12px;opacity:.72;font-weight:600;white-space:normal;margin-bottom:5px}
#status{padding:8px 12px;border:1px solid var(--border);border-radius:7px;white-space:pre-wrap;overflow-wrap:anywhere}
pre{white-space:pre-wrap;overflow-wrap:anywhere;border:1px solid var(--border);border-radius:8px;padding:10px;max-height:40vh;overflow:auto}
#suggestions{max-height:180px;overflow:auto}#suggestions label{display:flex;gap:6px;align-items:center;overflow-wrap:anywhere}
@media(max-width:800px){main{grid-template-columns:1fr}aside{border-right:0;border-bottom:1px solid var(--border)}#transcript{max-height:45vh}}
</style></head>
<body><header><h1>Economy Studio</h1><span class="muted">0.4 preview · Local workspace · Free-first</span><span id="budget" class="muted"></span></header>
<main><aside>
<h2>Conversations</h2><label for="conversation">Choose source / account / conversation</label><select id="conversation"></select>
<div class="row"><button id="new">New</button><button id="refresh">Refresh</button><button id="remove">Delete local</button></div>
<details open><summary>Import existing conversations</summary>
<label>Account label (your own name, not a login)</label><input id="account" value="Local" maxlength="80">
<label>Optional local sessions directory</label><input id="scanPath" placeholder="Leave empty for default locations">
<div class="row"><button id="scanCodex">Codex files</button><button id="scanClaude">Claude Code files</button></div>
<label>Search native Codex history (optional)</label><input id="nativeSearch" maxlength="200" placeholder="Project or conversation title"><label><input type="checkbox" id="archived"> Archived threads</label><div class="row"><button id="officialList">List via official Codex CLI</button><button id="nativeMore" disabled>Load more</button></div>
<select id="nativeList" aria-label="Official Codex threads"></select><button id="officialImport">Import selected thread</button>
<p class="muted">Imports are read-only snapshots, grouped by source and your account label.</p>
<label>Web-chat or generic export format</label><select id="exportSource"><option>Claude</option><option>ChatGPT</option><option>Other</option></select>
<label>Extracted JSON file path on this computer</label><input id="exportPath" placeholder="/path/to/conversations.json">
<button id="importExport">Import JSON</button></details>
<details><summary>Providers and keys</summary><p class="muted">Connect independent sources once. Direct providers are preferred; OpenRouter defaults to fallback. Free catalogs are not proof of free inference elsewhere.</p><pre id="providers">No provider check yet.</pre><button id="providerRefresh">Check providers</button><button id="publicCatalog">Discover free model listings</button><pre id="catalogView" hidden></pre><div id="directory"></div>
<label>Provider</label><input id="provider" value="openrouter" list="providerNames"><datalist id="providerNames"><option value="openrouter"><option value="groq"><option value="nvidia"><option value="cloudflare"><option value="local"><option value="codex"><option value="anthropic"></datalist>
<label>Independent API key (optional if already configured)</label><input id="key" type="password" autocomplete="off"><label><input type="checkbox" id="rememberKey"> Remember in supported OS credential vault (optional)</label><p class="muted" id="vaultInfo"></p><button id="connectKey">Connect key only</button><button id="forgetKey">Remove local key</button><button id="authorizeOR">Authorize OpenRouter in browser</button><a id="authLink" hidden target="_blank" rel="noopener noreferrer">Open official authorization page</a><label>OpenRouter one-time authorization code (only for browser authorization)</label><input id="authCode" type="password" autocomplete="off"><button id="exchangeOR">Connect authorized account</button>
<label>OpenRouter inference policy</label><select id="access"><option value="fallback">Fallback only (default)</option><option value="discovery">Discovery only · never generate</option><option value="full">Full access</option></select><label>Cloudflare account ID (only for Cloudflare)</label><input id="cfAccount" placeholder="32-character account ID"><label>Model IDs, comma separated (if required)</label><input id="models" placeholder="Leave empty for OpenRouter or automatic direct discovery"><button id="directCatalog">Fetch direct provider model IDs</button><select id="availableModels" aria-label="Direct provider model IDs"></select><button id="addModel">Approve selected model</button>
<label>Custom HTTPS API base URL</label><input id="url">
<label>Custom key environment variable</label><input id="keyEnv">
<label><input type="checkbox" id="freeAccount"> I verified this direct provider account cannot incur charges</label>
<label><input type="checkbox" id="auto"> Discover Groq / Cloudflare chat models automatically on a verified free-only account</label>
<label><input type="checkbox" id="private"> I trust this provider with private data</label>
<button id="setup">Save provider</button>
<p class="muted">No account password, browser cookie, or Google login. Keys stay in memory unless you opt into a supported OS vault. Existing environment keys are detected. Direct providers may require their own one-time signup; no credit purchase is required by Studio.</p></details>
<details><summary>Quota and premium permission</summary><button id="quota">Read saved quota</button><button id="liveQuota">Read official Codex quota</button>
<label>Weekly remaining %</label><input id="weekly" type="number" min="0" max="100">
<label>Five-hour remaining %</label><input id="fiveHour" type="number" min="0" max="100">
<label>Days until weekly reset</label><input id="days" type="number" step=".1" min=".01" max="7">
<button id="manualQuota">Save manual reading</button>
<pre id="quotaView">Not checked.</pre>
<label>Premium invocations allowed in this Studio process (0–5)</label><input id="calls" type="number" value="0" min="0" max="5">
<button id="grant">Authorize allowance</button><p class="muted">Call count is not a dollar cap. Configure provider spending limits separately. Free mode never uses premium calls.</p></details>
</aside><section>
<h2 id="title">Choose or create a conversation</h2><p id="origin" class="muted"></p><div id="status" role="status">Ready. Import a previous conversation or create a new one.</div>
<details><summary>Project workspace and memory</summary>
<label>Existing project directory on this computer</label><input id="root" placeholder="/path/to/your/existing/project">
<label>Persistent project notes / handoff (up to 6000 characters)</label><textarea id="notes" maxlength="6000"></textarea>
<div class="row"><button id="saveWorkspace">Save workspace</button><button id="native">Open original in native CLI</button><button id="refreshNative">Sync from original</button></div>
<p id="nativeInfo" class="muted"></p><textarea id="handoff" hidden aria-label="Local handoff to original session" rows="5"></textarea><button id="copyHandoff" hidden>Copy handoff</button><button id="queueHandoff" hidden>Queue reviewed handoff in original Codex</button></details>
<div id="transcript" aria-live="polite"></div><pre id="livePreview" hidden></pre><label><input id="stream" type="checkbox" checked> Stream live preview for compatible APIs (uncheck if a provider does not support streaming)</label>
<div class="row"><div><label><input id="autoQuota" type="checkbox"> Refresh stale Codex quota via official CLI when premium routing is enabled</label><label>Conversation context</label><select id="contextMode"><option value="compact">Compact · 8k characters</option><option value="balanced" selected>Balanced · 24k characters</option><option value="extended">Extended · up to 100k characters</option></select><button id="contextPreview">Check context size</button><p id="contextStats" class="muted"></p><label>Routing mode</label><select id="mode"><option value="free">Free only</option><option value="smart">Smart (free-first)</option><option value="quality">Quality</option></select></div>
<div><label><input id="public" type="checkbox"> I approve sending the selected history, task, notes and files as public/synthetic data</label></div></div>
<label for="task">Message or coding task</label><textarea id="task" maxlength="12000" rows="4" placeholder="Continue the previous work..."></textarea>
<div class="row"><button class="primary" id="send">Send message</button><button id="suggest">Suggest project files</button></div>
<details id="editPanel"><summary>Propose edits to existing project files</summary>
<p class="muted">Select up to 5 small text files. Nothing is changed until you review and approve.</p>
<div id="suggestions"></div><label>Selected relative paths (one per line)</label><textarea id="files" rows="3"></textarea>
<label>New file paths (also include in selected paths)</label><textarea id="newFiles" rows="2"></textarea>
<label>Optional trusted Python test paths (one per line; requires existing Docker image)</label><textarea id="tests" rows="2"></textarea>
<button id="plan">Generate edit plan</button>
<label>Saved edit plans for this conversation</label><select id="savedPlans"></select><button id="reopenPlan">Reopen selected plan</button><pre id="diff" hidden></pre><button id="apply" hidden>Apply reviewed changes</button></details>
</section></main>
<script>
"use strict";
const $=id=>document.getElementById(id);
const token=location.hash.slice(1);
let selected="", plan="", busy=false, nativeCursor=null, nativeQuery=null;
function status(text){$("status").textContent=text;}
function lines(id){return $(id).value.split(/\r?\n/).map(x=>x.trim()).filter(Boolean);}
async function api(action,data={}){
 const response=await fetch("/api",{method:"POST",headers:{"Content-Type":"application/json","X-Economy-Token":token},body:JSON.stringify({action,...data}),cache:"no-store"});
 const value=await response.json();if(!response.ok)throw Error(value.error||"Request failed");return value;
}
function setBudget(n){$("budget").textContent="Premium invocations remaining: "+n;}
async function refresh(preferred=selected){
 const result=await api("list");setBudget(result.premium);
 const select=$("conversation");select.replaceChildren();
 const placeholder=document.createElement("option");placeholder.value="";placeholder.textContent="Select a conversation";select.append(placeholder);
 const groups=new Map();
 for(const chat of result.chats){
  const key=chat.source+" / "+chat.account;
  if(!groups.has(key)){const group=document.createElement("optgroup");group.label=key;groups.set(key,group);select.append(group);}
  const opt=document.createElement("option");opt.value=chat.id;opt.textContent=chat.title;groups.get(key).append(opt);
 }
 select.value=preferred;selected=select.value;
 if(selected)await load(selected,false);else clearChat();
}
function clearChat(){
 selected="";plan="";$("title").textContent="Choose or create a conversation";$("origin").textContent="";
 $("root").value="";$("notes").value="";$("transcript").replaceChildren();$("public").checked=false;
 $("diff").hidden=true;$("apply").hidden=true;$("nativeInfo").textContent="";$("handoff").hidden=true;$("copyHandoff").hidden=true;$("queueHandoff").hidden=true;$("savedPlans").replaceChildren();
}
function showMessage(m,source){
 const div=document.createElement("div");div.className="message "+(m.role==="user"?"user":"assistant");
 const meta=document.createElement("div");meta.className="meta";meta.textContent=(m.role==="user"?"You":"Assistant")+" · "+source+(m.model?" · "+m.model:"");
 const content=document.createElement("div");content.textContent=m.text;div.append(meta,content);$("transcript").append(div);
}
async function load(id,reset=true){
 const c=await api("get",{id});selected=id;
 $("title").textContent=c.title;$("origin").textContent=c.source+" / "+c.account+(c.partial?" · Partial import":"")+" · New messages stay in Studio";
 $("root").value=c.root;$("notes").value=c.notes;
 if(reset){$("public").checked=false;$("task").value="";$("files").value="";$("newFiles").value="";$("tests").value="";$("suggestions").replaceChildren();$("nativeInfo").textContent="";$("handoff").hidden=true;$("copyHandoff").hidden=true;plan="";$("diff").hidden=true;$("apply").hidden=true;}
 $("transcript").replaceChildren();for(const m of c.imported)showMessage(m,"Imported "+c.source);for(const m of c.messages)showMessage(m,"Studio");
 $("transcript").scrollTop=$("transcript").scrollHeight;
 const plans=await api("plans",{id});$("savedPlans").replaceChildren();for(const p of plans.plans){const opt=document.createElement("option");opt.value=p.id;opt.textContent=(p.applied?"Applied · ":"Pending · ")+p.files.join(", ");$("savedPlans").append(opt);}
}
function current(){if(!selected)throw Error("Choose a conversation first.");return selected;}
function route(){return {id:current(),mode:$("mode").value,public:$("public").checked,live_quota:$("autoQuota").checked,context_mode:$("contextMode").value};}
function bind(id,fn){
 $(id).addEventListener("click",async()=>{
  if(busy)return;busy=true;const buttons=Array.from(document.querySelectorAll("button"));buttons.forEach(b=>b.disabled=true);
  try{status("Working…");await fn();}catch(e){status(e.message||"Operation failed");}
  finally{busy=false;buttons.forEach(b=>b.disabled=false);$("nativeMore").disabled=!nativeCursor;}
 });
}
$("conversation").addEventListener("change",async()=>{if(busy){$("conversation").value=selected;return;}try{if($("conversation").value)await load($("conversation").value);else clearChat();status("Ready.");}catch(e){status(e.message);}});
bind("new",async()=>{const title=prompt("Conversation title","New conversation");if(title===null){status("Cancelled.");return;}const r=await api("new",{title});await refresh(r.id);await load(r.id);status("New conversation ready.");});
bind("refresh",async()=>{await refresh();status("Conversation list refreshed.");});
bind("remove",async()=>{const id=current();if(!confirm("Delete only this local Studio copy and its new messages? Original provider history is untouched.")){status("Cancelled.");return;}await api("delete",{id,confirm:true});await refresh("");status("Local copy deleted.");});
async function scan(source){const r=await api("scan",{source,account:$("account").value,directory:$("scanPath").value});await refresh();status("Imported/refreshed "+r.imported+" sessions; skipped "+r.skipped+". Latest "+r.limit+" files maximum per source.");}
bind("scanCodex",()=>scan("Codex"));bind("scanClaude",()=>scan("Claude Code"));
async function nativePage(more){
 if(!more){nativeCursor=null;nativeQuery={search:$("nativeSearch").value.trim(),archived:$("archived").checked};$("nativeList").replaceChildren();}
 if(more&&!nativeCursor)return;
 const r=await api("codex-list",{...nativeQuery,cursor:more?nativeCursor:null});
 const known=new Set(Array.from($("nativeList").options).map(o=>o.value));
 for(const t of r.threads){if(known.has(t.id))continue;const o=document.createElement("option");o.value=t.id;o.textContent=t.title;$("nativeList").append(o);known.add(t.id);}
 nativeCursor=r.next_cursor||null;
 status("Loaded "+$("nativeList").options.length+" local threads"+(nativeCursor?". More available.":". No further page reported.")+" Verify the account label before importing.");
}
bind("officialList",()=>nativePage(false));bind("nativeMore",()=>nativePage(true));
bind("officialImport",async()=>{if(!$("nativeList").value)throw Error("Select an official thread.");const r=await api("codex-import",{native_id:$("nativeList").value,account:$("account").value});await refresh(r.id);await load(r.id);status("Official thread imported as a local copy.");});
bind("importExport",async()=>{const r=await api("import",{source:$("exportSource").value,path:$("exportPath").value,account:$("account").value});await refresh();status("Imported/refreshed "+r.imported+" conversations.");});
bind("contextPreview",async()=>{const r=await api("context-preview",{id:current(),task:$("task").value,context_mode:$("contextMode").value});$("contextStats").textContent=r.characters+" characters / "+r.budget+" budget · "+r.selected_messages+" of "+r.history_messages+" history messages selected. Character counts are not token counts.";status("Context preview calculated locally.");});
bind("refreshNative",async()=>{const id=current();const r=await api("refresh-native",{id});await load(id,false);status("Original refreshed: "+r.imported+" source messages; retained "+r.studio_turns+" Studio turns.");});
bind("saveWorkspace",async()=>{await api("update",{id:current(),root:$("root").value,notes:$("notes").value});await refresh();status("Workspace and notes saved.");});
bind("native",async()=>{const r=await api("native",{id:current()});$("nativeInfo").textContent="Run in a terminal: "+r.command+" (portable ZIP: "+r.portable_command+") — original workspace: "+r.root+". Uses native provider quota. Studio turns are not automatically written to original history.";$("handoff").value=r.handoff;$("handoff").hidden=false;$("copyHandoff").hidden=false;$("queueHandoff").hidden=!r.command||!$("origin").textContent.startsWith("Codex /");status("Native resume command and local handoff ready. Review before sharing.");});
bind("queueHandoff",async()=>{if(!confirm("Queue the reviewed handoff as a real message in the original Codex session? This may consume its quota and trigger native work under existing permissions. The message may remain queued. Continue?")){status("Cancelled.");return;}try{const r=await api("queue-handoff",{id:current(),message:$("handoff").value,confirm:true});status(r.note);}finally{const r=await api("list");setBudget(r.premium);}});
bind("copyHandoff",async()=>{if(navigator.clipboard){await navigator.clipboard.writeText($("handoff").value);status("Handoff copied. Paste it into the original native session yourself.");}else{$("handoff").select();status("Select and copy the handoff manually.");}});
async function providers(){
 const r=await api("providers");
 $("providers").textContent=r.providers.map(p=>p.name+" · "+p.billing+" · "+p.access+" · "+(p.ready?"configured":p.access==="discovery"?"catalog only":"not ready")).join("\n")||"No configured providers";
 const d=await api("provider-directory");
 $("vaultInfo").textContent=d.vault_available?"OS credential vault available.":"Optional OS vault unavailable. Use environment variables or install keyring separately.";
 $("rememberKey").disabled=!d.vault_available;if(!d.vault_available)$("rememberKey").checked=false;
 $("directory").replaceChildren();
 for(const p of d.providers){
  const row=document.createElement("p");row.className="muted";
  const choose=document.createElement("button");choose.textContent=p.name;choose.onclick=()=>{$("provider").value=p.name;$("key").value="";$("models").value="";$("private").checked=false;$("freeAccount").checked=false;$("auto").checked=false;$("access").value=p.name==="openrouter"?p.access:"fallback";};
  const link=document.createElement("a");link.href=p.keys_url;link.target="_blank";link.rel="noopener noreferrer";link.textContent=" Official setup";
  const docs=document.createElement("a");docs.href=p.docs_url;docs.target="_blank";docs.rel="noopener noreferrer";docs.textContent=" · terms/docs";
  row.append(choose,document.createTextNode(p.credential_detected?" · key detected":" · no key detected"),link,docs);$("directory").append(row);
 }
}
bind("providerRefresh",async()=>{await providers();status("Provider configuration checked.");});
bind("publicCatalog",async()=>{const r=await api("public-catalog");$("catalogView").hidden=false;$("catalogView").textContent=r.note+"\n"+r.authentication+"\n"+r.models.map(m=>m.id).join("\n");status("Found "+r.models.length+" listed free models. No inference request.");});
bind("connectKey",async()=>{try{await api("connect-key",{name:$("provider").value.trim(),key:$("key").value,remember:$("rememberKey").checked});await providers();status("Key connected. Save provider policy to authorize inference.");}finally{$("key").value="";}});
bind("forgetKey",async()=>{if(!confirm("Remove the local key from memory and the supported vault? This does not revoke the provider's original key.")){status("Cancelled.");return;}await api("forget-key",{name:$("provider").value.trim(),confirm:true});await providers();status("Local key removed.");});
bind("authorizeOR",async()=>{const r=await api("openrouter-authorize");$("authLink").href=r.url;$("authLink").hidden=false;status("Open the official authorization link, approve a key, and paste the one-time code below. No account password is handled here.");});
bind("exchangeOR",async()=>{try{await api("openrouter-exchange",{code:$("authCode").value.trim(),remember:$("rememberKey").checked});await providers();status("OpenRouter connected with official authorization. Existing inference policy preserved.");}finally{$("authCode").value="";$("authLink").hidden=true;}});
bind("directCatalog",async()=>{const r=await api("direct-catalog",{name:$("provider").value.trim(),account_id:$("cfAccount").value.trim()});$("availableModels").replaceChildren();for(const m of r.models){const o=document.createElement("option");o.value=m;o.textContent=m;$("availableModels").append(o);}status("Listed "+r.models.length+" direct model IDs. Confirm account eligibility before approving any model.");});
bind("addModel",async()=>{const m=$("availableModels").value;if(!m)throw Error("Fetch the provider catalog first.");const ids=new Set($("models").value.split(",").map(x=>x.trim()).filter(Boolean));ids.add(m);$("models").value=Array.from(ids).join(", ");status("Model selected. Save to approve its use.");});
bind("setup",async()=>{try{await api("setup",{name:$("provider").value.trim(),key:$("key").value,models:$("models").value,url:$("url").value.trim(),key_env:$("keyEnv").value.trim(),confirm_free:$("freeAccount").checked,auto:$("auto").checked,private:$("private").checked,remember:$("rememberKey").checked,access:$("access").value,account_id:$("cfAccount").value.trim()});await providers();status("Provider settings saved. Direct free accounts require confirmation; no paid fallback in Free mode.");}finally{$("key").value="";}});
async function quota(action,data={}){const r=await api(action,data);$("quotaView").textContent=JSON.stringify(r,null,2);status("Quota reading displayed.");}
bind("quota",()=>quota("quota"));bind("liveQuota",()=>quota("quota-refresh"));bind("manualQuota",()=>quota("quota-manual",{weekly:$("weekly").value,five_hour:$("fiveHour").value,days:$("days").value}));
bind("grant",async()=>{const calls=Number($("calls").value);if(!confirm("Authorize "+calls+" premium invocations for this Studio process? API costs and subscription quotas may apply.")){status("Cancelled.");return;}const r=await api("grant",{calls,confirm:true});setBudget(r.premium);status("Premium allowance updated.");});
bind("send",async()=>{const id=current();const task=$("task").value;
 let active=true;const poll=async()=>{if(!active)return;try{const p=await api("progress");if(active&&p.state!=="idle"){$("livePreview").hidden=false;$("livePreview").textContent=(p.model||p.state)+"\n"+p.text;}}catch(e){}if(active)setTimeout(poll,500);};
 poll();
 try{const r=await api("chat",{...route(),task,stream:$("stream").checked});$("task").value="";setBudget(r.premium);status("Answered by "+r.model);}
 finally{active=false;$("livePreview").hidden=true;$("livePreview").textContent="";await load(id,false);const r=await api("list");setBudget(r.premium);}});
bind("suggest",async()=>{const r=await api("suggest",{id:current(),task:$("task").value});$("suggestions").replaceChildren();for(const f of r.files){const label=document.createElement("label");const box=document.createElement("input");box.type="checkbox";box.addEventListener("change",()=>{const chosen=new Set(lines("files"));if(box.checked)chosen.add(f.path);else chosen.delete(f.path);$("files").value=Array.from(chosen).join("\n");});label.append(box,document.createTextNode(f.path+" ("+f.bytes+" B)"));$("suggestions").append(label);}$("editPanel").open=true;status("Suggested "+r.files.length+" files locally. Confirm which files may be read.");});
bind("plan",async()=>{const id=current();plan="";$("apply").hidden=true;$("diff").hidden=true;
 const r=await api("plan",{...route(),task:$("task").value,files:lines("files"),new:lines("newFiles"),tests:lines("tests")});plan=r.plan;$("diff").textContent=r.diff;$("diff").hidden=false;$("apply").hidden=false;await load(id,false);const info=await api("list");setBudget(info.premium);status(r.tested?"Isolated tests passed. Review diff.":"Plan saved. Review diff before applying.");});
bind("reopenPlan",async()=>{const id=current();if(!$("savedPlans").value)throw Error("No saved plan selected.");const r=await api("plan-read",{id,plan:$("savedPlans").value});plan=$("savedPlans").value;$("diff").textContent=r.diff;$("diff").hidden=false;$("apply").hidden=r.applied;status(r.applied?"Plan already applied.":"Review this saved plan before applying.");});
bind("apply",async()=>{if(!plan||!confirm("Apply these reviewed changes to the existing workspace?")){status("Cancelled.");return;}const id=current();const r=await api("apply",{id,plan,confirm:true});plan="";$("apply").hidden=true;await load(id,false);status("Applied: "+r.files.join(", ")+". Review git diff and run trusted tests.");});
(async()=>{if(!token){status("Open the private session URL printed by the launcher.");return;}try{await refresh();await providers();status("Ready. Import or create a conversation.");}catch(e){status(e.message);}})();
</script></body></html>'''
