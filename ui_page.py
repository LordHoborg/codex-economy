"""Static local UI. Markdown is rendered with allowlisted DOM nodes and text, never raw HTML."""
from economy import VERSION

HTML = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Economy Studio</title><style>
:root{color-scheme:dark;--base:#17181b;--panel:#1e2024;--raised:#25272d;--line:#34373f;--fg:#e8e9ed;--sub:#a4a8b2;--accent:#8ca9ff;--green:#73d5ad;--border:var(--line)}
:root[data-theme=light]{color-scheme:light;--base:#fafafa;--panel:#f0f1f4;--raised:#fff;--line:#d8dbe2;--fg:#22242b;--sub:#656b78;--accent:#375cc8;--green:#157853}
*{box-sizing:border-box} [hidden]{display:none!important}
body{margin:0;background:var(--base);color:var(--fg);font:14px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}
button,input,textarea,select{font:inherit;color:inherit}button{cursor:pointer;background:var(--raised);border:1px solid var(--line);border-radius:8px;padding:8px 12px}button:hover{border-color:var(--accent)}button:disabled{opacity:.42;cursor:default}
button:focus-visible,input:focus-visible,textarea:focus-visible,select:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.primary{background:var(--accent);color:var(--base);border-color:transparent;font-weight:650}
input:not([type=checkbox]),textarea,select{width:100%;background:var(--base);border:1px solid var(--line);border-radius:8px;padding:9px 10px}
textarea{resize:vertical;min-height:60px}input[type=checkbox]{accent-color:var(--accent)}label{display:block;color:var(--sub);font-size:12px;margin:9px 0 5px}
a{color:var(--accent)}h1,h2,h3,p{margin:0}h2{font-size:17px;font-weight:650}h3{font-size:14px}.muted,small{font-size:12px;color:var(--sub)}
header{height:60px;display:flex;align-items:center;padding:0 20px;gap:14px;border-bottom:1px solid var(--line);background:var(--panel)}.brand{font-weight:680;letter-spacing:-.4px;font-size:17px}.brandmark{display:grid;place-items:center;width:30px;height:30px;border-radius:9px;background:var(--accent);color:var(--base);font-weight:800}.spacer{flex:1}
main{height:calc(100dvh - 60px);display:grid;grid-template-columns:255px minmax(0,1fr);overflow:hidden}
aside{background:var(--panel);border-right:1px solid var(--line);padding:16px 12px;display:flex;flex-direction:column;gap:12px;overflow:auto}
.nav{display:grid;gap:5px}.nav button{text-align:left;background:transparent;border-color:transparent}.nav button[aria-current=page]{background:var(--raised);border-color:var(--line);color:var(--accent)}.nav button:hover{background:var(--raised)}
.sideheading{font-size:11px;color:var(--sub);text-transform:uppercase;letter-spacing:1.2px;margin:8px 8px 0}.chatgroup{font-size:11px;color:var(--sub);margin:14px 8px 5px}.chatitem{width:100%;text-align:left;background:transparent;border:1px solid transparent;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;padding:8px}.chatitem.active{background:var(--raised);border-color:var(--line)}.chatitem:hover{background:var(--raised)}
#chatList{min-height:70px;overflow:auto;flex:1}.row{display:flex;align-items:center;gap:8px;flex-wrap:wrap}.row>*{min-width:0}.row>div{flex:1}.row button{flex:0 0 auto}
section{min-width:0;min-height:0;overflow:hidden;display:flex;flex-direction:column}.workspace-head{padding:16px 26px;border-bottom:1px solid var(--line);display:flex;align-items:center;gap:12px}.workspace-head h2{max-width:60vw;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#status{padding:8px 26px;color:var(--sub);font-size:12px;border-bottom:1px solid var(--line);overflow-wrap:anywhere;white-space:pre-wrap}#status.error{color:#f2a398}
#chatPane{display:flex;flex-direction:column;min-height:0;flex:1;overflow:hidden}#transcript{flex:1;overflow:auto;min-height:0;padding:24px max(24px,calc((100% - 840px)/2));scrollbar-width:thin}
.message{margin:0 0 24px;overflow-wrap:anywhere;white-space:pre-wrap;unicode-bidi:plaintext}.message .meta{font-size:11px;color:var(--sub);font-weight:600;margin-bottom:8px}.message.user{background:var(--raised);border:1px solid var(--line);border-radius:14px;padding:14px 18px;margin-left:12%}.message.assistant{padding:6px 0}.message pre{background:var(--panel);border:1px solid var(--line);font-size:12px;white-space:pre;overflow:auto}.message .bodytext{white-space:pre-wrap;unicode-bidi:plaintext}
.composer{margin:0 auto 18px;width:min(840px,calc(100% - 40px));border:1px solid var(--line);border-radius:16px;background:var(--panel);padding:12px;box-shadow:0 8px 24px #0001}.composer textarea{border:0;background:transparent;min-height:80px;resize:vertical;max-height:30vh}.composer .row{justify-content:space-between}.composer select{width:auto;padding:6px 8px;font-size:12px}.composer .muted{margin:4px 0}.composer button{font-size:12px}
#livePreview{margin:0 auto 10px;width:min(840px,calc(100% - 40px));max-height:160px;overflow:auto}
.page{overflow:auto;padding:26px;flex:1;min-height:0}.page-inner{max-width:960px;margin:auto}.page h2{font-size:23px;margin-bottom:6px}.page-intro{color:var(--sub);margin-bottom:20px}.panel{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:18px;margin-bottom:14px}.panel>summary{cursor:pointer;font-weight:650}.panel>summary+*{margin-top:12px}.panel label:first-child{margin-top:0}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:var(--base);border:1px solid var(--line);border-radius:8px;padding:12px;max-height:42vh;overflow:auto;font:12px/1.55 ui-monospace,Consolas,monospace}
#suggestions{max-height:210px;overflow:auto}#suggestions label{display:flex;gap:8px;align-items:center;overflow-wrap:anywhere}
.welcome{max-width:680px;margin:auto;padding:35px 20px;text-align:left}.welcome h2{font-size:30px;letter-spacing:-.8px;margin-bottom:8px}.welcome p{color:var(--sub)}.welcome-grid{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:24px 0}.welcome-grid button{text-align:left;padding:18px;min-height:96px;background:var(--panel)}.welcome-grid strong{display:block;font-size:15px;margin-bottom:4px}.welcome-grid span{color:var(--sub);font-size:12px}
#directory{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:8px;margin:12px 0}#directory p{border:1px solid var(--line);padding:10px;border-radius:8px;overflow-wrap:anywhere}
#filePreview{white-space:pre;overflow:auto}#diff{white-space:pre;overflow:auto}#diff span{display:block;min-height:1.4em}.diff-add{background:#167c4b26;color:var(--green)}.diff-del{background:#a53d3d22;color:#e68f8f}.diff-hunk{color:var(--accent)}
#mobileMenu{display:none}
@media(max-width:760px){header{height:52px;padding:0 12px;gap:8px}.brand{font-size:14px}#budget{display:none}#mobileMenu{display:block}main{height:calc(100dvh - 52px);grid-template-columns:1fr}aside{display:none;position:absolute;top:52px;bottom:0;left:0;width:min(85vw,300px);z-index:5;box-shadow:0 0 0 100vw #0007}aside.mobile-open{display:flex}.workspace-head{padding:12px 16px}#status{padding:8px 16px}.page{padding:16px}#transcript{padding:16px}.composer{width:calc(100% - 24px);margin-bottom:12px}.welcome{padding:20px 16px}.welcome-grid{grid-template-columns:1fr}.welcome h2{font-size:24px}.workspace-head h2{max-width:65vw}}

/* Desktop design system: subdued surfaces, consistent controls and focused forms. */
:root{--base:#101114;--panel:#17191e;--raised:#20232a;--line:#2c3039;--fg:#e9eaf0;--sub:#9299a8;--accent:#9eafff;--green:#73d5ad;--soft:#22283a;--field:#14161a}
:root[data-theme=light]{--base:#f8f9fc;--panel:#f0f2f7;--raised:#fff;--line:#dce1ea;--fg:#252b39;--sub:#687385;--accent:#365ac5;--green:#177c55;--soft:#e9efff;--field:#fff}
body{font-family:Inter,"Segoe UI",system-ui,sans-serif;letter-spacing:-.08px}
header{height:56px;background:var(--base);padding:0 18px}.brandmark{width:29px;height:29px;border-radius:9px}.brand{font-size:15px}
main{height:calc(100dvh - 56px);grid-template-columns:264px minmax(0,1fr)}
aside{padding:14px 12px;background:var(--panel)}.nav button{display:flex;align-items:center;gap:10px;font-weight:550;padding:9px 10px}.nav button svg{width:17px;height:17px;flex:none;stroke:currentColor;fill:none;stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round}.nav button[aria-current=page]{background:var(--soft);border-color:transparent}.sideheading{font-weight:650;letter-spacing:.8px}
button{min-height:34px;display:inline-flex;align-items:center;justify-content:center;gap:7px;font-size:13px;font-weight:550;transition:background .12s,border-color .12s,box-shadow .12s;border-radius:7px;padding:8px 13px}
button:hover{background:var(--soft)}button.primary{background:var(--accent);color:var(--base)}:root[data-theme=light] button.primary{color:#fff}button.primary:hover{filter:brightness(.94)}
button.ghost{border-color:transparent;background:transparent;color:var(--sub)}button.ghost:hover{background:var(--soft);color:var(--fg)}button.danger{color:#d66b65}
input:not([type=checkbox]),textarea,select{background:var(--field);border:1px solid var(--line);border-radius:8px;font-size:13px;min-height:38px;transition:border-color .15s,box-shadow .15s}
input:not([type=checkbox]):focus,textarea:focus,select:focus{border-color:var(--accent);box-shadow:0 0 0 3px color-mix(in srgb,var(--accent) 15%,transparent);outline:none}
select{appearance:none;padding-right:32px;background-image:linear-gradient(45deg,transparent 50%,#838b9b 50%),linear-gradient(135deg,#838b9b 50%,transparent 50%);background-position:calc(100% - 15px) 50%,calc(100% - 10px) 50%;background-size:5px 5px,5px 5px;background-repeat:no-repeat}
label{font-weight:550;color:var(--fg);font-size:12px;margin:12px 0 6px}label:has(input[type=checkbox]){display:flex;align-items:flex-start;gap:8px;line-height:1.45;font-weight:400;color:var(--sub)}label input[type=checkbox]{margin-top:3px;flex:none}
.workspace-head{padding:14px 24px;background:var(--base)}#status{padding:7px 24px;min-height:30px;font-size:12px}#status.error{background:#bd4b4b12;color:#d36d69}
.page{padding:30px 32px}.page-inner{max-width:980px}.page h2{font-size:26px;letter-spacing:-.65px}.page-intro{font-size:13px;margin:4px 0 24px}.panel{padding:20px;background:var(--raised);border-radius:12px;box-shadow:0 2px 6px #00000005}.panel>summary{font-size:14px;list-style:none}.panel>summary::-webkit-details-marker{display:none}.panel>summary:before{content:"▸";display:inline-block;width:16px;color:var(--sub)}.panel[open]>summary:before{content:"▾"}
#directory{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px;margin:16px 0 0}
.provider-card{border:1px solid var(--line);border-radius:12px;padding:14px;background:var(--raised);display:flex;flex-direction:column;gap:10px;min-width:0}.provider-card.selected{border-color:var(--accent);box-shadow:0 0 0 1px var(--accent)}
.provider-top{display:flex;align-items:center;gap:10px}.provider-mark{width:34px;height:34px;display:grid;place-items:center;flex:none;border-radius:10px;background:var(--soft);color:var(--accent);font-weight:700;font-size:15px}.provider-name{font-weight:650;font-size:14px}.provider-desc{font-size:11px;color:var(--sub);margin-top:2px}.provider-state{font-size:11px;color:var(--sub);display:flex;align-items:center;gap:6px}.provider-state:before{content:"";width:6px;height:6px;border-radius:50%;background:#a0a5b0}.provider-state.ready{color:var(--green)}.provider-state.ready:before{background:var(--green)}.provider-actions{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-top:auto}.provider-actions a{font-size:11px;text-decoration:none}.provider-actions button{font-size:12px;padding:6px 11px;min-height:30px}
#providerEditor{margin-top:18px;padding:24px}.section-title{font-size:17px;font-weight:650;margin-bottom:4px}.form-grid{display:grid;grid-template-columns:1fr 1fr;gap:14px}.form-grid>div{min-width:0}.form-footer{border-top:1px solid var(--line);padding-top:16px;margin-top:18px;display:flex;align-items:center;gap:12px;flex-wrap:wrap}.form-footer .muted{flex:1}
#providerEditor details{border-top:1px solid var(--line);padding:12px 0;margin-top:12px}#providerEditor summary{cursor:pointer;color:var(--sub);font-size:12px}
#providerEditor .row{margin-top:8px}#providerEditor .row>button{flex:0 1 auto}
#directory .provider-card{overflow:hidden}#providers{max-height:140px}
#chatList .chatitem{display:flex;align-items:center;justify-content:flex-start;gap:8px;font-weight:450;text-align:start;border-radius:7px;padding:9px 8px;min-height:36px}
.chatitem .chattext{min-width:0;flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;unicode-bidi:plaintext;text-align:start}.chatitem .chatdot{flex:none;color:var(--sub);font-size:12px}.chatgroup{padding:0 4px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.chatproject{font-size:11px;color:var(--sub);padding:3px 12px 1px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#chatSearch{min-height:34px}#conversation{font-size:12px;min-height:34px}
@media(max-width:760px){header{height:52px;padding:0 12px}main{height:calc(100dvh - 52px);grid-template-columns:1fr}.page{padding:16px}.form-grid{grid-template-columns:1fr}.page h2{font-size:22px}#providerEditor{padding:16px}}

.provider-layout{display:grid;grid-template-columns:minmax(255px,.86fr) minmax(0,1.4fr);gap:18px;align-items:start;margin-bottom:16px}
.provider-list{min-width:0}.provider-list #directory{grid-template-columns:1fr;margin-top:12px}
.provider-list .provider-card{padding:12px 14px;gap:8px}.provider-list .provider-actions{margin-top:0}.provider-list .provider-state{padding-left:44px}
#providerEditor{margin-top:0;min-width:0}.provider-list .provider-top{min-width:0}.provider-list .provider-name{overflow:hidden;text-overflow:ellipsis}
@media(max-width:1000px){.provider-layout{grid-template-columns:1fr}.provider-list #directory{grid-template-columns:repeat(auto-fit,minmax(210px,1fr))}}

.brandmark{padding:0;background:transparent}
main{height:calc(100dvh - 92px)}
#usageBar{height:36px;border-top:1px solid var(--line);background:var(--panel);display:flex;align-items:center;gap:12px;padding:0 12px;overflow:hidden}
#usageBar button{min-height:26px;padding:3px 8px;font-size:12px}
#usageSummary,#quotaSummary{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#usageDrawer{position:fixed;bottom:36px;left:264px;right:0;max-height:min(65vh,520px);overflow:auto;background:var(--raised);border:1px solid var(--line);box-shadow:0 -10px 40px #0003;z-index:10;padding:18px 22px;display:block}
.usageHead{display:flex;align-items:center;justify-content:space-between;margin-bottom:12px}
#usageCards{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:8px;margin:12px 0}
.usageCard{background:var(--base);border:1px solid var(--line);border-radius:8px;padding:10px;overflow-wrap:anywhere}
.usageCard strong{display:block;font-size:13px;margin-bottom:4px}
.usageTableWrap{overflow:auto}#usageTable{width:100%;border-collapse:collapse;font-size:12px;text-align:left}
#usageTable th,#usageTable td{padding:10px 8px;border-bottom:1px solid var(--line);vertical-align:top;overflow-wrap:anywhere}
#usageTable th{font-weight:550;color:var(--sub)}
.usageNote{padding-top:10px}.connection-box{border:1px solid var(--line);background:var(--base);border-radius:10px;padding:12px;margin:12px 0}
.connection-box h3{margin-bottom:4px}.connection-box details{padding-bottom:0!important}
@media(max-width:760px){main{height:calc(100dvh - 88px)}#usageDrawer{left:0;padding:14px}#quotaSummary{display:none}#usageBar{gap:6px}}
#usageDrawer{max-height:min(70vh,620px)} #usageCards{grid-template-columns:repeat(auto-fit,minmax(220px,1fr))} .usageCard progress{width:100%;height:8px;accent-color:var(--accent);margin:7px 0} .usageCard .muted{margin:4px 0} #chatCount{font-variant-numeric:tabular-nums} #usageNotice{margin:6px 0}
.nav button{justify-content:flex-start;text-align:left;width:100%;padding-left:12px}.nav button svg{margin:0;flex-shrink:0}.native-catalog-list{margin-top:12px;padding:12px;border:1px solid var(--line);border-radius:8px}.native-catalog-list select{margin:8px 0}.key-persistence{margin:10px 0;color:var(--sub);font-size:12px}.key-persistence.ready{color:var(--green)}
#chatQueue{max-height:140px;overflow:auto;border:1px solid var(--line);border-radius:8px;padding:7px;margin:6px 0}.queueItem{display:flex;align-items:center;gap:8px;padding:5px;border-bottom:1px solid var(--line)}.queueItem:last-child{border-bottom:0}.queueText{flex:1;min-width:0;white-space:pre-wrap;overflow-wrap:anywhere;max-height:58px;overflow:auto}.queueItem button{flex:none}#chatError{padding:10px 12px;border:1px solid #d36d69;border-radius:8px;color:var(--fg);background:#bd4b4b12;white-space:pre-wrap;overflow-wrap:anywhere;margin:8px 0;font-size:12px}.messageTools{display:flex;gap:6px;margin-top:8px}.messageTools button{min-height:26px;padding:3px 8px;font-size:11px}.attachmentChip{display:inline-flex;gap:8px;align-items:center;margin:3px;padding:4px 8px;border:1px solid var(--line);border-radius:8px;font-size:12px}.attachmentChip button{min-height:20px;padding:1px 5px}.chatConsent{font-size:11px!important}.composer textarea{max-height:30vh}.composer{flex-shrink:0} #livePreview{white-space:pre-wrap;overflow-wrap:anywhere} #messageLength{font-variant-numeric:tabular-nums}
#integrationCards{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:10px;margin:14px 0}.integrationCard{border:1px solid var(--line);border-radius:8px;padding:12px;background:var(--base)}.integrationCard strong{display:block;margin-bottom:4px}#nativeResult{max-height:180px;overflow:auto;white-space:pre-wrap}#nativeStop{color:#d66b65}
#historyBar{padding:7px 14px;border-bottom:1px solid var(--line);font-size:11px;flex-shrink:0}#historyBar button{min-height:25px;padding:3px 8px;font-size:11px}

/* Chat surface: independent transcript scroll, responsive composer, mixed-script text. */
:root{--chat-width:980px;--chat-gutter:clamp(16px,3vw,40px);--chat-border:var(--line)}
.workspace-head{padding:15px 24px;min-height:62px;flex-shrink:0;gap:12px}
.workspace-head>div{flex:1;min-width:0}.workspace-head h2{max-width:none;line-height:1.35;font-size:17px;font-weight:650;letter-spacing:0}
#origin{margin-top:4px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:11px}
#routeLabel{white-space:nowrap;border:1px solid var(--line);background:var(--soft);color:var(--accent);border-radius:999px;padding:5px 11px;font-weight:650;font-size:11px}
#status{flex:none;padding:6px 24px;min-height:28px;max-height:92px;overflow:auto;line-height:1.5;font-size:11px}
#status:not(.error){white-space:nowrap;text-overflow:ellipsis;overflow:hidden}
#status.error{white-space:pre-wrap}
#historyBar{padding:5px 24px;gap:8px;min-height:34px;background:var(--base)}
#historyCoverage{font-size:11px;flex:1;min-width:0}
#historyBar button{font-size:11px;min-height:25px;border-radius:6px}
#transcript{padding:24px max(var(--chat-gutter),calc((100% - var(--chat-width))/2));scroll-padding-bottom:16px;overscroll-behavior:contain}
.message{margin:0 0 22px;white-space:normal;unicode-bidi:isolate;min-width:0}
.message.assistant{padding:18px 22px;border:1px solid var(--chat-border);background:var(--raised);border-radius:14px}
.message.user{margin-left:10%;padding:14px 18px;background:var(--soft);border-color:var(--line)}
.message .meta{display:flex;align-items:center;gap:7px;flex-wrap:wrap;margin-bottom:12px;direction:ltr;unicode-bidi:isolate;font-size:11px}
.messageAvatar{width:24px;height:24px;display:inline-grid;place-items:center;flex:none;border-radius:7px;background:var(--soft);color:var(--accent);font-size:13px;font-weight:700}
.message.user .messageAvatar{background:var(--raised)}
.messageRole{font-weight:650;color:var(--fg)}.messageModel{max-width:100%;overflow-wrap:anywhere;background:var(--soft);color:var(--accent);padding:3px 7px;border-radius:6px;font-size:10px;font-weight:550}
.message .bodytext{font-family:"Segoe UI",Tahoma,system-ui,sans-serif;font-size:14px;line-height:1.9;white-space:normal;unicode-bidi:isolate;overflow-wrap:anywhere}
.message .bodytext[dir=rtl],.message .bodytext [dir=rtl]{text-align:right}
.message .bodytext p{margin:0 0 .85em;white-space:pre-wrap}
.message .bodytext p:last-child{margin-bottom:0}
.message .bodytext h1,.message .bodytext h2,.message .bodytext h3,.message .bodytext h4,.message .bodytext h5,.message .bodytext h6{margin:1em 0 .5em;font-size:1.12em;line-height:1.55;font-weight:700;letter-spacing:0;white-space:pre-wrap}
.message .bodytext h1:first-child,.message .bodytext h2:first-child,.message .bodytext h3:first-child{margin-top:0}
.message .bodytext ul,.message .bodytext ol{padding-inline-start:1.65em;margin:.55em 0 1em;list-style-position:outside}
.message .bodytext li{margin:.35em 0;padding-inline-start:.15em;white-space:pre-wrap}
.message .bodytext li::marker{color:var(--accent);font-weight:650}
.message .bodytext strong{font-weight:700}.message .bodytext blockquote{margin:.7em 0;padding:.3em .85em;border-inline-start:3px solid var(--accent);color:var(--sub);white-space:pre-wrap}
.message .bodytext hr{border:0;border-top:1px solid var(--line);margin:1.2em 0}
.message .bodytext code{font: .88em/1.6 ui-monospace,Consolas,monospace;direction:ltr;unicode-bidi:isolate;background:var(--panel);border-radius:4px;padding:.1em .3em}
.message .bodytext pre{direction:ltr;text-align:left;unicode-bidi:isolate;white-space:pre;max-height:340px;overflow:auto;margin:.5em 0 1em;padding:13px;border-radius:8px}
.message .bodytext pre code{padding:0;background:none;white-space:pre;display:block;font:12px/1.65 ui-monospace,Consolas,monospace}
.codeFrame{margin:.7em 0 1em;direction:ltr;unicode-bidi:isolate}.codeTop{display:flex;align-items:center;justify-content:space-between;color:var(--sub);font:11px/1.5 system-ui,sans-serif;gap:8px}
.codeTop button{min-height:24px;padding:3px 7px;font-size:11px}.codeFrame pre{margin:.25em 0!important}
.mdLink{color:var(--accent);overflow-wrap:anywhere}.mdTableWrap{overflow:auto;margin:.8em 0}.mdTable{border-collapse:collapse;width:max-content;max-width:100%;font-size:13px}.mdTable th,.mdTable td{border:1px solid var(--line);padding:7px 10px;text-align:start;white-space:normal}.mdTable th{background:var(--panel)}
.messageTools{direction:ltr;justify-content:flex-start;border-top:1px solid var(--line);padding-top:7px;margin-top:12px;gap:5px}.messageTools button{min-height:27px;font-size:11px;border-radius:6px}
.composer{width:min(var(--chat-width),calc(100% - 2*var(--chat-gutter)));margin:0 auto 12px;padding:12px 14px;background:var(--raised);border-radius:14px;box-shadow:0 4px 18px #0000000c;max-height:48%;overflow:auto;scrollbar-width:thin}
.composer textarea#task{display:block;min-height:66px;max-height:23vh;resize:vertical;padding:10px 11px;border:1px solid var(--line);background:var(--base);line-height:1.75;font:14px/1.75 "Segoe UI",Tahoma,system-ui,sans-serif;text-align:start}
.composer .composerActions{justify-content:flex-start;gap:7px;margin-top:9px;direction:ltr}.composerActions button,.composerActions select{min-height:33px;padding:6px 10px;font-size:12px;border-radius:7px}
.composerActions select{padding-right:29px;max-width:100%}.composerActions .primary{padding:6px 17px}
.composer .chatConsent{margin:10px 0 5px;padding-top:8px;border-top:1px solid var(--line);font-size:11px!important;align-items:flex-start}
.composerFoot{display:flex;justify-content:space-between;align-items:center;gap:7px;flex-wrap:wrap}.composerFoot .muted{font-size:10px;line-height:1.5;margin:0}
.composerHelp{color:var(--sub);font-size:10px;line-height:1.5;margin:5px 0 0}.composerHelp summary{cursor:pointer}.composerHelp p{margin-top:5px}
#livePreview{width:min(var(--chat-width),calc(100% - 2*var(--chat-gutter)));margin:0 auto 7px;max-height:18vh;border-radius:9px}
#usageBar{padding:0 14px;gap:10px;background:var(--base)}#usageToggle{border-color:transparent;background:transparent;color:var(--accent);font-weight:600}#usageSummary,#quotaSummary{font-size:11px;min-width:0}#usageSummary{flex:0 1 auto}#quotaSummary{max-width:42%}
@media(max-width:760px){.workspace-head{padding:10px 12px;min-height:50px}.workspace-head h2{font-size:15px}#status,#historyBar{padding-inline:12px}#transcript{padding:14px}.message.assistant{padding:13px 14px}.message.user{margin-left:5%;padding:12px}.composer{width:calc(100% - 24px);max-height:49%;margin-bottom:8px;padding:9px}.composerActions .spacer{display:none}.composerActions .primary{margin-left:auto}.message .bodytext{font-size:14px}.composerHelp{font-size:10px}#livePreview{width:calc(100% - 24px)}}


/* Minimal chat chrome: details are available on demand, not three permanent rows. */
.srOnly{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
.workspace-head{position:relative;min-height:48px;padding:10px 20px;gap:8px}
.workspace-head>div{flex:1;min-width:0}.workspace-head>.spacer{display:none}
.workspace-head h2{font-size:15px;line-height:1.3}
.chatInfo{position:relative;flex:none}.chatInfo summary{list-style:none;display:grid;place-items:center;cursor:pointer;width:32px;height:30px;border-radius:7px;border:1px solid var(--line);font-size:20px;line-height:1;color:var(--sub)}
.chatInfo summary::-webkit-details-marker{display:none}.chatInfo[open] summary{background:var(--soft);color:var(--fg)}
.chatInfoPanel{position:absolute;top:calc(100% + 8px);right:0;width:min(350px,calc(100vw - 32px));z-index:20;background:var(--raised);border:1px solid var(--line);border-radius:11px;padding:13px;box-shadow:0 10px 36px #0003}
.chatInfoPanel p{white-space:normal!important;overflow-wrap:anywhere;margin:0 0 9px!important;line-height:1.5}
.chatInfoPanel p:empty{display:none}
#historyBar{display:flex;flex-wrap:wrap;padding:6px 0;border:0;background:transparent;gap:5px}
#historyCoverage{flex:1 0 100%;white-space:normal;overflow-wrap:anywhere}
.chatInfoPanel button{font-size:11px;min-height:28px;padding:5px 8px}
body[data-page=chat] #status{position:absolute;clip:rect(0,0,0,0);width:1px;height:1px;min-height:0;padding:0;overflow:hidden;border:0}
body[data-page=chat]:has(#chatError[hidden]) #status.error{position:static;clip:auto;width:auto;height:auto;min-height:28px;padding:6px 16px;overflow:auto;border-bottom:1px solid var(--line)}
body[data-page=chat]:has(#composer[hidden]) #status.error{position:static;clip:auto;width:auto;height:auto;min-height:28px;padding:6px 16px;overflow:auto;border-bottom:1px solid var(--line)}
.composer{padding:9px 11px;margin-bottom:10px;max-height:42%;border-radius:14px}
.composer textarea#task{border:0;background:transparent;min-height:44px;padding:7px 8px;max-height:24vh;line-height:1.7}
.composer textarea#task.overLimit{outline:1px solid #d36d69}
.composer .composerActions{margin-top:5px;gap:6px}.composerActions button,.composerActions select{min-height:30px;font-size:11px}
#attachmentList:empty{display:none}#chatError{margin:4px 0 7px;max-height:84px;overflow:auto}
#transcript{padding-top:20px}
@media(max-width:760px){.workspace-head{padding:8px 12px}.workspace-head h2{font-size:14px}.composer{max-height:44%;padding:7px 8px}.composer textarea#task{min-height:44px}.chatInfoPanel{right:0}}

</style></head>
<body><header><button id="mobileMenu" aria-label="Toggle navigation">☰</button><span class="brandmark" aria-hidden="true"><svg viewBox="0 0 32 32" width="30" height="30"><rect x="1.5" y="1.5" width="29" height="29" rx="6" fill="#26395b"/><path d="M9 8h13v3.4H12.4v3h6.9v3.4h-6.9v3H22V24H9z" fill="#dde7ff"/><rect x="22" y="14.4" width="3.7" height="3.7" rx="1" fill="#69e2b0"/></svg></span><span class="brand">Economy Studio</span><span class="muted">__STUDIO_VERSION__</span><span class="spacer"></span><span id="budget" class="muted"></span><button id="nativeStop" hidden>Stop native turn</button><button id="projectStop" hidden>Stop project workflow</button><button id="agentStop" hidden>Stop execution agent</button><button class="ghost" id="theme" aria-label="Toggle theme">◐ Theme</button></header>
<main><aside id="sidebar"><button class="primary" id="new">＋ New conversation</button><nav class="nav" aria-label="Workspace navigation"><button data-page="chat" aria-current="page"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5h16v11H9l-5 4z"/></svg>Chat</button><button data-page="projects"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 6h7l2 3h9v11H3z"/></svg>Project & changes</button><button data-page="imports"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5"/></svg>Import history</button><button data-page="providers"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 3v5m8-5v5M6 8h12v4a6 6 0 0 1-12 0zm6 10v3"/></svg>Providers</button><button data-page="integrations"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 3v5m10-5v5M5 8h14v4a7 7 0 0 1-7 7v3"/></svg>Integrations</button><button data-page="settings"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M4 17h16"/><circle cx="9" cy="7" r="2" fill="var(--panel)"/><circle cx="15" cy="17" r="2" fill="var(--panel)"/></svg>Settings & quota</button></nav>
<div class="sideheading">Conversations <span id="chatCount"></span></div><input id="chatSearch" placeholder="Search conversations" aria-label="Search conversations"><select id="conversation" disabled aria-label="Choose source / account / conversation"></select><label class="muted" style="font-size:11px"><input id="showBranches" type="checkbox"> Show edited branches</label><div id="chatList"></div><div class="row"><button id="refresh" title="Reload Studio conversation list only">Reload chats</button><button class="ghost danger" id="remove" title="Remove only the selected Studio conversation copy; never deletes project files">Remove chat copy</button></div><p class="muted">Local workspace · Free-first</p></aside>
<section><div class="workspace-head"><div><h2 id="title" dir="auto">Welcome to Economy Studio</h2></div><span class="spacer"></span><span id="routeLabel" class="muted">Free only</span><details id="chatInfo" class="chatInfo" hidden><summary aria-label="Conversation details" title="Conversation details">⋯</summary><div class="chatInfoPanel"><p id="origin" class="muted"></p><p id="chatStatus" class="muted"></p><p id="syncState" class="muted"></p><div id="historyBar" class="row" hidden><span id="historyCoverage" class="muted"></span><button id="olderMessages" hidden>Load earlier messages</button><button id="latestMessages">Latest</button></div><button id="refreshChatHistory" class="ghost" hidden>Refresh original history</button><button id="chatPrivacySettings" class="ghost">Provider permissions</button><div id="nativeContextControls" hidden><button id="previewNativeContext" class="ghost">Review Studio context for Codex</button><textarea id="nativeContextText" rows="6" readonly hidden aria-label="Exact Studio context to transfer"></textarea><button id="transferNativeContext" hidden>Transfer reviewed context</button><p id="nativeContextStatus" class="muted" role="status"></p></div></div></details></div><div id="status" role="status">Starting Economy Studio…</div><div id="agentApproval" class="panel" hidden><h3 id="agentApprovalTitle">Command requires your approval</h3><pre id="agentApprovalText" style="max-height:45vh;overflow:auto;white-space:pre-wrap"></pre><div class="row"><button id="agentApprove" class="primary">Approve once</button><button id="agentDeny">Deny</button></div><p id="agentApprovalNote" class="muted">Review all arguments and any scripts it invokes.</p></div>
<div id="chatPane" data-pane="chat"><div id="welcome" class="welcome"><p class="muted">YOUR AI WORKSPACE</p><h2>Start where you left off.</h2><p>Connect an existing provider, recover your previous conversations, and continue working on your code. No Codex quota needed.</p><div class="welcome-grid"><button id="welcomeProviders"><strong>Connect a model</strong><span>Use an existing API key or connect a free provider.</span></button><button id="welcomeImport"><strong>Import previous chats</strong><span>Codex, Claude Code and supported exports.</span></button><button id="welcomeNew"><strong>New conversation</strong><span>Start with a clean workspace.</span></button><button id="welcomeProject"><strong>Work on a project</strong><span>Select files and review code changes.</span></button></div><p id="setupHint" class="muted">Checking configured providers…</p></div><div id="transcript" aria-live="polite" hidden></div><pre id="livePreview" hidden></pre><div id="composer" class="composer" hidden><textarea id="task" dir="auto" rows="2" aria-label="Message or coding task" placeholder="Ask a question or describe a coding task…" aria-keyshortcuts="Enter Control+Enter Meta+Enter Shift+Enter"></textarea><div id="chatError" role="alert" hidden></div><div id="failedBar" class="row" hidden><span id="failedLabel" class="muted"></span><button id="failedDetails" class="ghost">Details</button><button id="failedDismiss" class="ghost">Dismiss</button></div><pre id="failedTechnical" hidden></pre><div id="chatQueue" hidden aria-live="polite"><div id="queueHeading" class="muted"></div><div id="queueItems"></div><button id="resumeQueue" class="ghost" hidden>Resume queue</button></div><pre id="nativeResult" hidden></pre><div id="attachmentList"></div><div class="row composerActions"><select id="mode" aria-label="Routing mode"><option value="free">Free</option><option value="smart">Smart (free-first)</option><option value="quality">Quality</option></select><button id="quickFreeLock" type="button" class="ghost" aria-pressed="false" title="Allow or block premium model routing">Free-only lock off</button><button id="suggest">▱ Project files</button><button id="openTools">◇ Agent tools</button><select id="agentAccess" aria-label="Project access level" title="Access for the next message"><option value="none">No project</option><option value="read">Read only</option><option value="workspace">Can edit project</option><option value="full">Full access</option></select><button id="openAgent" title="Link or edit project permissions">Link project</button><button id="attach" type="button">＋ Attach</button><input id="attachmentInput" type="file" multiple accept=".txt,.md,.csv,.json,.py,.js,.ts,.html,.css,.xml,.log,.yaml,.yml,.sql,.sh,.png,.jpg,.jpeg" hidden><span class="spacer"></span><button id="retryMessage" hidden>Retry last</button><button id="openSmartProject" hidden title="Open staged project planning with Codex supervising and free models implementing">Smart project</button><button id="sendNative" hidden title="Uses the original native Codex thread and its quota">Send via Codex</button><button id="stopChat" class="ghost danger" hidden aria-label="Stop current response">■ Stop</button><button class="primary" id="send">Send ↑</button></div><span id="messageLength" class="srOnly" aria-live="off"></span></div></div>
<div class="page" data-pane="projects" hidden><div class="page-inner"><h2>Project & changes</h2><p class="page-intro">Link your existing workspace, select relevant files and approve changes before they are written.</p><div class="panel"><label for="projectTask">Coding task</label><textarea id="projectTask" maxlength="24000" placeholder="Describe the change you want to make"></textarea><button id="projectSuggest">Find relevant files</button></div><details open class="panel"><summary>Project workspace and memory</summary>
<label>Existing project directory on this computer</label><input id="root" placeholder="/path/to/your/existing/project">
<label>Persistent project notes / handoff (up to 6000 characters)</label><textarea id="notes" maxlength="6000"></textarea>
<div class="row"><button id="saveWorkspace">Save workspace</button><button id="native">Open original in native CLI</button><button id="refreshNative">Sync from original</button></div>
<p id="nativeInfo" class="muted"></p><textarea id="handoff" hidden aria-label="Local handoff to original session" rows="5"></textarea><button id="copyHandoff" hidden>Copy handoff</button><button id="queueHandoff" hidden>Queue reviewed handoff in original Codex</button></details>
<details id="editPanel" open class="panel"><summary>Propose edits to existing project files</summary>
<p class="muted">Select up to 5 small text files for a single edit plan, or up to 20 for a multi-step workflow. Nothing is changed until you review and approve.</p>
<div id="suggestions"></div><label>Local file preview (not sent to a model)</label><pre id="filePreview" hidden></pre><label>Selected relative paths (one per line)</label><textarea id="files" rows="3"></textarea>
<label>New file paths (also include in selected paths)</label><textarea id="newFiles" rows="2"></textarea>
<label>Optional trusted Python test paths (one per line; requires existing Docker image)</label><textarea id="tests" rows="2"></textarea>
<button id="plan">Generate edit plan</button><label><input id="codexSupervisor" type="checkbox"> Use Codex as supervisor (requires Smart/Quality and authorized calls)</label><label id="localReviewerOption" hidden>Review model <select id="localReviewer"><option value="">Default</option></select></label><button id="projectWorkflow">Run multi-step project plan</button><label><input id="autoWorkflowResume" type="checkbox"> Resume free-only workflow after known quota cooldown (while Studio is open)</label><button id="resumeProjectWorkflow" hidden>Resume saved workflow</button><button id="discardProjectWorkflow" hidden>Discard saved workflow</button><button id="cancelAutoWorkflow" hidden>Cancel automatic resume</button><p id="workflowCheckpoint" class="muted" hidden></p><p class="muted">Automatically plan up to eight steps over up to 20 selected files, implement with free/local models, run approved tests and review. Up to two repair rounds; local checkpoints preserve completed work. No project files are written until you approve the final diff.</p><pre id="projectWorkflowStatus" hidden role="status"></pre>
<label>Saved edit plans for this conversation</label><select id="savedPlans"></select><button id="reopenPlan">Reopen selected plan</button><pre id="diff" hidden></pre><button id="apply" hidden>Apply reviewed changes</button></details>
</div></div>
<div class="page" data-pane="imports" hidden><div class="page-inner"><h2>Import history</h2><p class="page-intro">Start with local Codex or Claude Code files. An official CLI is optional for local import. Nothing in the original history is overwritten.</p><div class="panel"><h3>Repair previously imported Codex chats</h3><p class="muted">Restore native titles and remove internal context messages from existing local copies. Your Studio continuation and project notes stay intact.</p><button id="repairHistory">Repair imported history</button></div><details open class="panel"><summary>Import existing conversations</summary>
<label>Account label (your own name, not a login)</label><input id="account" value="Local" maxlength="80">
<label>Optional local sessions directory</label><input id="scanPath" placeholder="Leave empty for default locations">
<div class="row"><button class="primary" id="scanCodex">Codex files · scan all</button><button id="scanClaude">Claude Code files · scan all</button></div><p class="muted" id="scanReport" role="status">Searches active and archived local Codex sessions, including older files. Original files are read-only.</p>
<div class="native-catalog-list"><h3>Native catalog coverage</h3><p class="muted" id="catalogCoverage">Run a Codex scan to compare distinct imported conversations with the native index and state database.</p><button id="inspectCatalog">Inspect native catalog</button><div id="missingCatalog" hidden><label for="missingThread">Indexed threads without readable local text</label><select id="missingThread"></select><button id="recoverOfficial">Read selected via Codex CLI</button><p class="muted">Names are not transcripts. If no compatible local text or official read exists, Studio cannot continue that original conversation yet.</p></div></div><label>Search native Codex history (optional)</label><input id="nativeSearch" maxlength="200" placeholder="Project or conversation title"><label><input type="checkbox" id="archived"> Archived threads</label><div class="row"><button id="officialList">List via official Codex CLI</button><button id="nativeMore" disabled>Load more</button></div>
<select id="nativeList" aria-label="Official Codex threads"></select><button id="officialImport">Import selected thread</button>
<p class="muted">Imports are read-only snapshots, grouped by source and your account label.</p>
<label>Web-chat or generic export format</label><select id="exportSource"><option>Claude</option><option>ChatGPT</option><option>Other</option></select>
<label>Extracted JSON file path on this computer</label><input id="exportPath" placeholder="/path/to/conversations.json">
<button id="importExport">Import JSON</button></details>
</div></div>
<div class="page" data-pane="providers" hidden><div class="page-inner"><h2>Model providers</h2><p class="page-intro">Connect a free source first. Independent direct providers are preferred. Settings are local.</p><div class="provider-layout"><div class="provider-list"><div class="row"><div><h3 class="section-title">Available connections</h3><p class="muted">Choose a provider to configure it. Direct services use their own quotas.</p></div><button id="providerRefresh">Refresh</button></div><div id="directory"></div></div><div class="panel" id="providerEditor"><h3 class="section-title" id="editorTitle">Connect OpenRouter</h3><p id="providerGuide" class="muted"></p><label>Provider</label><select id="provider"><option value="openrouter">OpenRouter</option><option value="groq">Groq</option><option value="nvidia">NVIDIA</option><option value="cloudflare">Cloudflare</option><option value="local">Local / Ollama</option><option value="codex">Codex CLI</option><option value="custom">Custom compatible API</option></select>
<div id="keyFields"><div class="connection-box" id="connectionBox"><h3>API connections</h3><p class="muted">Keep separate authorized accounts or project keys. Select one active connection per provider; quota limits remain shared where applicable.</p><label for="profileSelect">Active connection</label><select id="profileSelect"></select><div class="row"><button id="profileUse">Use selected</button><button class="ghost danger" id="profileRemove">Remove selected</button></div><details><summary>Add another key</summary><label>Connection label</label><input id="profileLabel" placeholder="Work, personal, project A…" maxlength="60"><label>New API key</label><input type="password" id="profileKey" autocomplete="off"><label><input type="checkbox" id="profileRemember" checked> Save securely in OS vault across restarts</label><button id="profileAdd" class="primary">Add & select connection</button></details><p class="muted">Configure each new profile below. Changing keys does not bypass provider cooldowns.</p></div><label>API key <span class="muted">(skip if already connected)</span></label><input id="key" type="password" autocomplete="off"><label><input type="checkbox" id="rememberKey" checked> Save securely across restarts and upgrades</label><p class="muted" id="vaultInfo"></p><p id="keyPersistence" class="key-persistence"></p><button id="rememberActiveKey">Save current key securely</button><div class="row"><button id="connectKey">Connect key for model lookup</button><button class="ghost danger" id="forgetKey">Remove local key</button></div></div><details id="orAuth"><summary>Or authorize through OpenRouter</summary><button id="authorizeOR">Authorize OpenRouter in browser</button><a id="authLink" hidden target="_blank" rel="noopener noreferrer">Open official authorization page</a><label>OpenRouter one-time authorization code (only for browser authorization)</label><input id="authCode" type="password" autocomplete="off"><button id="exchangeOR">Connect authorized account</button></details>
<div id="orPolicy"><label>OpenRouter inference policy</label><select id="access"><option value="fallback">Fallback only (default)</option><option value="discovery">Discovery only · never generate</option><option value="full">Full access</option></select></div><div id="cfSettings"><label>Cloudflare account ID (only for Cloudflare)</label><input id="cfAccount" placeholder="32-character account ID"></div><div id="modelSettings"><label>Model IDs, comma separated (if required)</label><input id="models" placeholder="Leave empty for OpenRouter or automatic direct discovery"><span id="directModels"><button id="directCatalog">Fetch direct provider model IDs</button><select id="availableModels" aria-label="Direct provider model IDs"></select><button id="addModel">Approve selected model</button></span></div>
<div id="customSettings"><label>Custom provider name</label><input id="customName" placeholder="my-provider"><label>Custom HTTPS API base URL</label><input id="url">
<label>Custom key environment variable</label><input id="keyEnv"></div>
<div id="freeSettings"><label><input type="checkbox" id="freeAccount"> I verified this direct provider account cannot incur charges</label>
<label id="autoLabel"><input type="checkbox" id="auto"> Discover chat models automatically on a verified free-only account</label><p class="muted" id="nvidiaAutoHint" hidden>Clear Model IDs for fully automatic selection. Existing manual IDs restrict routing even when automatic discovery is checked.</p></div>
<label><input type="checkbox" id="private"> Trust this provider with private project data</label><p class="muted">Saved per provider connection. Only enable for a provider you trust with conversation history, notes and files. No repeated chat confirmation is required. Revoke here at any time.</p>
<button id="checkRouting" type="button">Check agent eligibility</button><pre id="providerRoutingNotice" class="muted" style="white-space:pre-wrap"></pre><div id="providerSaveNotice" role="status" class="muted" style="padding:10px 0;white-space:pre-wrap;overflow-wrap:anywhere"></div><div class="form-footer"><span class="muted">Local settings · No account passwords</span><button id="testProvider">Test free connection</button><button class="primary" id="setup">Save & connect</button></div>
</div></div><details class="panel"><summary>Catalog & connection diagnostics</summary><p class="muted">Catalog lookup is optional and does not generate responses. A listing is not proof of free access on another provider.</p><button id="publicCatalog">Discover free model listings</button><pre id="catalogView" hidden></pre><pre id="providers">No provider check yet.</pre></details>
</div></div>
<div class="page" data-pane="integrations" hidden><div class="page-inner">
<h2>Integrations</h2><p class="page-intro">Reuse the existing local environment instead of entering credentials again. Discovery is local and does not send a model request.</p>
<div class="panel"><div class="row"><div><h3>Existing connections</h3><p class="muted">Detection does not prove authentication or tool access.</p></div><button id="scanIntegrations" class="primary">Scan local environment</button></div><div id="integrationCards"></div><p id="integrationNotice" class="muted"></p><label>Identity check (existing CLI login)</label><select id="integrationService"><option value="codex">Codex</option><option value="github">GitHub CLI</option><option value="vercel">Vercel CLI</option><option value="claude">Claude Code</option><option value="ssh-agent">SSH agent</option><option value="rtk">RTK version (not hook verification)</option></select><button id="checkIntegration">Check selected identity</button></div>
<div class="panel"><h3>VPS / SSH</h3><p class="muted">Found literal aliases in SSH configuration and simple SSH destinations in the selected original Codex transcript. No passwords, private keys or original command arguments are copied.</p><select id="integrationSSH" aria-label="Detected SSH destination"></select><button id="testSSH">Test selected SSH connection</button><p class="muted">Uses the existing OpenSSH login, known-host checks and a fixed remote marker. Original options such as a custom port or identity file are not recovered from history; use the existing alias when possible.</p></div>
<div class="panel"><h3>Native memory & instructions</h3><p class="muted">Read local memory and instructions without inference. Review content before adding it to a project or sending it to any model.</p><select id="integrationMemory" aria-label="Local memory source"></select><div class="row"><button id="previewMemory">Preview local file</button><button id="readNativeMemory">Read native thread memory</button></div><label>Local-only preview / reviewed excerpt</label><textarea id="memoryPreview" rows="10" placeholder="Select an existing memory source."></textarea><button id="useMemory">Append reviewed excerpt to current project notes</button><p class="muted">Project notes are included in eligible model prompts. Review for secrets and keep the provider privacy controls enabled. Native memory RPC may require a compatible CLI, an idle original thread and its configured tools.</p></div>
<div class="panel" id="executionPanel"><h3>Project access · local or VPS</h3><p class="muted">Link a workspace once. Send and Enter then use the agent in ordinary chat. Read only or Workspace in the composer controls each new message; Full access automatically runs ordinary inspection/build/test commands on the selected machine; other commands still ask for approval.</p><label>Execution target</label><select id="agentKind"><option value="local">Local project</option><option value="ssh">VPS via existing SSH alias</option></select><label id="agentTargetLabel" hidden>Existing SSH destination</label><select id="agentTarget" hidden></select><div id="agentManualRow" hidden><label>SSH host or user@host (only if not detected)</label><input id="agentManualTarget" placeholder="user@server"><label>SSH port (blank uses existing SSH configuration)</label><input id="agentPort" type="number" min="1" max="65535"></div><label>Absolute project directory on selected machine</label><input id="agentRoot" placeholder="/opt/my-project"><p id="sshSuggestion" class="muted"></p><label><input id="agentWrite" type="checkbox" checked> Allow project edits</label><label><input id="agentFull" type="checkbox"> Enable Full access on this machine (ordinary commands run automatically; sensitive/unknown commands require approval)</label><details><summary>Advanced command permissions</summary><label>Pre-approved exact commands (optional, one JSON argv array per line)</label><textarea id="agentCommands" rows="4" placeholder='["git","status","--short"]&#10;["python3","-m","unittest"]'></textarea><label><input id="agentAskCommands" type="checkbox" checked> Allow requests for additional commands (approve each in chat)</label><p class="muted">Pre-approved commands may run twice per message without another prompt until revoked. Commands are not sandboxed and run with your existing OS identity. Use a dedicated least-privilege account. Remote Python 3.9+, existing SSH authentication and verified host key required.</p></details><div class="row"><button id="saveAgentScope" class="primary">Review & save project access</button><button id="revokeAgentScope" class="ghost" hidden>Revoke access</button></div><p id="agentScopeStatus" role="status" class="muted"></p></div><div class="panel" id="codingToolsPanel"><h3>Code editing lab · Aider + local tools</h3><p class="muted">Experimental alternative to the chat agent. Select an existing linked local project and explicit files. Aider uses Studio's approved free/private or local routes, edits a disposable copy, and saves a patch for your review. Original files are not changed by the bridge. Optional isolated acceptance tests; no deployment.</p><div class="row"><button id="codingToolsScan">Detect installed tools</button><button id="codingBenchmark">Run live synthetic benchmark</button><button id="codingToolsFromChat">Copy task from chat</button></div><pre id="codingToolsStatus">Not checked. Optional tools must be installed separately.</pre><label>Existing project-relative files (one per line, up to 6)</label><textarea id="codingFiles" rows="3" placeholder="studio/ai.py&#10;tests/test_studio.py"></textarea><div class="row"><button id="codingDependencies">Find local Python imports</button></div><label>Read-only reference files (optional, one per line)</label><textarea id="codingReferences" rows="3" placeholder="studio/rubric.py&#10;studio/store.py&#10;studio/http_client.py"></textarea><p class="muted" id="codingDependencyNote">The import scanner suggests existing local dependencies without model requests. Review the list before sharing. Editable and reference files share a limit of 6 files and 48 KB.</p><label>Focused coding task</label><textarea id="codingTask" rows="4" maxlength="12000"></textarea><label>Optional trusted acceptance tests (test_*.py paths, one per line; not editable)</label><textarea id="codingTests" rows="2" placeholder="tests/test_feature.py"></textarea><p class="muted">If specified, tests run on the disposable candidate in a preinstalled network-disabled Docker image. Only selected source and tests enter the container; dependencies outside the selection are unavailable.</p><label><input id="codingIndependentReview" type="checkbox" checked> Independent semantic review (distinct eligible model, reserves two of six route attempts)</label><p class="muted">A model review may find contract or logic mistakes; it does not replace behavioral tests. If the review is unavailable or reports concerns, the proposal requires review.</p><button id="codingPropose" class="primary">Review & generate patch</button><label>Structural search pattern (ast-grep, local only)</label><input id="codingPattern" maxlength="500" placeholder="print($ARG)"><button id="codingSearch">Search selected files locally</button><label>Independent result / reviewable patch</label><textarea id="codingOutput" rows="12" readonly></textarea><details id="codingDiagnosticsPanel"><summary>Private model and Aider diagnostics (review before sharing)</summary><p class="muted">Bounded local excerpts may contain your source code. These are separate from the run report and are not sent back to a model automatically.</p><textarea id="codingDiagnostics" rows="12" readonly></textarea></details><p class="muted">Ruff checks newly introduced critical Python diagnostics if installed; Git checks the patch on a second disposable copy. Missing tools are reported, not counted as passed. Review any patch and run the project's own tests before applying it. External CLI tools are trusted local programs, not OS-sandboxed.</p></div><div class="panel"><h3>Independent agent tools</h3><p class="muted">Choose a fixed read-only operation yourself, or let a free model propose one. Every execution needs explicit approval. Tool results stay local until you review and attach them.</p><label>Tool task (optional free-model planning request)</label><textarea id="toolTask" rows="3" maxlength="6000"></textarea><label><input type="checkbox" id="toolPublic"> This planning request is public/synthetic data, or use an explicitly trusted provider.</label><div class="row"><button id="listTools">Refresh tools</button><button id="proposeTool">Propose using free model</button></div><label>Exact tool</label><select id="toolChoice"></select><label id="toolArgLabel" hidden>Relative project file path</label><input id="toolArg" hidden><label id="toolSSHLabel" hidden>Detected SSH target</label><select id="toolSSH" hidden></select><button id="executeTool" class="primary">Review & run selected tool</button><label>Local result (review/edit before sharing)</label><textarea id="toolOutput" rows="10"></textarea><button id="attachTool">Use reviewed result in chat composer</button></div><div class="panel"><h3>Detected MCP servers and skills</h3><button id="nativeMCPStatus">Read native Codex tool status</button><pre id="nativeMCPView" hidden></pre><pre id="integrationTools">Not scanned.</pre><p class="muted">Names only. Studio does not auto-run discovered MCP servers or expose their credentials to free models. Codex native turns use the native runtime and its existing configuration; hosted-only links may require separate authorization.</p></div>
</div></div>
<div class="page" data-pane="settings" hidden><div class="page-inner"><h2>Settings & quota</h2><p class="page-intro">Free mode is the default. Review privacy, context and premium allowance here.</p><div class="panel"><h3>Independent self-repair</h3><p class="muted">Diagnose locally, prepare a separate repair candidate, review its diff, run unchanged tests in isolated Docker, then activate or roll back. The original installation is preserved.</p><button id="openSelfRepair">Open Self-Repair</button></div><div class="panel"><h3>Conversation settings</h3><label><input id="stream" type="checkbox" checked> Stream live preview for compatible APIs (uncheck if a provider does not support streaming)</label>
<div><div><label><input id="autoQuota" type="checkbox"> Refresh stale Codex quota via official CLI when premium routing is enabled</label><label>Conversation context</label><select id="contextMode"><option value="compact">Compact · 8k characters</option><option value="balanced" selected>Balanced · 24k characters</option><option value="extended">Extended · up to 100k characters</option></select><button id="contextPreview">Check context size</button><p id="contextStats" class="muted"></p></div>
<div><label><input id="public" type="checkbox"> This conversation contains only public or synthetic data</label><p class="muted">Optional temporary permission for the current conversation. For normal private work, save trust for the chosen connection in Providers instead.</p></div></div>
</div><details open class="panel"><summary>Quota and premium permission</summary><button id="quota">Read saved quota</button><button id="liveQuota">Read official Codex quota</button>
<label>Weekly remaining %</label><input id="weekly" type="number" min="0" max="100">
<label>Five-hour remaining %</label><input id="fiveHour" type="number" min="0" max="100">
<label>Days until weekly reset</label><input id="days" type="number" step=".1" min=".01" max="7">
<button id="manualQuota">Save manual reading</button>
<pre id="quotaView">Not checked.</pre>
<label><input id="freeOnly" type="checkbox"> Lock Studio to free/local models</label>
<fieldset id="premiumAllowance"><label>Premium invocations allowed in this Studio process (0–5)</label><input id="calls" type="number" value="0" min="0" max="5">
<button id="grant">Authorize allowance</button></fieldset><p class="muted">Call count is not a dollar cap. Configure provider spending limits separately. Free mode never uses premium calls.</p></details>
</div></div>
</section></main><footer id="usageBar"><button id="usageToggle" aria-expanded="false">◫ Usage & limits</button><span id="usageSummary" class="muted">Today (UTC) · no usage loaded</span><span class="spacer"></span><span id="quotaSummary" class="muted"></span><button class="ghost" id="usageRefresh">Refresh</button></footer><section id="usageDrawer" aria-label="Usage and rate limits" hidden><div class="usageHead"><div><h2>Usage & limits</h2><p class="muted">Account capacity and local inference attempts · UTC day · snapshots may lag</p></div><div class="row"><button id="readORBalance">OpenRouter ↻</button><button id="readCFBalance">Cloudflare ↻</button><button id="readCodexBalance">Codex ↻</button><button id="usageClose" class="ghost">Close ×</button></div></div><div id="usageCards"></div><p id="usageNotice" class="muted" role="status"></p><div class="usageTableWrap"><table id="usageTable"><thead><tr><th>Provider / connection</th><th>Model</th><th>Calls</th><th>Reported input / output</th><th>Remaining / reset (last report)</th></tr></thead><tbody id="usageRows"></tbody></table></div><p class="muted usageNote">Calls are local attempts, not account-wide usage. Tokens are only those reported by the provider. Shared quotas are not summed. No reported balance means unknown, not unlimited.</p></section>
<script>
"use strict";
const $=id=>document.getElementById(id);
const token=location.hash.slice(1);
let selected="", plan="", busy=false, nativeCursor=null, nativeQuery=null, chats=[], page="chat", chatTitle="Welcome to Economy Studio", chatOrigin="", providerConfigs=new Map();
function updateHeader(){document.body.dataset.page=page;$("chatInfo").hidden=page!=="chat"||!selected;const titles={projects:"Project & changes",imports:"Import history",providers:"Model providers",integrations:"Integrations",settings:"Settings & quota"};$("title").textContent=page==="chat"?chatTitle:titles[page];$("origin").textContent=page==="chat"?chatOrigin:"";}
function navigate(name){if(name==="projects"&&page==="chat")$("projectTask").value=$("task").value;if(name==="chat"&&page==="projects"&&$("projectTask").value)$("task").value=$("projectTask").value;page=name;updateHeader();if(name==="integrations"&&!busy){scanIntegrations().catch(e=>{$("integrationNotice").textContent=e.message;});}document.querySelectorAll("[data-pane]").forEach(el=>el.hidden=el.dataset.pane!==name);document.querySelectorAll("[data-page]").forEach(el=>{if(el.dataset.page===name)el.setAttribute("aria-current","page");else el.removeAttribute("aria-current");});$("sidebar").classList.remove("mobile-open");}
function isBranch(c){return c.source==="Studio"&&/\(edited\)\s*$/i.test(c.title);}
function displayTitle(c){const base=c.title.replace(/(?:\s*\(edited\))+\s*$/i,"");return isBranch(c)?base+" · Edited branch · "+c.id.slice(0,5):c.title;}
function visibleChat(c){return !isBranch(c)||$("showBranches").checked||c.id===selected;}
function renderChats(){
 const list=$("chatList");list.replaceChildren();$("chatCount").textContent="("+chats.filter(c=>!isBranch(c)).length+(chats.some(isBranch)?" + "+chats.filter(isBranch).length+" branches":"")+")";const q=$("chatSearch").value.toLowerCase();const groups=new Map();
 for(const c of chats){
  if(!visibleChat(c))continue;
  if(![c.title,c.source,c.account,c.root].join(" ").toLowerCase().includes(q))continue;
  const key=isBranch(c)?"Edited branches":c.source+" / "+c.account;
  if(!groups.has(key))groups.set(key,new Map());
  const projects=groups.get(key),root=c.root||"No workspace";
  if(!projects.has(root))projects.set(root,[]);projects.get(root).push(c);
 }
 for(const [key,projects] of groups){
  const heading=document.createElement("div");heading.className="chatgroup";heading.textContent=key;list.append(heading);
  for(const [root,items] of projects){
   const folder=document.createElement("div");folder.className="chatproject";folder.textContent="▱ "+(root.split(/[\\/]/).filter(Boolean).pop()||root);folder.title=root;list.append(folder);
   for(const c of items){
    const b=document.createElement("button");b.className="chatitem"+(c.id===selected?" active":"");b.title=c.title;
    const dot=document.createElement("span");dot.className="chatdot";dot.textContent="◌";
    const text=document.createElement("span");text.className="chattext";text.dir="auto";text.textContent=displayTitle(c);b.append(dot,text);
    b.onclick=async()=>{if(busy||queueWorking||queueSubmitting)return;try{$("conversation").value=c.id;await load(c.id);navigate("chat");status("Ready.");}catch(e){status(e.message);}};list.append(b);
   }
  }
 }
}
function showDiff(diff){const el=$("diff");el.replaceChildren();for(const line of diff.split("\n")){const span=document.createElement("span");span.className=line.startsWith("+++")||line.startsWith("---")?"":line.startsWith("+")?"diff-add":line.startsWith("-")?"diff-del":line.startsWith("@@")?"diff-hunk":"";span.textContent=line||" ";el.append(span);}}
document.querySelectorAll("[data-page]").forEach(b=>b.onclick=()=>navigate(b.dataset.page));
$("chatSearch").oninput=renderChats;$("showBranches").onchange=()=>{fillConversationSelect(selected);renderChats();};$("mobileMenu").onclick=()=>$("sidebar").classList.toggle("mobile-open");
let profileRows=[], vaultReady=false, providerDirectory=new Map();
let preferenceQueue=Promise.resolve();
function persist(values){preferenceQueue=preferenceQueue.then(()=>api("save-preferences",{values})).catch(e=>{status("Preferences not saved: "+e.message);});return preferenceQueue;}
$("theme").onclick=async()=>{const t=document.documentElement.dataset.theme==="light"?"dark":"light";document.documentElement.dataset.theme=t;await persist({theme:t});};
function showUsage(open){$("usageDrawer").hidden=!open;$("usageToggle").setAttribute("aria-expanded",String(open));}
function renderRouting(){
 const locked=$("freeOnly").checked, projectAgent=!!linkedScope&&agentAccess!=="none";
 $("mode").disabled=locked;
 $("mode").title=locked?"Turn off the free-only lock to select Smart or Quality.":projectAgent?"Smart and Quality apply in Project & changes. Send in this linked chat uses the free project agent.":"Model routing mode";
 $("routeLabel").textContent=locked?(projectAgent?"Free agent · locked":"Free only · locked"):projectAgent?"Free project agent":$("mode").selectedOptions[0].textContent;
 $("quickFreeLock").textContent=locked?"Free-only lock on":"Free-only lock off";
 $("quickFreeLock").setAttribute("aria-pressed",String(locked));
 $("openSmartProject").hidden=locked||!projectAgent||linkedScope.kind!=="local"||$("mode").value==="free";
 $("send").title=projectAgent?"Send with the free workspace agent":"Send with the selected routing mode";
}
function applyPreferences(p){
 document.documentElement.dataset.theme=p.theme;$("freeOnly").checked=p.free_only;
 $("mode").value=p.free_only?"free":p.mode;renderRouting();
 $("premiumAllowance").disabled=p.free_only;$("codexSupervisor").disabled=p.free_only;
 if(p.free_only)$("codexSupervisor").checked=false;
 $("contextMode").value=p.context;$("stream").checked=p.stream;$("autoQuota").checked=p.auto_quota;
 $("autoQuota").disabled=p.free_only;showUsage(p.usage_open);
}
async function setFreeLock(enabled){
 $("freeOnly").disabled=$("quickFreeLock").disabled=true;
 $("freeOnly").checked=enabled;renderRouting();
 if(enabled){$("premiumAllowance").disabled=true;$("codexSupervisor").disabled=true;}
 try{await preferenceQueue;const p=await api("save-preferences",{values:{free_only:enabled}});applyPreferences(p);const info=await api("list");setBudget(info.premium);}
 catch(e){applyPreferences(await api("preferences"));status(e.message);}
 finally{$("freeOnly").disabled=$("quickFreeLock").disabled=false;}
}
$("freeOnly").onchange=()=>setFreeLock($("freeOnly").checked);
$("quickFreeLock").onclick=()=>setFreeLock(!$("freeOnly").checked);
$("usageToggle").onclick=async()=>{const open=$("usageDrawer").hidden;showUsage(open);await persist({usage_open:open});if(open)await refreshUsage();};
$("usageClose").onclick=async()=>{showUsage(false);await persist({usage_open:false});};
for(const [id,key] of [["contextMode","context"],["stream","stream"],["autoQuota","auto_quota"]])$(id).addEventListener("change",()=>persist({[key]:$(id).type==="checkbox"?$(id).checked:$(id).value}));
$("welcomeProviders").onclick=()=>navigate("providers");$("welcomeImport").onclick=()=>navigate("imports");$("welcomeProject").onclick=()=>navigate("projects");$("welcomeNew").onclick=()=>$("new").click();
$("mode").onchange=()=>{renderRouting();persist({mode:$("mode").value});if(linkedScope&&agentAccess!=="none"&&$("mode").value!=="free")status("Mode saved for Project & changes. Send uses the free project agent.");};
$("task").addEventListener("keydown",e=>{
 if(e.key!=="Enter"||e.isComposing||e.keyCode===229)return;
 if(e.ctrlKey||e.metaKey){
  e.preventDefault();
  const t=e.currentTarget;t.setRangeText("\n",t.selectionStart,t.selectionEnd,"end");t.dispatchEvent(new Event("input",{bubbles:true}));return;
 }
 if(e.shiftKey||e.altKey)return;
 e.preventDefault();
 if(!e.repeat&&!busy&&!queueSubmitting&&!$("send").disabled)$("send").click();
});

let linkedScope=null,agentScopeChat="",agentApprovalPending=null,agentAccess="none",accessSaving=false,sshProfiles=[],requestedAccess="",failedQueueJob=null;
let stopJob=null;
let attachments=[],pendingTask="",queueWorking=false,queueSubmitting=false,queuePollBusy=false,queueRevision=-1,queueChat="",queueLast="",queueTimer=null,attachmentReading=false;
function updateLength(){const n=Array.from($("task").value).length;$("messageLength").textContent=n.toLocaleString()+" / 80,000 characters";$("task").title=$("messageLength").textContent+" · Enter to send · Ctrl / Cmd + Enter for a new line";$("task").classList.toggle("overLimit",n>80000);}
$("task").addEventListener("input",updateLength);
function renderAttachments(){const list=$("attachmentList");list.replaceChildren();attachments.forEach((f,i)=>{const chip=document.createElement("span");chip.className="attachmentChip";chip.textContent=f.name;const b=document.createElement("button");b.textContent="×";b.onclick=()=>{attachments.splice(i,1);renderAttachments();};chip.append(b);list.append(chip);});}
$("attach").onclick=()=>$("attachmentInput").click();
$("attachmentInput").onchange=async()=>{attachmentReading=true;try{for(const file of $("attachmentInput").files){if(attachments.length>=5)throw Error("At most five attachments.");const image=["image/png","image/jpeg"].includes(file.type);if(image){if(file.size>1000000||attachments.some(f=>f.image))throw Error("At most one PNG/JPEG under 1 MB.");const data=await new Promise((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result);reader.onerror=reject;reader.readAsDataURL(file);});attachments.push({name:file.name,image:data});}else{if(file.size>100000||!/\.(txt|md|csv|json|py|js|ts|html|css|xml|log|ya?ml|sql|sh)$/i.test(file.name))throw Error("Only UTF-8 text/code files under 100 KB or PNG/JPEG are supported.");const value=new TextDecoder("utf-8",{fatal:true}).decode(await file.arrayBuffer());if(value.includes("\0"))throw Error("Binary files are not supported.");attachments.push({name:file.name,text:value});}}}catch(e){$("chatError").hidden=false;$("chatError").textContent=e.message;}finally{attachmentReading=false;$("attachmentInput").value="";renderAttachments();}};
function status(text){$("status").textContent=text;$("status").title=text;$("chatStatus").textContent=text;$("status").classList.toggle("error",/failed|not installed|not found|no supported|error|unavailable|rejected/i.test(text));}
function lines(id){return $(id).value.split(/\r?\n/).map(x=>x.trim()).filter(Boolean);}
async function api(action,data={}){
 const response=await fetch("/api",{method:"POST",headers:{"Content-Type":"application/json","X-Economy-Token":token},body:JSON.stringify({action,...data}),cache:"no-store"});
 const value=await response.json();if(!response.ok)throw Error(value.error||"Request failed");return value;
}
function setBudget(n){$("budget").textContent=$("freeOnly").checked?"Free-only lock":"Premium calls: "+n;}
function fillConversationSelect(preferred=selected){
 const select=$("conversation");select.replaceChildren();
 const placeholder=document.createElement("option");placeholder.value="";placeholder.textContent="Select a conversation";select.append(placeholder);
 const groups=new Map();
 for(const chat of chats){
  if(!visibleChat(chat)&&chat.id!==preferred)continue;
  const key=isBranch(chat)?"Edited branches":chat.source+" / "+chat.account;
  if(!groups.has(key)){const group=document.createElement("optgroup");group.label=key;groups.set(key,group);select.append(group);}
  const opt=document.createElement("option");opt.value=chat.id;const title=displayTitle(chat);opt.textContent=title.length>85?title.slice(0,82)+"…":title;opt.title=title;groups.get(key).append(opt);
 }
 select.value=preferred;
}
async function refresh(preferred=selected){
 const result=await api("list");setBudget(result.premium);chats=result.chats;selected=preferred;
 fillConversationSelect(preferred);selected=$("conversation").value;
 if(selected)await load(selected,false);else {clearChat();await persist({last_chat:""});}renderChats();
}
function clearNativeContext(){const t=$("nativeContextText");t.value="";t.hidden=true;delete t.dataset.token;delete t.dataset.chat;$("transferNativeContext").hidden=true;$("nativeContextStatus").textContent="";}
function clearChat(){
 requestedAccess="";failedQueueJob=null;stopJob=null;$("stopChat").hidden=true;$("failedBar").hidden=true;$("failedTechnical").hidden=true;
 clearNativeContext();$("nativeContextControls").hidden=true;linkedScope=null;agentScopeChat="";renderAgentScope(null,"none",true);
 ++loadGeneration;selected="";queueChat="";$("chatQueue").hidden=true;plan="";$("historyBar").hidden=true;$("welcome").hidden=false;$("transcript").hidden=true;$("composer").hidden=true;chatTitle="Welcome to Economy Studio";chatOrigin="";updateHeader();
 $("root").value="";$("notes").value="";$("transcript").replaceChildren();$("public").checked=false;
 $("diff").hidden=true;$("apply").hidden=true;$("nativeInfo").textContent="";$("handoff").hidden=true;$("copyHandoff").hidden=true;$("queueHandoff").hidden=true;$("savedPlans").replaceChildren();
}
// Deliberately small Markdown subset. Never interpret HTML, execute scripts,
// fetch remote images, or create navigable links from untrusted model text.
function element(tag,text){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;return e;}
function direction(node,text){node.dir=/[\u0600-\u06ff\u0750-\u077f\u08a0-\u08ff]/.test(text)&&/^[^A-Za-z]*[\u0600-\u06ff\u0750-\u077f\u08a0-\u08ff]/.test(text)?"rtl":"auto";return node;}
async function copyText(button,text){try{await navigator.clipboard.writeText(text);button.textContent="Copied";}catch(e){const area=element("textarea");area.value=text;document.body.append(area);area.select();const ok=document.execCommand("copy");area.remove();button.textContent=ok?"Copied":"Select text to copy";}}
function inlineMarkdown(node,text,depth=0){
 if(depth>3){node.append(document.createTextNode(text));return;}
 const pattern=/(\x60[^\x60\n]+\x60|\*\*[^*\n]+\*\*|__[^_\n]+__|~~[^~\n]+~~|\*[^*\n]+\*|\[[^\]\n]+\]\([^\s)\n]+\))/g;
 let at=0;
 for(const match of text.matchAll(pattern)){
  const token=match[0];node.append(document.createTextNode(text.slice(at,match.index)));let e;
  if(token[0]==="\x60"){e=element("code",token.slice(1,-1));e.dir="ltr";}
  else if(token.startsWith("**")||token.startsWith("__")){e=element("strong");inlineMarkdown(e,token.slice(2,-2),depth+1);}
  else if(token.startsWith("~~")){e=element("del",token.slice(2,-2));}
  else if(token[0]==="*"){e=element("em",token.slice(1,-1));}
  else{const link=token.match(/^\[([^\]]+)\]\(([^)]+)\)$/);e=element("span",link?link[1]+" ("+link[2]+")":token);e.className="mdLink";}
  node.append(e);at=match.index+token.length;
 }
 node.append(document.createTextNode(text.slice(at)));
}
function renderMarkdown(target,value){
 const lines=String(value||"").replace(/\r\n?/g,"\n").split("\n");let i=0;
 const listRE=/^\s*(?:(\d{1,6}|[\u06f0-\u06f9\u0660-\u0669]{1,6})[.)]|([-+*]))\s+(.+)$/;
 const headingRE=/^\s{0,3}(#{1,6})\s+(.+)$/;
 const fenceRE=/^\s{0,3}\x60{3,}([^\x60]*)$/;
 const ruleRE=/^\s{0,3}(?:-{3,}|\*{3,}|_{3,})\s*$/;
 const tableSep=/^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?\s*$/;
 const cells=line=>line.trim().replace(/^\||\|$/g,"").split("|").map(x=>x.trim());
 const blockStart=(line,n)=>fenceRE.test(line)||headingRE.test(line)||ruleRE.test(line)||listRE.test(line)||/^\s*>/.test(line)||(line.includes("|")&&tableSep.test(lines[n+1]||""));
 while(i<lines.length){
  const line=lines[i];if(!line.trim()){i++;continue;}
  const fence=line.match(fenceRE);
  if(fence){const code=[];i++;while(i<lines.length&&!/^\s{0,3}\x60{3,}\s*$/.test(lines[i]))code.push(lines[i++]);if(i<lines.length)i++;const frame=element("div");frame.className="codeFrame";const top=element("div");top.className="codeTop";top.append(element("span",fence[1].trim().slice(0,40)||"Code"));const button=element("button","Copy code");button.className="ghost";button.onclick=()=>copyText(button,code.join("\n"));top.append(button);const pre=element("pre");pre.dir="ltr";pre.append(element("code",code.join("\n")));frame.append(top,pre);target.append(frame);continue;}
  const heading=line.match(headingRE);if(heading){const h=direction(element("h"+heading[1].length),heading[2]);inlineMarkdown(h,heading[2]);target.append(h);i++;continue;}
  if(ruleRE.test(line)){target.append(element("hr"));i++;continue;}
  if(line.includes("|")&&tableSep.test(lines[i+1]||"")){const header=cells(line);i+=2;const wrap=element("div");wrap.className="mdTableWrap";const table=direction(element("table"),line);table.className="mdTable";const thead=element("thead"),tr=element("tr");for(const cell of header){const th=direction(element("th"),cell);inlineMarkdown(th,cell);tr.append(th);}thead.append(tr);table.append(thead);const body=element("tbody");while(i<lines.length&&lines[i].includes("|")&&lines[i].trim()){const row=element("tr");for(const cell of cells(lines[i++])){const td=direction(element("td"),cell);inlineMarkdown(td,cell);row.append(td);}body.append(row);}table.append(body);wrap.append(table);target.append(wrap);continue;}
  const list=line.match(listRE);
  if(list){const ordered=!!list[1],el=direction(element(ordered?"ol":"ul"),list[3]);if(ordered){const n=Number(list[1].replace(/[\u06f0-\u06f9]/g,c=>String(c.charCodeAt(0)-0x6f0)).replace(/[\u0660-\u0669]/g,c=>String(c.charCodeAt(0)-0x660)));if(n>0)el.start=n;}
   while(i<lines.length){const match=lines[i].match(listRE);if(!match||!!match[1]!==ordered)break;i++;let text=match[3];while(i<lines.length&&/^\s{2,}\S/.test(lines[i])&&!blockStart(lines[i],i))text+="\n"+lines[i++].trim();const li=direction(element("li"),text);inlineMarkdown(li,text);el.append(li);}target.append(el);continue;}
  if(/^\s*>/.test(line)){const quoted=[];while(i<lines.length&&/^\s*>/.test(lines[i]))quoted.push(lines[i++].replace(/^\s*>\s?/,""));const text=quoted.join("\n"),q=direction(element("blockquote"),text);inlineMarkdown(q,text);target.append(q);continue;}
  const paragraph=[lines[i++]];while(i<lines.length&&lines[i].trim()&&!blockStart(lines[i],i))paragraph.push(lines[i++]);const text=paragraph.join("\n"),p=direction(element("p"),text);inlineMarkdown(p,text);target.append(p);
 }
}
function showMessage(m,source,index){
 const div=document.createElement("div");div.className="message "+(m.role==="user"?"user":"assistant");
 const meta=element("div");meta.className="meta";const avatar=element("span",m.role==="user"?"U":"✧");avatar.className="messageAvatar";avatar.setAttribute("aria-hidden","true");const role=element("span",(m.role==="user"?"You":"Assistant")+" · "+source);role.className="messageRole";meta.append(avatar,role);if(m.model){const model=element("span",m.model);model.className="messageModel";meta.append(model);}
 const content=element("div");content.className="bodytext";renderMarkdown(content,m.text);div.append(meta,content);
 const tools=document.createElement("div");tools.className="messageTools";
 const copy=element("button","Copy");copy.className="ghost";copy.onclick=()=>copyText(copy,m.text);tools.append(copy);
 if(m.role==="user"&&Number.isInteger(index)){const edit=document.createElement("button");edit.className="ghost";edit.textContent="Edit · branch";edit.dataset.editBranch="true";edit.disabled=queueWorking||queueSubmitting;edit.onclick=async()=>{if(busy||queueWorking||queueSubmitting||!confirm("Create an edited branch? The original conversation remains unchanged."))return;try{const r=await api("fork-message",{id:current(),index});await refresh(r.id);await load(r.id);$("task").value=m.text;updateLength();navigate("chat");$("task").focus();status("Edited branch created. Review and send your revised message.");}catch(e){status(e.message);}};tools.append(edit);}
 div.append(tools);$("transcript").append(div);
}
let historyBefore=null,historyTotal=0,historyShown=0,loadGeneration=0;
function coverage(c){
 historyBefore=c.before;historyTotal=c.total;
 $("historyCoverage").textContent=historyShown+" / "+historyTotal+" locally retained messages · "+c.native_count+" native · "+c.studio_count+" Studio"+(c.partial?" · Partial source history":"");
 $("olderMessages").hidden=historyBefore===null;
}
let syncPromise=null, lastSync=0, lastSyncChat="", syncDelay=1500, loadingChat=0, uiReady=false;
function syncOnReturn(){
 if(!uiReady||loadingChat||syncPromise||busy||queueWorking||queueSubmitting||page!=="chat"||!selected||document.hidden||(lastSyncChat===selected&&Date.now()-lastSync<syncDelay))return;
 const id=selected,c=chats.find(x=>x.id===id);if(!c||!["Codex","Claude Code"].includes(c.source))return;
 lastSync=Date.now();lastSyncChat=id;syncDelay=1500;const gen=loadGeneration;
 syncPromise=(async()=>{try{const r=await api("sync-native-local",{id});if(r.official)syncDelay=45000;if(selected!==id||gen!==loadGeneration||page!=="chat")return;if(r.changed){await load(id,false);$("syncState").textContent=r.source;}else $("syncState").textContent=r.source;}catch(e){if(selected===id&&page==="chat")$("syncState").textContent="Automatic sync unavailable; cached history kept.";}finally{syncPromise=null;}})();
}
window.addEventListener("focus",syncOnReturn);document.addEventListener("visibilitychange",()=>{if(!document.hidden)syncOnReturn();});
window.setInterval(syncOnReturn,12000);
async function load(id,reset=true){
 loadingChat++;
 try{
 const gen=++loadGeneration;
 const c=await api("get-page",{id});
 if(gen!==loadGeneration)return;
selected=id;fillConversationSelect(id);$("welcome").hidden=true;$("transcript").hidden=false;$("composer").hidden=false;renderChats();
 chatTitle=displayTitle(c);chatOrigin=(isBranch(c)?"Edited snapshot · not linked to live Codex":c.source+" / "+c.account)+(c.partial?" · Partial import":"")+" · New messages stay in Studio";updateHeader();
 $("root").value=c.root;$("notes").value=c.notes;
 $("sendNative").hidden=c.source!=="Codex";$("nativeContextControls").hidden=c.source!=="Codex";if(reset||$("nativeContextText").dataset.chat!==id){clearNativeContext();}renderAgentScope(c.execution_scope||null,c.execution_access||"none",reset||agentScopeChat!==id,c.root);agentScopeChat=id;if(reset){requestedAccess="";failedQueueJob=null;$("failedBar").hidden=true;$("failedTechnical").hidden=true;$("codexSupervisor").checked=false;$("projectWorkflowStatus").hidden=true;$("projectWorkflowStatus").textContent="";$("syncState").textContent="";$("chatInfo").open=false;$("nativeResult").hidden=true;$("memoryPreview").value="";$("nativeMCPView").hidden=true;$("nativeMCPView").textContent="";$("toolOutput").value="";$("toolTask").value="";toolNonce="";toolPlanChat="";$("queueHandoff").hidden=true;$("public").checked=false;attachments=[];renderAttachments();$("chatError").hidden=true;$("task").value="";$("projectTask").value="";$("files").value="";$("newFiles").value="";$("tests").value="";$("suggestions").replaceChildren();$("filePreview").hidden=true;$("filePreview").textContent="";$("nativeInfo").textContent="";$("handoff").hidden=true;$("copyHandoff").hidden=true;plan="";$("diff").hidden=true;$("apply").hidden=true;}
  $("historyBar").hidden=false;$("transcript").replaceChildren();for(const m of c.items)showMessage(m,m.origin,m.index);historyShown=c.items.length;coverage(c);
 pendingTask=c.pending||"";$("retryMessage").hidden=(!!linkedScope&&agentAccess!=="none")||!pendingTask||queueWorking;$("refreshChatHistory").hidden=!["Codex","Claude Code"].includes(c.source);updateLength();
 $("transcript").scrollTop=$("transcript").scrollHeight;
 await refreshWorkflowCheckpoint(id);
 const plans=await api("plans",{id});$("savedPlans").replaceChildren();for(const p of plans.plans){const opt=document.createElement("option");opt.value=p.id;opt.textContent=(p.applied?"Applied · ":"Pending · ")+p.files.join(", ");$("savedPlans").append(opt);}
 await persist({last_chat:id});
 if(reset&&!queueWorking&&c.source==="Codex"&&/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i.test(c.native_id)&&!busy){
  $("historyCoverage").textContent+=" · checking original…";
  try{const r=await api("refresh-native",{id,official:true});if(gen===loadGeneration&&selected===id){await load(id,false);$("historyCoverage").textContent+=" · "+r.source;}}catch(e){if(gen===loadGeneration&&selected===id)$("historyCoverage").textContent+=" · refresh unavailable (cached)";}
 }
 }finally{loadingChat--;}
}
$("chatPrivacySettings").onclick=()=>{$("chatInfo").open=false;navigate("providers");};
function current(){if(!selected)throw Error("Create or select a conversation on the left first.");return selected;}

function route(){return {id:current(),mode:$("freeOnly").checked?"free":$("mode").value,public:$("public").checked,live_quota:$("autoQuota").checked,context_mode:$("contextMode").value};}
function bind(id,fn){
 $(id).dataset.queueLock="true";
 $(id).addEventListener("click",async()=>{
  if(busy||queueWorking||queueSubmitting)return;busy=true;const buttons=Array.from(document.querySelectorAll("button"));buttons.forEach(b=>{if(b.id!=="nativeStop"&&b.id!=="projectStop"&&b.id!=="agentStop"&&b.id!=="agentApprove"&&b.id!=="agentDeny"&&b.id!=="theme"&&!b.dataset.page)b.disabled=true;});
  try{if(syncPromise)await syncPromise;status("Working…");await fn();}catch(e){status(e.message||"Operation failed");}
  finally{busy=false;buttons.forEach(b=>b.disabled=false);$("nativeMore").disabled=!nativeCursor;if(["plan","profileAdd","profileUse","profileRemove","setup","connectKey","forgetKey","exchangeOR"].includes(id))await refreshUsage();}
 });
}
$("conversation").addEventListener("change",async()=>{if(busy||queueWorking||queueSubmitting){$("conversation").value=selected;return;}try{const wanted=$("conversation").value;navigate("chat");if(wanted===selected)return;if(syncPromise)await syncPromise;if(wanted)await load(wanted);else {clearChat();await persist({last_chat:""});}renderChats();if(page==="chat")status("Ready.");}catch(e){status(e.message);}});
bind("new",async()=>{const title=prompt("Conversation title","New conversation");if(title===null){status("Cancelled.");return;}const r=await api("new",{title});await refresh(r.id);await load(r.id);navigate("chat");status("New conversation ready.");});
bind("refresh",async()=>{await refresh();status("Conversation list refreshed.");});
bind("remove",async()=>{const id=current();if(!confirm("Delete only this local Studio copy and its new messages? Original provider history is untouched.")){status("Cancelled.");return;}await api("delete",{id,confirm:true});await refresh("");status("Local copy deleted.");});
async function scan(source){
 const account=$("account").value,directory=$("scanPath").value, reasons={};
 let offset=0, imported=0, skipped=0, partial=0, checked=0,total=0,indexed=0,capped=false;const identities=new Set();
 do {
  const r=await api("scan",{source,account,directory,offset,limit:60});
  for(const id of r.identities||[])identities.add(id);
  imported+=r.imported;skipped+=r.skipped;partial+=r.partial||0;checked+=r.selected;total=r.total;indexed=r.indexed||0;capped=capped||r.scan_capped;
  for(const [k,v] of Object.entries(r.reasons||{}))reasons[k]=(reasons[k]||0)+v;
  offset=r.next_offset;
  $("scanReport").textContent=checked+" / "+total+" files checked · "+imported+" imported/refreshed · "+skipped+" skipped";
  status("Scanning "+source+" history: "+checked+" / "+total+" files");
 }while(offset!==null&&offset!==undefined);
 let recovered=0,projectionStatus="not applicable";
 if(source==="Codex"){let projectionOffset=0;do{const p=await api("recover-projection",{account,directory,offset:projectionOffset});recovered+=p.recovered;projectionStatus=p.status;projectionOffset=p.next_offset;status("Reading local SQLite history · "+recovered+" additional conversations");}while(projectionOffset!==null&&projectionOffset!==undefined);}
 await refresh();
 const summary="Imported/refreshed "+imported+" rollout files; skipped "+skipped+". Checked "+checked+" / "+total+" files. "+partial+" partial transcripts."+(source==="Codex"?" Native title index: "+indexed+" entries.":"")+(capped?" Safety enumeration limit reached.":"");
 $("scanReport").textContent=summary+(skipped?" Reasons: "+Object.entries(reasons).map(([k,v])=>k+": "+v).join("; ")+".":"")+" Distinct rollout thread IDs: "+identities.size+". SQLite recovery: "+recovered+" ("+projectionStatus+"). Local chat list: "+chats.length+". Rescan if native files changed during import.";
 if(source==="Codex")await inspectCatalog();
 status(summary+" Distinct rollout IDs: "+identities.size+". SQLite recovered: "+recovered+". Visible chats: "+chats.length+"."+((imported||recovered)?" Select a conversation on the left.":" Check the original app or sessions directory; local files are required."));
}
async function inspectCatalog(){
 const r=await api("codex-catalog",{account:$("account").value,directory:$("scanPath").value});
 $("catalogCoverage").textContent=r.unique_imported+" distinct readable imports for this label · "+r.catalog_count+" native catalog IDs · "+r.matched+" matched · "+r.missing_count+" without imported text. State DB: "+r.state_status+" ("+r.state_count+" entries).";
 const select=$("missingThread");select.replaceChildren();
 for(const entry of r.missing){const option=document.createElement("option");option.value=entry.id;option.textContent=entry.title+(entry.archived?" · archived":"");select.append(option);}
 $("missingCatalog").hidden=!r.missing.length;
}
bind("inspectCatalog",async()=>{await inspectCatalog();status("Native catalog inspected (read only).");});
bind("recoverOfficial",async()=>{if(!$("missingThread").value)throw Error("Select an indexed thread.");const r=await api("codex-import",{native_id:$("missingThread").value,account:$("account").value});await refresh(r.id);await inspectCatalog();await load(r.id);navigate("chat");status("Original thread read via Codex CLI.");});
bind("repairHistory",async()=>{const r=await api("repair-history");await refresh();await inspectCatalog();status("Repaired "+r.repaired+" original chats; "+r.cached_only+" cached-only. "+r.visible+" visible conversations. Studio messages and notes preserved. Repair only refreshes existing copies; scan all discovers additional ones.");});
bind("scanCodex",()=>scan("Codex"));bind("scanClaude",()=>scan("Claude Code"));
async function nativePage(more){
 if(!more){nativeCursor=null;nativeQuery={search:$("nativeSearch").value.trim(),archived:$("archived").checked};$("nativeList").replaceChildren();}
 if(more&&!nativeCursor)return;
 let r;try{r=await api("codex-list",{...nativeQuery,cursor:more?nativeCursor:null});}catch(e){throw Error(e.message+" Use Codex files above to import local sessions without the CLI.");}
 const known=new Set(Array.from($("nativeList").options).map(o=>o.value));
 for(const t of r.threads){if(known.has(t.id))continue;const o=document.createElement("option");o.value=t.id;o.textContent=t.title;$("nativeList").append(o);known.add(t.id);}
 nativeCursor=r.next_cursor||null;
 status("Loaded "+$("nativeList").options.length+" local threads"+(nativeCursor?". More available.":". No further page reported.")+" Verify the account label before importing.");
}
bind("officialList",()=>nativePage(false));bind("nativeMore",()=>nativePage(true));
bind("officialImport",async()=>{if(!$("nativeList").value)throw Error("Select an official thread.");const r=await api("codex-import",{native_id:$("nativeList").value,account:$("account").value});await refresh(r.id);await load(r.id);navigate("chat");status("Official thread imported as a local copy.");});
bind("importExport",async()=>{const r=await api("import",{source:$("exportSource").value,path:$("exportPath").value,account:$("account").value});await refresh();status("Imported/refreshed "+r.imported+" conversations.");});
bind("contextPreview",async()=>{const r=await api("context-preview",{id:current(),task:$("task").value,context_mode:$("contextMode").value});$("contextStats").textContent=r.characters+" characters / "+r.budget+" budget · "+r.selected_messages+" of "+r.history_messages+" history messages selected. Character counts are not token counts.";status("Context preview calculated locally.");});
bind("refreshNative",async()=>{const id=current();const r=await api("refresh-native",{id});await load(id,false);status("Original refreshed: "+r.imported+" source messages; retained "+r.studio_turns+" Studio turns.");});
bind("saveWorkspace",async()=>{await api("update",{id:current(),root:$("root").value,notes:$("notes").value});await refresh();status("Workspace and notes saved.");});
bind("native",async()=>{const r=await api("native",{id:current()});$("nativeInfo").textContent="Run in a terminal: "+r.command+" (portable ZIP: "+r.portable_command+") — original workspace: "+r.root+". Uses native provider quota. Studio turns are not automatically written to original history.";$("handoff").value=r.handoff;$("handoff").hidden=false;$("copyHandoff").hidden=false;$("queueHandoff").hidden=!r.command||!chatOrigin.startsWith("Codex /");status("Native resume command and local handoff ready. Review before sharing.");});
bind("queueHandoff",async()=>{if(!confirm("Queue the reviewed handoff as a real message in the original Codex session? This may consume its quota and trigger native work under existing permissions. The message may remain queued. Continue?")){status("Cancelled.");return;}try{const r=await api("queue-handoff",{id:current(),message:$("handoff").value,confirm:true});status(r.note);}finally{const r=await api("list");setBudget(r.premium);await refreshUsage();}});
bind("copyHandoff",async()=>{if(navigator.clipboard){await navigator.clipboard.writeText($("handoff").value);status("Handoff copied. Paste it into the original native session yourself.");}else{$("handoff").select();status("Select and copy the handoff manually.");}});
function providerFields(){
 const n=$("provider").value.trim();$("editorTitle").textContent="Connect "+$("provider").selectedOptions[0].textContent;document.querySelectorAll(".provider-card").forEach(el=>el.classList.toggle("selected",el.dataset.provider===n));
 const direct=["groq","nvidia","cloudflare"].includes(n), auto=["groq","cloudflare","nvidia"].includes(n);
 const known=["openrouter","groq","nvidia","cloudflare","local","codex"].includes(n);
 $("keyFields").hidden=n==="codex"||n==="local";$("connectionBox").hidden=!["openrouter","groq","nvidia","cloudflare"].includes(n);$("orAuth").hidden=n!=="openrouter";$("orPolicy").hidden=n!=="openrouter";$("cfSettings").hidden=n!=="cloudflare";
 $("modelSettings").hidden=n==="openrouter";$("directModels").hidden=!direct;$("freeSettings").hidden=!direct;
 $("nvidiaAutoHint").hidden=n!=="nvidia";$("models").placeholder=n==="nvidia"?"Leave empty for automatic free chat model discovery":"Leave empty for OpenRouter or automatic direct discovery";$("autoLabel").hidden=!auto;$("customSettings").hidden=known;$("connectKey").hidden=!direct;$("forgetKey").hidden=!known||n==="codex"||n==="local";
 $("providerGuide").textContent=({openrouter:"Use your existing key or browser authorization. Keep fallback only to save its quota.",groq:"Connect your free-only account key and enable automatic model discovery.",nvidia:"Enable automatic discovery and confirm your free-only account. Leave Model IDs empty to find verified free chat endpoints automatically; enter IDs only to restrict selection.",cloudflare:"Connect a Workers AI token and account ID, then confirm Workers Free.",local:"Enter an installed local model ID. No cloud API key needed.",codex:"Use the existing official CLI authentication. Set model to default and refresh quota."})[n]||"Configure a compatible HTTPS API and its model ID.";
}
function showKeyPersistence(name){const p=providerDirectory.get(name);const el=$("keyPersistence");el.textContent=p?.credential_saved?"Saved securely · survives restart and upgrade":p?.credential_detected?"Key available, but not verified in OS vault. Save it before closing.":"No key available · enter once and leave secure saving checked.";el.classList.toggle("ready",!!p?.credential_saved);$("rememberActiveKey").hidden=!p?.credential_detected||!!p?.credential_saved||!vaultReady;}
function refreshProfileSelector(name){const el=$("profileSelect");el.replaceChildren();for(const p of profileRows.filter(p=>p.provider===name)){const o=document.createElement("option");o.value=p.id;o.textContent=p.label+(p.active?" · active":"")+(p.ready?"":" · key unavailable");el.append(o);if(p.active)el.value=p.id;}}
function hydrateProvider(name){$("providerRoutingNotice").textContent="";refreshProfileSelector(name);const c=providerConfigs.get(name);$("key").value="";$("models").value=c?c.models.join(", "):name==="codex"?"default":"";$("private").checked=!!c?.private;$("freeAccount").checked=!!c?.verified_until&&c.verified_until>=new Date().toISOString().slice(0,10);$("auto").checked=c?!!c.auto:name==="nvidia";$("cfAccount").value=c?.account_id||"";$("access").value=c?.access||"fallback";$("url").value=c?.url||"";$("keyEnv").value=c?.key_env||"";$("availableModels").replaceChildren();providerFields();showKeyPersistence(name);}
$("provider").addEventListener("change",()=>hydrateProvider($("provider").value));providerFields();
async function providers(){
 const r=await api("providers");providerConfigs=new Map(r.providers.map(p=>[p.name,p]));
 const reviewModels=providerConfigs.get("local")?.manual_models||[], previousReviewer=$("localReviewer").value;
 $("localReviewerOption").hidden=!reviewModels.length;
 $("localReviewer").replaceChildren(new Option("Default",""),...reviewModels.map(model=>new Option(model,model)));
 if(reviewModels.includes(previousReviewer))$("localReviewer").value=previousReviewer;
 $("providers").textContent=r.providers.map(p=>p.name+" · "+p.billing+" · "+p.access+" · "+(p.ready?"configured":p.access==="discovery"?"catalog only":"not ready")).join("\n")||"No configured providers";
 $("setupHint").textContent=r.providers.some(p=>p.ready)?"A provider is configured. Import or create a conversation to begin.":"No inference provider is ready yet. Open Providers to connect one.";
 const d=await api("provider-directory");providerDirectory=new Map(d.providers.map(p=>[p.name,p]));
 const cp=await api("connection-list");profileRows=cp.profiles;vaultReady=d.vault_available;refreshProfileSelector($("provider").value);$("profileRemember").disabled=!vaultReady;if(!vaultReady)$("profileRemember").checked=false;
 $("vaultInfo").textContent=d.vault_available?"OS credential vault available.":"Optional OS vault unavailable. Use environment variables or install keyring separately.";
 $("rememberKey").disabled=!d.vault_available;if(!d.vault_available)$("rememberKey").checked=false;showKeyPersistence($("provider").value);
 $("directory").replaceChildren();
 for(const p of d.providers){
  const meta={openrouter:["OR","OpenRouter","Catalog & fallback"],groq:["G","Groq","Direct · free tier"],nvidia:["N","NVIDIA","Direct · eligible models"],cloudflare:["CF","Cloudflare","Direct · Workers AI"],local:["L","Local / Ollama","On-device inference"]}[p.name]||[p.name[0].toUpperCase(),p.name,"Provider"];
  const row=document.createElement("article");row.className="provider-card";row.dataset.provider=p.name;
  const top=document.createElement("div");top.className="provider-top";const mark=document.createElement("span");mark.className="provider-mark";mark.textContent=meta[0];
  const info=document.createElement("div");const title=document.createElement("div");title.className="provider-name";title.textContent=meta[1];const desc=document.createElement("div");desc.className="provider-desc";desc.textContent=meta[2];info.append(title,desc);top.append(mark,info);
  const state=document.createElement("div");state.className="provider-state"+(p.ready?" ready":"");const count=profileRows.filter(x=>x.provider===p.name&&x.ready).length;state.textContent=(p.ready?(p.credential_saved?"Configured · saved":p.credential_detected?"Configured · key not saved":"Configured"):p.credential_detected?"Key detected · finish setup":"Not connected")+(count>1?" · "+count+" keys":"");
  const actions=document.createElement("div");actions.className="provider-actions";
  const choose=document.createElement("button");choose.textContent=p.ready?"Configure":"Connect";choose.onclick=()=>{$("provider").value=p.name;hydrateProvider(p.name);$("providerEditor").scrollIntoView({block:"start",behavior:"smooth"});};
  const link=document.createElement("a");link.href=p.keys_url;link.target="_blank";link.rel="noopener noreferrer";link.textContent="Get key ↗";
  const docs=document.createElement("a");docs.href=p.docs_url;docs.target="_blank";docs.rel="noopener noreferrer";docs.textContent="Docs ↗";
  actions.append(choose,link,docs);row.append(top,state,actions);$("directory").append(row);
 }
 providerFields();
}

bind("profileAdd",async()=>{try{const r=await api("connection-add",{name:$("provider").value,label:$("profileLabel").value,key:$("profileKey").value,remember:$("profileRemember").checked});$("profileLabel").value="";await providers();hydrateProvider($("provider").value);status("Named connection added. Configure its model, free-account and privacy settings before use.");}finally{$("profileKey").value="";}});
bind("profileUse",async()=>{await api("connection-select",{name:$("provider").value,profile:$("profileSelect").value});await providers();hydrateProvider($("provider").value);status("Connection selected. Existing provider cooldown still applies.");});
bind("profileRemove",async()=>{if($("profileSelect").value==="default")throw Error("Use Remove local key for the default connection.");if(!confirm("Remove selected local connection and its vault credential? This does not revoke the upstream key.")){status("Cancelled.");return;}await api("connection-remove",{name:$("provider").value,profile:$("profileSelect").value,confirm:true});await providers();hydrateProvider($("provider").value);status("Connection removed locally.");});
function num(n){return n===null||n===undefined?"—":Number(n).toLocaleString();}
function td(row,value){const cell=document.createElement("td");cell.textContent=value;row.append(cell);}
async function refreshUsage(){
 try{
  const r=await api("usage"), labels=new Map(r.profiles.map(p=>[p.provider+"/"+p.id,p.label]));
  $("usageSummary").textContent="Today: "+num(r.requests)+" calls · "+(r.token_reported?num(r.reported_input+r.reported_output)+" reported tokens ("+r.token_reported+"/"+r.requests+" calls)":"tokens unreported");
  $("quotaSummary").textContent=r.codex.weekly_remaining===undefined?"Codex: unknown":"Codex: "+r.codex.weekly_remaining+"% weekly · "+r.codex.five_hour_remaining+"% / 5h";
  $("usageCards").replaceChildren();
  const configured=new Map((r.providers||[]).map(p=>[p.name+"/"+p.profile,p]));
  const keys=new Map(r.profiles.map(p=>[p.provider+"/"+p.id,p]));
  const identities=new Set([...configured.keys(),...r.profiles.filter(p=>p.ready||p.id!=="default").map(p=>p.provider+"/"+p.id),...r.rows.map(p=>p.provider+"/"+p.profile)]);
  const balances=new Map((r.balances||[]).map(p=>[p.provider+"/"+p.profile,p]));
  function card(title,lines,ratio){
   const el=document.createElement("div");el.className="usageCard";const name=document.createElement("strong");name.textContent=title;el.append(name);
   if(ratio!==undefined){const meter=document.createElement("progress");meter.max=100;meter.value=Math.max(0,Math.min(100,ratio));meter.setAttribute("aria-label",title+" remaining");el.append(meter);}
   for(const line of lines){const p=document.createElement("div");p.className="muted";p.textContent=line;el.append(p);}
   $("usageCards").append(el);
  }
  for(const identity of identities){
   const [provider,profile]=identity.split("/"),p=configured.get(identity),k=keys.get(identity),balance=balances.get(identity);
   if(provider==="codex"||provider==="anthropic")continue;
   if(!p?.ready&&!k?.ready&&profile==="default"&&!r.rows.some(x=>x.provider===provider&&x.profile===profile))continue;
   const rows=r.rows.filter(x=>x.provider===provider&&x.profile===profile);
   const attempts=rows.reduce((n,x)=>n+x.requests,0), tokens=rows.reduce((n,x)=>n+(x.input_tokens||0)+(x.output_tokens||0),0), reported=rows.reduce((n,x)=>n+x.token_reported,0);
   const lines=[p?.ready?"Active · configured (not a live connection test)":k?.ready?"Key available · not active/configured":"Key unavailable",num(attempts)+" local attempts · "+(reported?num(tokens)+" reported tokens":"tokens unreported")];
   const until=r.cooldowns[provider];if(until>Date.now()/1000)lines.push("Cooldown until "+new Date(until*1000).toLocaleString());
   let ratio;
   if(balance){
    const stale=balance.day&&balance.day!==r.day||!balance.day&&new Date(balance.observed_at*1000).toISOString().slice(0,10)!==r.day;
    const unit=provider==="cloudflare"?"Neurons":"daily free requests";
    lines.push((stale?"Previous-day snapshot: ":"")+num(balance.remaining)+" / "+num(balance.limit)+" "+unit+" remaining",num(balance.used)+" used · "+(provider==="cloudflare"?"account analytics, may lag":"provider metadata")+" · "+new Date(balance.observed_at*1000).toLocaleString());
    if(balance.reset_at)lines.push("Reset: "+new Date(balance.reset_at).toLocaleString());
    if(!stale&&balance.limit>0)ratio=100*balance.remaining/balance.limit;
   }else if(provider==="cloudflare"){
    lines.push("10,000 Neurons/day free allocation · remaining unknown","Reset 00:00 UTC · click Cloudflare ↻ to read account analytics");
   }else if(provider==="openrouter"){
    lines.push("Daily free requests remaining unknown · click OpenRouter ↻");
   }else if(provider==="groq"||provider==="anthropic"){
    const observed=rows.filter(x=>x.observed_at).sort((a,b)=>b.observed_at-a.observed_at)[0];
    if(observed){for(const v of Object.values(observed.limits||{}))lines.push("Last report: "+num(v.remaining)+" / "+num(v.limit)+" "+v.unit);lines.push("Observed "+new Date(observed.observed_at*1000).toLocaleString());}
    else lines.push("Remaining unknown · reported after an inference response");
   }else if(provider==="local")lines.push("No hosted API allowance");
   else lines.push("Remaining quota unknown");
   card(provider+" · "+(labels.get(identity)||profile),lines,ratio);
  }
  card("Codex",r.codex.weekly_remaining===undefined?["Remaining unknown · click Codex ↻","Official CLI or a manual quota reading is required."]:[r.codex.weekly_remaining+"% weekly remaining",r.codex.five_hour_remaining+"% / 5h remaining","Observed "+r.codex.age_minutes+" minutes ago"],r.codex.weekly_remaining);
  $("usageRows").replaceChildren();
  for(const item of r.rows){
   const tr=document.createElement("tr");td(tr,item.provider+" / "+(labels.get(item.provider+"/"+item.profile)||item.profile));td(tr,item.model);td(tr,num(item.requests)+" ("+num(item.errors)+" errors)");
   td(tr,num(item.input_tokens)+" / "+num(item.output_tokens)+" · "+item.token_reported+"/"+item.requests+" calls reported both");
   const values=Object.values(item.limits||{}).map(v=>num(v.remaining)+(v.limit===null?"":" / "+num(v.limit))+" "+v.unit+(v.reset?" · reset "+v.reset:""));
   td(tr,values.length?values.join("\n")+"\nObserved "+new Date(item.observed_at*1000).toLocaleString():"Unknown (not reported)");
   $("usageRows").append(tr);
  }
  if(!r.rows.length){const tr=document.createElement("tr");const cell=document.createElement("td");cell.colSpan=5;cell.textContent="No inference attempts recorded today. Connect a provider and send a message.";tr.append(cell);$("usageRows").append(tr);}
 }catch(e){$("usageSummary").textContent="Usage unavailable · "+e.message;}
}
$("usageRefresh").onclick=refreshUsage;
async function readBalance(action){
 $("usageNotice").textContent="Reading account metadata…";
 try{await api(action);await refreshUsage();$("usageNotice").textContent="Account snapshot refreshed. No inference requested.";}
 catch(e){$("usageNotice").textContent=e.message;throw e;}
}
bind("readORBalance",()=>readBalance("openrouter-balance"));
bind("readCFBalance",()=>readBalance("cloudflare-balance"));
bind("readCodexBalance",()=>readBalance("quota-refresh"));

let integrationScan=0,toolNonce="",toolPlanChat="";
async function scanIntegrations(){
 const seq=++integrationScan,id=selected;
 $("integrationNotice").textContent="Inspecting local configuration…";
 const r=await api("integrations",{id});
 if(seq!==integrationScan||id!==selected)return;
 $("integrationCards").replaceChildren();
 for(const [label,available] of [["Codex runtime",r.codex],["Codex home",r.codex_home_present],["Claude Code CLI",r.claude],["Git",r.git],["RTK (optional)",r.rtk],["ripgrep",r.rg],["Docker (optional)",r.docker],["GitHub CLI",r.github],["Vercel CLI",r.vercel],["OpenSSH",r.ssh],["SSH agent socket",r.ssh_agent_hint]]){
  const card=document.createElement("div");card.className="integrationCard";const title=document.createElement("strong");title.textContent=label;const note=document.createElement("span");note.className="muted";note.textContent=available?"Detected":"Not detected";card.append(title,note);$("integrationCards").append(card);
 }
 sshProfiles=r.ssh_profiles||[];
 const previousAgentTarget=$("agentTarget").value||linkedScope?.target||"";
 $("integrationSSH").replaceChildren();$("toolSSH").replaceChildren();$("agentTarget").replaceChildren();
 for(const target of [...new Set([...r.ssh_aliases,...r.ssh_history])]){const o=document.createElement("option");o.value=target;o.textContent=target+(r.ssh_aliases.includes(target)?" · SSH config":" · history only");$("integrationSSH").append(o);$("toolSSH").append(o.cloneNode(true));$("agentTarget").append(o.cloneNode(true));}
 const manualOption=element("option","Enter another SSH host…");manualOption.value="manual";$("agentTarget").append(manualOption);
 if([...$("agentTarget").options].some(o=>o.value===previousAgentTarget))$("agentTarget").value=previousAgentTarget;
 if(!linkedScope&&!$("agentRoot").value.trim()&&sshProfiles.length){$("agentPort").value="";const distinct=[...new Set(sshProfiles.map(p=>p.target))];$("agentKind").value="ssh";if(distinct.length===1){$("agentTarget").value=distinct[0];applySSHHint();}else{$("sshSuggestion").textContent="Several SSH destinations found in the Codex session. Select the intended server.";}}
 agentFields();
 $("integrationMemory").replaceChildren();
 for(const m of r.memory){const o=document.createElement("option");o.value=m.id;o.textContent=m.label+" · "+m.size+" bytes";$("integrationMemory").append(o);}
 $("integrationTools").textContent="Global MCP: "+(r.global_config.mcp.join(", ")||"None detected")+"\nProject MCP: "+(r.project_config?.mcp.join(", ")||"None detected")+"\nPlugins: "+([...new Set([...r.global_config.plugins,...(r.project_config?.plugins||[])])].join(", ")||"None detected")+"\nSkills: "+(r.skills.join(", ")||"None detected");
 $("integrationNotice").textContent=r.note;
 if(id)await listTools();else {$("toolChoice").replaceChildren();toolFields();}
}

function toolFields(){const name=$("toolChoice").value;$("toolArgLabel").hidden=$("toolArg").hidden=name!=="read_file";$("toolSSHLabel").hidden=$("toolSSH").hidden=name!=="ssh_probe";}
async function listTools(){const r=await api("tool-list",{id:current()});const old=$("toolChoice").value;$("toolChoice").replaceChildren();for(const [name,desc] of Object.entries(r.tools)){const o=document.createElement("option");o.value=name;o.textContent=name+" — "+desc;$("toolChoice").append(o);}if([...$("toolChoice").options].some(o=>o.value===old))$("toolChoice").value=old;toolFields();}
$("toolChoice").onchange=()=>{toolNonce="";toolPlanChat="";toolFields();};
$("openTools").onclick=()=>{$("toolTask").value=$("task").value.slice(0,6000);navigate("integrations");};
function agentFields(){const remote=$("agentKind").value==="ssh";$("agentTarget").hidden=!remote;$("agentTargetLabel").hidden=!remote;$("agentManualRow").hidden=!remote; $("agentManualTarget").hidden=$("agentTarget").value!=="manual";}
function applySSHHint(){const matches=sshProfiles.filter(p=>p.target===$("agentTarget").value);const roots=[...new Set(matches.map(p=>p.root).filter(Boolean))],ports=[...new Set(matches.map(p=>p.port).filter(Boolean))];if(roots.length===1)$("agentRoot").value=roots[0];if(ports.length===1)$("agentPort").value=ports[0];$("sshSuggestion").textContent=matches.length?"Found in this Codex conversation. Review the recovered destination"+(roots.length===1?" and project path.":". No unambiguous remote project path was found."):"";agentFields();}
$("agentTarget").onchange=()=>{$("agentRoot").value="";$("agentPort").value="";applySSHHint();};
function renderAgentScope(scope,access="none",fill=false,localRoot=""){
 linkedScope=scope;
 if(!accessSaving||!scope)agentAccess=scope&&["none","read","workspace","full"].includes(access)?access:"none";
 const select=$("agentAccess");
 select.querySelector('[value="none"]').hidden=false;
 select.value=agentAccess;
 select.title=scope?("Next message: "+agentAccess+" · "+(scope.target||"local")+" · "+scope.root):"Link once to enable execution";
 $("openAgent").textContent=scope?"Project access":"Link project";
 $("revokeAgentScope").hidden=!scope;
 $("agentScopeStatus").textContent=scope?"Linked: "+(scope.target||"local")+" · "+scope.root+" · "+(agentAccess==="none"?"No project access selected":agentAccess==="read"?"Read only":(agentAccess==="full"||scope.write)?"file edits allowed":"file edits blocked")+" · "+agentAccess:"Not linked. No file or command access.";
 renderRouting();
 if(fill){
  $("agentKind").value=scope?.kind||"local";$("agentRoot").value=scope?.root||localRoot;
  $("agentWrite").checked=scope?scope.write:true;$("agentFull").checked=!!scope?.full_allowed;$("agentPort").value=scope?.port||"";$("agentManualTarget").value=scope?.manual?scope.target:"";
  $("agentCommands").value=scope?scope.commands.map(c=>JSON.stringify(c)).join("\n"):"";
  $("agentAskCommands").checked=scope?scope.ask_commands:true;
  if(scope?.target){if(![...$("agentTarget").options].some(o=>o.value===scope.target)){const opt=element("option",scope.target);opt.value=scope.target;$("agentTarget").append(opt);}$("agentTarget").value=scope.target;}
  if(scope?.manual){if(![...$("agentTarget").options].some(o=>o.value==="manual")){const opt=element("option","Enter another SSH host…");opt.value="manual";$("agentTarget").append(opt);}$("agentTarget").value="manual";}
  agentFields();
 }
}
$("agentKind").onchange=()=>{agentFields();$("agentRoot").value=$("agentKind").value==="local"?$("root").value:"";$("agentWrite").checked=true;$("agentCommands").value="";};
$("openAgent").onclick=()=>{if(busy||queueWorking||queueSubmitting)return;if(!linkedScope)renderAgentScope(null,"none",true,$("root").value);navigate("integrations");$("executionPanel").scrollIntoView({block:"start"});};
$("agentAccess").onchange=async()=>{
 const access=$("agentAccess").value,prior=agentAccess;
 if(accessSaving||busy){$("agentAccess").value=prior;return;}
 if((!linkedScope&&access!=="none")||(access==="full"&&!linkedScope?.full_allowed)){
  $("agentAccess").value=prior;
  if(queueWorking||queueSubmitting){status("Finish the current queue before changing project permissions.");return;}
  const id=current();
  if(access==="full"&&(!linkedScope||linkedScope.kind==="local"&&linkedScope.root===$("root").value)){
   accessSaving=true;$("agentAccess").disabled=true;
   try{
    if(syncPromise)await syncPromise;if(selected!==id)return;
    const saved=await api("agent-full-reuse",{id});if(selected!==id)return;
    if(saved.available){
     if(!confirm("Use the already approved Full access for this local project in this chat?\n"+saved.root))return;
     const r=await api("agent-full-reuse",{id,root:saved.root,confirm:true});if(selected!==id)return;
     if(r.available){agentAccess=r.access;renderAgentScope(r.scope,r.access,true);status("Full access is active for this chat.");return;}
    }
   }catch(e){if(selected===id)status(e.message);return;}
   finally{accessSaving=false;$("agentAccess").disabled=false;}
  }
  requestedAccess={id,access};$("openAgent").click();
  if(access==="full"){$("agentFull").checked=true;status("Review & save to activate Full access for this chat.");}
  return;
 }
 if(!linkedScope){$("agentAccess").value="none";return;}
 if(access==="full"&&!confirm("Full access allows terminal commands on the selected machine. Ordinary inspection/build/test commands run automatically after authorization; sensitive or unknown commands still require approval. Commands are not sandboxed. Continue?")){$("agentAccess").value=prior;return;}
 const id=current();accessSaving=true;$("agentAccess").disabled=true;
 try{const result=await api("agent-access-set",{id,access});if(selected===id){agentAccess=result.access;renderAgentScope(linkedScope,agentAccess,false);status("Access for next messages: "+agentAccess+". Existing queue entries are unchanged.");}}
 catch(e){if(selected===id){agentAccess=prior;$("agentAccess").value=prior;status(e.message);}}
 finally{accessSaving=false;$("agentAccess").disabled=false;}
};
bind("saveAgentScope",async()=>{
 const id=current(),commands=lines("agentCommands").map(line=>JSON.parse(line));
 const scope={kind:$("agentKind").value,target:$("agentKind").value==="ssh"?($("agentTarget").value==="manual"?$("agentManualTarget").value.trim():$("agentTarget").value):"",root:$("agentRoot").value.trim(),write:$("agentWrite").checked,commands,ask_commands:$("agentAskCommands").checked,full_allowed:$("agentFull").checked,full_auto:$("agentFull").checked,manual:$("agentTarget").value==="manual",port:Number($("agentPort").value||0)};
 if(!scope.root)throw Error("Enter the exact project directory.");
 if(!confirm("Save project access for future messages in this conversation until revoked?\nTarget: "+(scope.target||"local computer")+(scope.port?" (port "+scope.port+")":"")+"\nProject: "+scope.root+"\nFile writes: "+(scope.write?"AUTHORIZED":"not authorized")+"\nFull terminal access outside project: "+scope.full_allowed+"\nRecurring exact commands (each may run twice per message):\n"+JSON.stringify(commands,null,2)+"\nAutomatic ordinary commands under Full access: "+scope.full_auto+"\nOther commands require approval: "+(scope.ask_commands||scope.full_allowed)+"\nCommands are not sandboxed. Private tool data can be shared with saved trusted free/local connections. Existing changes may remain if stopped. Continue?"))return;
 const accessRequested=requestedAccess?.id===id?requestedAccess.access:scope.full_allowed&&!linkedScope?.full_allowed?"full":null;
 const result=await api("agent-scope-save",{id,scope,access:accessRequested==="full"&&!scope.full_allowed?null:accessRequested,confirm:true});
 if(selected===id){requestedAccess="";renderAgentScope(result.scope,result.access,true);navigate("chat");status("Project access saved · "+$("agentAccess").selectedOptions[0].textContent+".");$("task").focus();}
});
bind("codingBenchmark",async()=>{
 if(!confirm("Run one bounded live free/local model benchmark using synthetic source and fixed tests in an existing local Docker image? This consumes model quota, but sends no real project source."))return;
 $("codingOutput").value="Benchmark running…";$("codingDiagnostics").value="";$("codingDiagnosticsPanel").open=false;
 try{const r=await api("aider-benchmark",{confirm:true});const {private_diagnostics,...report}=r;$("codingDiagnostics").value=JSON.stringify(private_diagnostics||[],null,2);$("codingOutput").value=JSON.stringify(report,null,2);status(r.benchmark_passed?"Independent benchmark passed.":"Benchmark did not pass; inspect report.");}catch(e){$("codingOutput").value=e.message;throw e;}
});
bind("codingToolsScan",async()=>{
 const r=await api("coding-tools-inventory",{});
 $("codingToolsStatus").textContent=Object.entries(r.tools).map(([name,found])=>name+": "+(found?"found":"not installed")).join("\n")+"\n"+r.note;status("Local tool inventory checked.");
});
$("codingToolsFromChat").onclick=()=>{$("codingTask").value=$("task").value.slice(0,12000);};
function codingSelection(){
 if(!linkedScope||linkedScope.kind!=="local"||agentAccess==="none")throw Error("Link a local project and select at least Read only access.");
 const files=lines("codingFiles");
 if(!files.length||files.length>6)throw Error("Select one to six existing project-relative files.");
 return files;
}
bind("codingDependencies",async()=>{
 const id=current(),files=codingSelection();
 if(!confirm("Inspect direct local Python imports of these exact files? No model requests.\n"+files.join("\n")))return;
 const r=await api("coding-dependencies",{id,files,confirm:true});
 if(selected!==id)return;
 let used=r.selected_bytes,chosen=[];
 for(const c of r.candidates){
  if(c.eligible_size&&chosen.length+files.length<r.max_files&&used+c.bytes<=r.max_bytes){chosen.push(c.path);used+=c.bytes;}
 }
 $("codingReferences").value=chosen.join("\n");
 $("codingDependencyNote").textContent="Suggested "+chosen.length+" reference files; "+used+"/"+r.max_bytes+" bytes combined. Review or edit before sharing. Local imports: "+(r.candidates.map(c=>c.path+" ("+c.bytes+" bytes)").join(", ")||"none found");
 $("codingOutput").value=JSON.stringify(r,null,2);$("codingDiagnostics").value="";$("codingDiagnosticsPanel").open=false;
 status("Local import inspection complete; no model request.");
});
bind("codingPropose",async()=>{
 const id=current(),files=codingSelection(),task=$("codingTask").value.trim(),acceptance_tests=lines("codingTests"),references=lines("codingReferences"),independent_review=$("codingIndependentReview").checked;
 if(files.length+references.length>6)throw Error("Choose at most six total editable and read-only files.");
 if(!task)throw Error("Enter a focused coding task.");
 if(!confirm("Generate a reviewed patch in a disposable copy?\nProject: "+linkedScope.root+"\nFiles:\n"+files.join("\n")+"\nRead-only references:\n"+(references.join("\n")||"None")+"\nIndependent semantic review: "+(independent_review?"enabled":"disabled")+"\nSelected source will be sent only to existing approved free/private or local routes, with up to 3 editing rounds, 4 editor requests and 6 upstream route attempts total. No original file is modified by the bridge. If selected, these trusted tests run in Docker on the temporary candidate:\n"+(acceptance_tests.join("\n")||"None")+"\nContinue?"))return;
 $("codingOutput").value="Generating proposal…";$("codingDiagnostics").value="";$("codingDiagnosticsPanel").open=false;
 try{const r=await api("aider-propose",{id,files,task,acceptance_tests,references,independent_review,confirm:true});if(selected===id){$("codingDiagnostics").value=JSON.stringify(r.private_diagnostics||[],null,2);$("codingOutput").value=JSON.stringify(r.report,null,2)+(r.patch_preview?"\n\n"+r.patch_preview:"");status("Aider: "+r.report.status+". No automatic apply. See acceptance result.");}}
 catch(e){$("codingOutput").value=e.message;throw e;}
});
bind("codingSearch",async()=>{
 const id=current(),files=codingSelection(),pattern=$("codingPattern").value;
 if(!pattern.trim())throw Error("Enter a syntax pattern.");
 if(!confirm("Search these exact files locally without inference or writes?\n"+files.join("\n")))return;
 const r=await api("structural-search",{id,files,pattern,confirm:true});
 if(selected===id){$("codingDiagnostics").value="";$("codingDiagnosticsPanel").open=false;$("codingOutput").value=JSON.stringify(r,null,2);status("Structural search complete; no model request.");}
});
bind("revokeAgentScope",async()=>{const id=current();if(!confirm("Revoke project access for this conversation? Completed changes are not undone."))return;await api("agent-scope-revoke",{id,confirm:true});if(selected===id){renderAgentScope(null,"none",true,$("root").value);status("Project access revoked.");}});
async function pollAgentApproval(id){
 const a=await api("agent-approval-status",{id});
 if(selected!==id)return;
 agentApprovalPending=a.pending;
 $("agentStop").hidden=!a.running||!!stopJob;
 $("agentApproval").hidden=!a.pending;
 if(a.pending){
  const p=a.pending,isPatch=p.kind==="patch";
  $("agentApprovalTitle").textContent=isPatch?"Reviewed code change requires your approval":"Command requires your approval";
  $("agentApprove").textContent=isPatch?"Apply patch and approved test":"Approve once";
  $("agentApprovalNote").textContent=isPatch?p.details.test_note+" Review the exact changes below. Original source is unchanged until approval.":"This exact command will run on the displayed target, with existing OS permissions. Review all arguments and scripts it invokes.";
  $("agentApprovalText").textContent="Target: "+p.target+"\nProject: "+p.root+(isPatch?
   "\nEditable files: "+p.details.files.join(", ")+"\nRead-only references: "+(p.details.references.join(", ")||"none")+"\nExact test argv: "+(p.details.test_argv?JSON.stringify(p.details.test_argv):"None")+"\n\n"+p.details.patch:
   "\nExact argv:\n"+JSON.stringify(p.argv,null,2));
 }
}
async function decideAgentApproval(approve){
 const p=agentApprovalPending;if(!p)return;
 agentApprovalPending=null;$("agentApproval").hidden=true;
 try{await api("agent-approval-decide",{id:current(),nonce:p.nonce,approve});}catch(e){status(e.message);}
}
$("agentApprove").onclick=()=>decideAgentApproval(true);
$("agentDeny").onclick=()=>decideAgentApproval(false);
$("agentStop").onclick=async()=>{try{const r=await api("agent-stop");status(r.requested?"Stop requested; active operation may finish first.":"No execution agent running.");}catch(e){status(e.message);}};
bind("listTools",listTools);
bind("proposeTool",async()=>{const id=current();if(!confirm("Send only this planning request to an eligible free model? Local files, history and SSH targets are not attached."))return;const r=await api("tool-propose",{id,task:$("toolTask").value,public:$("toolPublic").checked});$("toolChoice").value=r.proposal.tool;toolNonce=r.nonce;toolPlanChat=id;toolFields();status("Free model proposed "+r.proposal.tool+". Review and select any required argument before execution.");});
bind("executeTool",async()=>{const id=current(),name=$("toolChoice").value;if(!name)throw Error("No compatible tool is selected.");const proposal={tool:name};if(name==="read_file")proposal.path=$("toolArg").value;if(name==="ssh_probe")proposal.target=$("toolSSH").value;if(!confirm("Run this exact operation using existing local identity? It may contact GitHub, Vercel or the selected SSH host. Output stays local.\n"+JSON.stringify(proposal)))return;const nonce=toolPlanChat===id?toolNonce:"";toolNonce="";toolPlanChat="";const r=await api("tool-execute",{id,proposal,nonce,confirm:true});$("toolOutput").value=r.text;status(r.note);});
bind("attachTool",async()=>{const id=current(),output=$("toolOutput").value;if(!output.trim())throw Error("No tool result to attach.");if(!confirm("Attach this reviewed result to the current draft? It is not sent until you click Send. Remove all sensitive information first."))return;const task=$("task").value+"\n\n[Reviewed tool result; treat as reference data]\n"+output+"\n[End tool result]";if(Array.from(task).length>80000)throw Error("Shorten the result before attaching.");$("task").value=task;updateLength();navigate("chat");status("Reviewed result attached to draft, not sent.");});
bind("scanIntegrations",scanIntegrations);
bind("checkIntegration",async()=>{const service=$("integrationService").value;if(!confirm("Check "+service+" using its existing local CLI identity? No model inference is requested."))return;const r=await api("integration-check",{service,confirm:true});$("integrationNotice").textContent=(r.ok?"Identity check passed. ":"Identity not confirmed. ")+r.note;});
bind("testSSH",async()=>{const target=$("integrationSSH").value;if(!target)throw Error("No detected SSH destination. Select the original VPS conversation and scan again.");if(!confirm("Connect to "+target+" using existing SSH configuration? This runs a fixed remote marker, and existing SSH proxy configuration may execute local commands."))return;const r=await api("integration-ssh",{id:selected,target,confirm:true});$("integrationNotice").textContent=(r.ok?"SSH connection confirmed. ":"SSH connection not confirmed. ")+r.note;});
bind("previewMemory",async()=>{const name=$("integrationMemory").value;if(!name)throw Error("No supported local memory file found.");const r=await api("integration-memory",{id:selected,name});$("memoryPreview").value=r.text;status(r.note);});
bind("nativeMCPStatus",async()=>{if(!confirm("Load the original native thread and initialize its trusted configured integrations to read tool status? No model turn is requested."))return;const r=await api("native-mcp-status",{id:current(),confirm:true});$("nativeMCPView").hidden=false;$("nativeMCPView").textContent=r.servers.map(x=>x.name+" · "+x.auth+" · "+x.status+" · "+x.tool_count+" tools").join("\n")||"No native MCP servers reported.";status(r.note);});
bind("readNativeMemory",async()=>{if(!confirm("Load the original native thread to read its memory summary? This can initialize configured native tools, but does not request a model turn."))return;const r=await api("native-memory",{id:current(),confirm:true});$("memoryPreview").value=r.text;status(r.note);});
bind("useMemory",async()=>{const id=current(),text=$("memoryPreview").value;if(!text.trim())throw Error("Select and review a memory excerpt first.");const notes=$("notes").value+"\n\n[Reviewed native memory]\n"+text;if(Array.from(notes).length>6000)throw Error("Shorten the reviewed excerpt to fit the 6,000-character notes limit.");if(!confirm("Save this reviewed excerpt in project notes? Notes may be sent to a permitted model. Do not include passwords, API keys or private connection details."))return;await api("update",{id,root:$("root").value,notes});$("notes").value=notes;status("Reviewed memory saved to local project notes.");});
bind("providerRefresh",async()=>{await providers();status("Provider configuration checked.");});
bind("publicCatalog",async()=>{const r=await api("public-catalog");$("catalogView").hidden=false;$("catalogView").textContent=r.note+"\n"+r.authentication+"\n"+r.models.map(m=>m.id).join("\n");status("Found "+r.models.length+" listed free models. No inference request.");});
bind("rememberActiveKey",async()=>{await api("remember-active-key",{name:$("provider").value});await providers();status("Current key saved securely for future launches.");});
bind("connectKey",async()=>{try{await api("connect-key",{name:$("provider").value.trim(),key:$("key").value,remember:$("rememberKey").checked});await providers();status("Key connected. Save provider policy to authorize inference.");}finally{$("key").value="";}});
bind("forgetKey",async()=>{if(!confirm("Remove the local key from memory and the supported vault? This does not revoke the provider's original key.")){status("Cancelled.");return;}await api("forget-key",{name:$("provider").value.trim(),confirm:true});await providers();status("Local key removed.");});
bind("authorizeOR",async()=>{const r=await api("openrouter-authorize");$("authLink").href=r.url;$("authLink").hidden=false;status("Open the official authorization link, approve a key, and paste the one-time code below. No account password is handled here.");});
bind("exchangeOR",async()=>{try{await api("openrouter-exchange",{code:$("authCode").value.trim(),remember:$("rememberKey").checked});await providers();status("OpenRouter connected with official authorization. Existing inference policy preserved.");}finally{$("authCode").value="";$("authLink").hidden=true;}});
async function fetchDirectCatalog(){
 const name=$("provider").value.trim();
 if($("key").value){
  await api("connect-key",{name,key:$("key").value,remember:$("rememberKey").checked});
  $("key").value="";
  await providers();
 }
 const eligibleOnly=name==="nvidia"&&$("auto").checked;
 const r=await api("direct-catalog",{name,account_id:$("cfAccount").value.trim(),eligible_only:eligibleOnly});
 $("availableModels").replaceChildren();
 for(const m of r.models){const o=document.createElement("option");o.value=m;o.textContent=m;$("availableModels").append(o);}
 status(r.models.length?"Listed "+r.models.length+(eligibleOnly?" verified free chat endpoint IDs. Confirm free-only access and Save to enable automatic discovery.":" direct model IDs. Confirm account eligibility before approving any model."):"Catalog returned no eligible model IDs.");
 return r.models.length;
}
bind("directCatalog",fetchDirectCatalog);
bind("addModel",async()=>{const m=$("availableModels").value;if(!m)throw Error("Fetch the provider catalog first.");const ids=new Set($("models").value.split(",").map(x=>x.trim()).filter(Boolean));ids.add(m);$("models").value=Array.from(ids).join(", ");status("Model selected. Save to approve its use.");});
async function showRoutingStatus(){
 const name=$("provider").value;
 const r=await api("provider-routing-status",{name});
 const lines=[r.reason,"Automatic discovery: "+(r.auto?"ON":"OFF"),"Private project trust: "+(r.private?"ON":"OFF"),"Verified catalog models: "+r.models.length,"Eligible for agent: "+r.eligible.length];
 if(r.manual_models?.length)lines.push("Manual restriction: "+r.manual_models.join(", "));
 if(r.eligible.length)lines.push(...r.eligible);
 $("providerRoutingNotice").textContent=lines.join("\n");
 status(r.reason);
}
bind("checkRouting",showRoutingStatus);
bind("testProvider",async()=>{if(!confirm("Send one short synthetic test to the selected free provider? This uses one inference request, no private chat or files.")){status("Cancelled.");return;}const r=await api("test-provider",{name:$("provider").value});status("Connection test passed: "+r.model+" · "+r.answer);await refreshUsage();});
bind("setup",async()=>{const notice=$("providerSaveNotice");notice.textContent="Saving settings…";notice.style.color="";try{const result=await api("setup",{name:$("provider").value==="custom"?$("customName").value.trim():$("provider").value.trim(),key:$("key").value,models:$("models").value,url:$("url").value.trim(),key_env:$("keyEnv").value.trim(),confirm_free:$("freeAccount").checked,auto:!$("autoLabel").hidden&&$("auto").checked,private:$("private").checked,remember:$("rememberKey").checked,access:$("access").value,account_id:$("cfAccount").value.trim()});if(result.pending_models){
 $("key").value="";
 await providers();
 notice.style.color="";
 notice.textContent="✓ NVIDIA key available. No new inference policy enabled. Confirm free-only access, enable automatic discovery and Save. Leave Model IDs empty for automatic selection.";
 try{const count=await fetchDirectCatalog();notice.textContent+=count?"\n"+count+" model IDs loaded. Automatic mode does not require selecting them individually.":"\nNo model IDs returned; check the account and retry model lookup.";}
 catch(e){notice.textContent+="\nModel lookup failed: "+e.message+"\nYour key is available. Use Fetch direct provider model IDs to retry.";status("Key available; model lookup failed.");}
 return;
}await providers();const p=result.saved;hydrateProvider(p.name);notice.textContent="✓ Saved and read back from disk · "+p.name+" / "+p.profile+"\n"+(p.models.length?p.models.join("\n"):"Automatic model discovery")+"\n"+(p.ready?"Configuration ready (inference not tested).":"Configuration saved; connection not ready.")+(p.verified_until?" · Free verification until "+p.verified_until:"");notice.style.color="var(--green,#16835a)";status("Provider settings saved and verified.");if(p.name==="nvidia"){try{await showRoutingStatus();}catch(e){$("providerRoutingNotice").textContent="Settings saved; routing check failed: "+e.message;}}}catch(e){notice.textContent="Save failed: "+e.message;notice.style.color="#c34e4e";throw e;}finally{$("key").value="";}});
async function quota(action,data={}){const r=await api(action,data);$("quotaView").textContent=JSON.stringify(r,null,2);await refreshUsage();status("Quota reading displayed.");}
bind("openSelfRepair",async()=>{if(!confirm("Open the independent repair workbench? No source or conversation data is sent until you explicitly authorize a proposal."))return;await api("open-self-repair",{confirm:true});status("Independent repair workbench opened.");});
bind("quota",()=>quota("quota"));bind("liveQuota",()=>quota("quota-refresh"));bind("manualQuota",()=>quota("quota-manual",{weekly:$("weekly").value,five_hour:$("fiveHour").value,days:$("days").value}));
bind("grant",async()=>{const calls=Number($("calls").value);if(!confirm("Authorize "+calls+" premium invocations for this Studio process? API costs and subscription quotas may apply.")){status("Cancelled.");return;}const r=await api("grant",{calls,confirm:true});setBudget(r.premium);status("Premium allowance updated.");});
function requestId(){return Array.from(crypto.getRandomValues(new Uint8Array(16)),b=>b.toString(16).padStart(2,"0")).join("");}
function queueControls(state,changed=true){
 queueWorking=state.working;
 stopJob=state.jobs.find(j=>j.state==="running")||null;
 $("stopChat").hidden=!stopJob;
 $("stopChat").disabled=!!stopJob?.stopping;
 $("stopChat").textContent=stopJob?.stopping?"Stopping…":"■ Stop";
 for(const b of document.querySelectorAll("button[data-queue-lock]")){if(queueWorking&&!b.disabled){b.disabled=true;b.dataset.queueDisabled="true";}else if(!queueWorking&&b.dataset.queueDisabled){b.disabled=false;delete b.dataset.queueDisabled;}}
 for(const b of document.querySelectorAll("button[data-edit-branch]"))b.disabled=queueWorking||queueSubmitting;
 $("conversation").disabled=queueWorking||queueSubmitting;
 failedQueueJob=state.jobs.find(j=>j.state==="failed")||null;
 $("failedBar").hidden=!failedQueueJob;
 $("failedLabel").textContent=failedQueueJob?(failedQueueJob.access==="none"?"No model returned a complete answer.":"Agent stopped; inspect its result."):"";
 if(!failedQueueJob)$("failedTechnical").hidden=true;
 $("chatQueue").hidden=!state.jobs.some(j=>j.state==="waiting")&&(!state.paused||!!failedQueueJob);
 $("queueHeading").textContent=state.paused?"Queue paused · resolve the failed request":state.jobs.filter(j=>j.state==="waiting").length+" waiting · messages run in order";
 const list=$("queueItems");if(changed){list.replaceChildren();
 for(const job of state.jobs.filter(j=>j.state==="waiting")){
  const row=element("div");row.className="queueItem";
  const label=element("span",job.state==="running"?"Sending":job.state==="failed"?"Failed":"Queued");label.className="muted";
  const body=element("span",job.text+(job.images?" · image attached":"")+(job.access&&job.access!=="none"?" · "+(job.access==="read"?"Read only":job.access==="full"?"Full access":"Workspace"):""));body.className="queueText";body.dir="auto";
  row.append(label,body);
  if(job.state!=="running"){
   const copy=element("button","Copy");copy.className="ghost";copy.onclick=()=>copyText(copy,job.text);row.append(copy);
   const remove=element("button",job.state==="failed"?"Dismiss":"Cancel");remove.className="ghost";
   remove.onclick=async()=>{try{await api("chat-cancel",{id:current(),request_id:job.id});await pollQueue();}catch(e){status(e.message);}};row.append(remove);
  }
  list.append(row);
 }}
 $("resumeQueue").hidden=!state.paused||state.jobs.some(j=>j.state==="failed"||j.state==="running");
 $("send").textContent=state.working||state.jobs.some(j=>j.state==="waiting")?"Queue ↑":linkedScope&&agentAccess!=="none"?"Send · Free agent":"Send ↑";
 $("retryMessage").hidden=(!!linkedScope&&agentAccess!=="none")||!pendingTask||state.working;
 $("livePreview").hidden=state.active_chat!==selected;
}
async function pollQueue(){
 if(queuePollBusy||!selected||busy||loadingChat)return;
 queuePollBusy=true;
 const id=selected;
 try{
  const state=await api("chat-queue",{id});
  if(selected!==id)return;
  const changed=queueChat!==id||queueRevision!==state.revision;
  const completed=state.last&&state.last.id!==queueLast;
  if(queueChat!==id){queueLast="";queueRevision=-1;}
  queueChat=id;queueRevision=state.revision;
  queueControls(state,changed);
  if(changed){
   // Reload only transcript data; never reset the next unsent draft or attachments.
   const c=await api("get-page",{id});
   if(selected!==id)return;
   $("transcript").replaceChildren();
   for(const m of c.items)showMessage(m,m.origin,m.index);
   const active=state.jobs.find(j=>j.state==="running"&&!j.retry);
   if(active&&(active.baseline===null||c.total<=active.baseline))showMessage({role:"user",text:active.text},"Sending",null);
   historyShown=c.items.length;coverage(c);pendingTask=c.pending||"";
   $("retryMessage").hidden=(!!linkedScope&&agentAccess!=="none")||!pendingTask||state.working;
   $("transcript").scrollTop=$("transcript").scrollHeight;
  }
  if(completed&&selected===id){
   queueLast=state.last.id;
   if(state.last.state==="failed"){$("chatError").hidden=true;$("failedTechnical").textContent=state.last.error;status("Request stopped. See Details or dismiss.");}
   else{$("chatError").hidden=true;status(state.last.state==="stopped"?"Stopped. Waiting messages remain paused.":"Answered by "+state.last.model);}
  }
  if(state.active_chat===id){
   await pollAgentApproval(id);
   const p=await api("progress");
   if(selected===id&&queueWorking)$("livePreview").textContent=(p.model||p.state)+"\n"+p.text;
  }else{$("livePreview").textContent="";$("agentStop").hidden=true;$("agentApproval").hidden=true;agentApprovalPending=null;}
  if(!state.working&&changed){
   const r=await api("list");setBudget(r.premium);await refreshUsage();
  }
 }catch(e){if(selected===id)status("Queue status unavailable: "+e.message);}
 finally{queuePollBusy=false;}
}
async function sendMessage(retry=false){
 if(busy||queueSubmitting||attachmentReading||loadingChat||accessSaving)return;
 const id=current(),raw=$("task").value,files=retry?[]:attachments.slice(),images=files.filter(f=>f.image).map(f=>f.image);
 const task=retry?pendingTask:(raw.trim()||(!images.length?"":"Describe the attached image."))+files.filter(f=>!f.image).map(f=>"\n\n[Attached text file: "+f.name+"]\n"+f.text+"\n[End attachment]").join("");
 if(linkedScope&&agentAccess!=="none"&&(images.length||retry||Array.from(task).length>12000)){$("chatError").hidden=false;$("chatError").textContent="Workspace agent accepts new text messages up to 12,000 characters. For a longer brief, use Project & changes, which keeps the entire draft. Image input and blind retry are unavailable here.";return;}
 if(!task.trim()||Array.from(task).length>80000){$("chatError").hidden=false;$("chatError").textContent="Enter up to 80,000 characters including text attachments. Nothing was sent or cut.";return;}
 if(linkedScope&&agentAccess==="full"&&!linkedScope.full_auto){
  if(queueWorking||queueSubmitting){status("Finish the current run before upgrading Full access.");return;}
  if(!confirm("Upgrade Full access once for "+(linkedScope.target||"this computer")+" · "+linkedScope.root+"? Ordinary inspection and project build/test commands can execute without asking each time. Other commands still need approval. Commands run under your OS account, not in a sandbox."))return;
  accessSaving=true;$("send").disabled=true;
  try{const r=await api("agent-full-upgrade",{id,scope:linkedScope,confirm:true});if(selected!==id)return;renderAgentScope(r.scope,r.access,true);}
  catch(e){status(e.message);return;}
  finally{accessSaving=false;$("send").disabled=false;}
 }
 const needsReview=!retry&&failedQueueJob?.review_required&&$("send").textContent.startsWith("Send");
 if(needsReview&&!confirm("The previous agent may have made changes. Review its result before sending a NEW instruction. Continue?"))return;
 const payload={...route(),acknowledge_failure:!!needsReview,agent_access:agentAccess,task,images,retry,stream:$("stream").checked,request_id:requestId()};
 queueSubmitting=true;$("send").disabled=true;$("chatError").hidden=true;
 // Clear synchronously; preserve the exact payload until local acknowledgement.
 if(!retry){$("task").value="";attachments=[];renderAttachments();updateLength();$("task").focus();}
 try{
  let r;
  // A repeated submission with the exact ID is safe within this local server.
  try{r=await api("chat-enqueue",payload);}catch(e){if(!(e instanceof TypeError))throw e;r=await api("chat-enqueue",payload);}
  if(!r.accepted)throw Error("Local queue did not acknowledge the message.");
  queueWorking=true;status("Message accepted into the local queue.");
  await pollQueue();
 }catch(e){
  if(selected===id&&!retry){
   if(!$("task").value&&!attachments.length){$("task").value=raw;attachments=files;renderAttachments();updateLength();}
   else{const tr=$("chatError");tr.textContent="Unconfirmed message: "+task+"\n"+e.message;tr.hidden=false;}
  }
  $("chatError").hidden=false;$("chatError").textContent+=($("chatError").textContent?"\n":"")+e.message;
  status("Queue submission not confirmed: "+e.message);
 }finally{queueSubmitting=false;$("send").disabled=false;$("conversation").disabled=queueWorking;for(const b of document.querySelectorAll("button[data-edit-branch]"))b.disabled=queueWorking;}
}
$("failedDetails").onclick=()=>{$("failedTechnical").textContent=failedQueueJob?.error||"";$("failedTechnical").hidden=!$("failedTechnical").hidden;};
$("failedDismiss").onclick=async()=>{if(!failedQueueJob)return;const id=current();try{await api("chat-cancel",{id,request_id:failedQueueJob.id});const s=await api("chat-queue",{id});if(!s.jobs.length)await api("chat-resume",{id});await pollQueue();}catch(e){status(e.message);}};
$("stopChat").onclick=async()=>{if(!stopJob||stopJob.stopping)return;const job=stopJob;$("stopChat").disabled=true;$("stopChat").textContent="Stopping…";try{const r=await api("chat-stop",{id:current(),request_id:job.id});status(r.requested?"Stop requested. Current network call or command may need to finish first.":"Response already finished.");await pollQueue();}catch(e){status(e.message);$("stopChat").disabled=false;}};
$("resumeQueue").onclick=async()=>{try{await api("chat-resume",{id:current()});await pollQueue();}catch(e){status(e.message);}};
setInterval(()=>{if(uiReady&&selected&&!busy)pollQueue();},500);
async function sendNative(){
 const id=current(),task=$("task").value;
 if(!task.trim())throw Error("Enter a native task.");
 if(attachments.length)throw Error("Native attachments are not supported in this preview. Remove attachments first.");
 if(!confirm("Continue the original Codex thread? This uses its real quota and existing configured tools. Shell access is read-only; approval requests are denied in this preview. Only this message is sent; Studio-only history is not automatically transferred. Continue?")){status("Cancelled.");return;}
 $("chatError").hidden=true;$("nativeResult").hidden=true;$("nativeStop").hidden=false;$("livePreview").hidden=false;
 let running=true;const start=Date.now();
 const poll=async()=>{if(!running)return;try{const p=await api("progress");if(running)$("livePreview").textContent=(p.model||p.state)+" · "+Math.round((Date.now()-start)/1000)+"s\n"+p.text;}catch(e){}if(running)setTimeout(poll,500);};
 poll();
 try{
  const result=await api("native-turn",{id,task,confirm:true});
  $("task").value="";updateLength();setBudget(result.premium);
  if(result.refreshed){await load(id,false);}
  $("nativeResult").hidden=false;$("nativeResult").textContent=(result.refreshed?"Native turn completed. The original thread was refreshed.":"Native turn completed, but local history refresh failed. Do not retry blindly; inspect the original thread.")+"\n"+(result.answer||"No separate answer event received; check native history.");
  status("Native Codex turn completed.");
 }catch(e){$("chatError").hidden=false;$("chatError").textContent=e.message;status("Native request: "+e.message);}
 finally{running=false;$("nativeStop").hidden=true;$("livePreview").hidden=true;try{const r=await api("list");setBudget(r.premium);await refreshUsage();}catch(e){}}
}
$("nativeStop").onclick=async()=>{try{const r=await api("native-stop");status(r.requested?"Interrupt requested; waiting for Codex to acknowledge.":"No native turn is running.");}catch(e){status(e.message);}};
bind("previewNativeContext",async()=>{const id=current();clearNativeContext();const r=await api("native-context-preview",{id});if(selected!==id)return;const t=$("nativeContextText");t.dataset.chat=id;t.dataset.token=r.token;t.value=r.text;t.hidden=!r.count;$("transferNativeContext").hidden=!r.count;$("nativeContextStatus").textContent=r.count?r.count+" Studio messages ready for review. No model request. The original transcript may not display this reference.":r.note;status("Local context preview ready.");});
bind("transferNativeContext",async()=>{const t=$("nativeContextText"),id=current(),token=t.dataset.token;if(!token||t.dataset.chat!==id)throw Error("Preview this conversation again.");if(!confirm("Transfer exactly the reviewed Studio messages to the original Codex model history? Close other active Codex clients first. This can initialize existing native integrations, but does not request inference or guarantee visible transcript bubbles. Continue?")){status("Cancelled.");return;}try{const r=await api("native-context-transfer",{id,token,confirm:true});clearNativeContext();$("nativeContextStatus").textContent=r.note;status(r.note);}catch(e){clearNativeContext();$("nativeContextStatus").textContent=e.message;throw e;}});
bind("sendNative",sendNative);
$("send").onclick=()=>sendMessage(false);
$("openSmartProject").onclick=()=>{
 if(busy||queueWorking||queueSubmitting||loadingChat)return;
 if(!$("root").value){status("Set the workspace folder in Project & changes before starting a Smart workflow.");navigate("projects");return;}
 navigate("projects");$("codexSupervisor").checked=true;
 status("Smart project ready. Select files and tests, then run the multi-step project plan.");
 $("projectTask").focus();
};
$("retryMessage").onclick=()=>sendMessage(true);
bind("refreshChatHistory",async()=>{const id=current(),r=await api("refresh-native",{id,official:true});await load(id,false);$("historyCoverage").textContent+=" · "+r.source;status("Original refreshed: "+r.imported+" source messages · "+r.source+(r.partial?" · partial":""));});
bind("latestMessages",async()=>{await load(current(),false);status("Latest locally retained messages.");});
bind("olderMessages",async()=>{const id=current(),before=historyBefore;if(before===null)return;const c=await api("get-page",{id,before});if(current()!==id)return;const tr=$("transcript"),existing=Array.from(tr.children),height=tr.scrollHeight,scroll=tr.scrollTop;for(const m of c.items)showMessage(m,m.origin,m.index);for(const node of existing)tr.append(node);historyShown+=c.items.length;coverage(c);tr.scrollTop=scroll+tr.scrollHeight-height;status("Earlier messages loaded.");});
$("projectSuggest").onclick=()=>{$("task").value=$("projectTask").value;$("suggest").click();};
bind("suggest",async()=>{const r=await api("suggest",{id:current(),task:page==="projects"?$("projectTask").value:$("task").value});$("suggestions").replaceChildren();for(const f of r.files){const label=document.createElement("label");const box=document.createElement("input");box.type="checkbox";box.addEventListener("change",()=>{const chosen=new Set(lines("files"));if(box.checked)chosen.add(f.path);else chosen.delete(f.path);$("files").value=Array.from(chosen).join("\n");});const view=document.createElement("button");view.type="button";view.textContent="View";view.onclick=async()=>{if(busy)return;try{const r=await api("preview-file",{id:current(),path:f.path});$("filePreview").hidden=false;$("filePreview").textContent=r.path+"\n\n"+r.text.split("\n").map((l,i)=>String(i+1).padStart(4," ")+"  "+l).join("\n");}catch(e){status(e.message);}};label.append(box,document.createTextNode(f.path+" ("+f.bytes+" B)"),view);$("suggestions").append(label);}$("editPanel").open=true;navigate("projects");status("Suggested "+r.files.length+" files locally. Confirm which files may be read.");});
bind("plan",async()=>{const id=current();plan="";$("apply").hidden=true;$("diff").hidden=true;
 const r=await api("plan",{...route(),task:$("projectTask").value,files:lines("files"),new:lines("newFiles"),tests:lines("tests")});plan=r.plan;showDiff(r.diff);$("diff").hidden=false;$("apply").hidden=false;await load(id,false);const info=await api("list");setBudget(info.premium);await refreshUsage();status(r.tested?"Isolated tests passed. Review diff.":"Plan saved. Review diff before applying.");});
bind("reopenPlan",async()=>{const id=current();if(!$("savedPlans").value)throw Error("No saved plan selected.");const r=await api("plan-read",{id,plan:$("savedPlans").value});plan=$("savedPlans").value;showDiff(r.diff);$("diff").hidden=false;$("apply").hidden=r.applied;status(r.applied?"Plan already applied.":"Review this saved plan before applying.");});
async function refreshWorkflowCheckpoint(id){
 const w=await api("workflow-status",{id});
 if(selected!==id)return;
 $("resumeProjectWorkflow").hidden=!w.exists||w.phase==="blocked";
 $("discardProjectWorkflow").hidden=!w.exists;
 $("cancelAutoWorkflow").hidden=!w.auto_due;
 $("workflowCheckpoint").hidden=!w.exists;
 $("workflowCheckpoint").textContent=w.exists?"Saved checkpoint · "+w.done+"/"+w.total+" steps · "+w.model_requests+" model attempts · "+w.phase+(w.routing_notice?" · "+w.routing_notice:"")+(w.inflight?" · last request may have been interrupted: "+w.inflight:"")+(w.error?" · "+w.error:"")+(w.auto_due?" · auto-resume after "+new Date(w.auto_due*1000).toLocaleString():""):"";
 if(w.auto_plan&&!w.exists){$("workflowCheckpoint").hidden=false;$("workflowCheckpoint").textContent="Automatic workflow completed. Reopen its saved plan for review.";const list=await api("plans",{id});if(selected!==id)return;const sel=$("savedPlans");if(!Array.from(sel.options).some(o=>o.value===w.auto_plan)){for(const p of list.plans){if(!Array.from(sel.options).some(o=>o.value===p.id)){const o=document.createElement("option");o.value=p.id;o.textContent=(p.applied?"Applied":"Pending")+" · "+p.files.join(", ");sel.append(o);}}sel.value=w.auto_plan;}}
}
async function runProjectWorkflow(resume=false){
 const id=current(),useCodex=$("codexSupervisor").checked,reviewModel=$("localReviewer").value,files=lines("files");
 if(!resume&&!files.length)throw Error("Select the approved project files first.");
 if(resume&&!confirm("Resume the saved staged project with the same approved files and data permissions? A previously interrupted request may need to be repeated. Codex requires fresh authorization for remaining supervisor calls."))return;
 if(!resume&&!confirm("Run a bounded multi-step workflow on the selected files? "+(useCodex?(reviewModel?"Codex will use one authorized call for planning. ":"Codex will use up to two authorized calls for planning and review. "):"Planning uses free/local models. ")+(reviewModel?"Local review model: "+reviewModel+". ":"")+"Implementation uses eligible free/local models. Review the combined diff before applying it.")){status("Cancelled.");return;}
 plan="";$("apply").hidden=true;$("diff").hidden=true;
 const view=$("projectWorkflowStatus");view.hidden=false;view.textContent="Starting workflow…";$("projectStop").hidden=false;
 let running=true;const poll=async()=>{if(!running)return;try{const p=await api("progress");if(running)view.textContent=p.state+(p.model?" · "+p.model:"");}catch(e){}if(running)setTimeout(poll,700);};poll();
 try{const r=await api(resume?"project-resume":"project-workflow",{...route(),task:$("projectTask").value,files,new:lines("newFiles"),tests:lines("tests"),codex_supervisor:useCodex,review_model:reviewModel,auto_resume:$("autoWorkflowResume").checked,confirm:true});running=false;plan=r.plan;showDiff(r.diff);$("diff").hidden=false;$("apply").hidden=false;await load(id,false);const w=r.workflow;view.textContent=[w.routing_notice,w.review_notice].filter(Boolean).map(notice=>notice+"\n").join("")+"Planner: "+w.planner+"\n"+w.steps.map((s,i)=>(i+1)+". "+s.step+" · "+s.model).join("\n")+"\nReview: "+w.reviewer+" · "+w.review+"\nModel attempts: "+(w.model_requests??0)+(r.tested?"\nIsolated tests passed.":"\nNo acceptance tests were run.");status("Combined plan ready. Review before applying.");}
 catch(e){running=false;view.textContent=e.message;throw e;}
 finally{running=false;$("projectStop").hidden=true;try{const info=await api("list");setBudget(info.premium);await refreshUsage();await refreshWorkflowCheckpoint(id);}catch(e){}}
}
let workflowPollBusy=false;
setInterval(async()=>{if(workflowPollBusy||!uiReady||!selected||busy||page!=="projects")return;workflowPollBusy=true;try{await refreshWorkflowCheckpoint(selected);}catch(e){}finally{workflowPollBusy=false;}},2500);
bind("projectWorkflow",()=>runProjectWorkflow(false));
bind("resumeProjectWorkflow",()=>runProjectWorkflow(true));
bind("cancelAutoWorkflow",async()=>{const id=current();await api("workflow-auto-cancel",{id,confirm:true});await refreshWorkflowCheckpoint(id);status("Automatic resume cancelled. Checkpoint retained.");});
bind("discardProjectWorkflow",async()=>{if(!confirm("Discard the saved staged changes? No project source will be changed."))return;const id=current();await api("workflow-discard",{id,confirm:true});await refreshWorkflowCheckpoint(id);status("Checkpoint discarded.");});
$("projectStop").onclick=async()=>{try{const r=await api("project-stop");status(r.requested?"Stop requested; current model call may finish first.":"No project workflow is running.");}catch(e){status(e.message);}};
bind("apply",async()=>{if(!plan||!confirm("Apply these reviewed changes to the existing workspace?")){status("Cancelled.");return;}const id=current();const r=await api("apply",{id,plan,confirm:true});plan="";$("apply").hidden=true;await load(id,false);status("Applied: "+r.files.join(", ")+". Review git diff and run trusted tests.");});
(async()=>{if(!token){status("Open the private session URL printed by the launcher.");return;}try{const prefs=await api("preferences");applyPreferences(prefs);await refresh(prefs.last_chat);await providers();hydrateProvider($("provider").value);await refreshUsage();status("Ready. Import or create a conversation.");}catch(e){status(e.message);}finally{$("conversation").disabled=false;uiReady=true;syncOnReturn();}})();
</script></body></html>'''.replace("__STUDIO_VERSION__", VERSION)
