/* Um rastreador so: cada etapa avisa o painel (/painel) e o pixel da Meta com o mesmo nome e o mesmo codigo de evento.
   As respostas, o nome e a data de nascimento da pessoa nunca saem daqui. O painel recebe so o assunto escolhido (ex.: Dinheiro). */
window.RASTRO=(function(){
  const E=/*ETAPAS*/{}, Q=new URLSearchParams(location.search), mudo=/workers\.dev$/.test(location.hostname)||location.protocol==="file:";
  const le=(a,k)=>{try{return a.getItem(k)}catch(e){return null}}, poe=(a,k,v)=>{try{a.setItem(k,v)}catch(e){}}, L=(()=>{try{return localStorage}catch(e){}})(), S=(()=>{try{return sessionStorage}catch(e){}})();
  const novo=()=>{const b=new Uint8Array(12);crypto.getRandomValues(b);return [...b].map(x=>x.toString(16).padStart(2,"0")).join("");};
  let aid=le(L,"bussola-b-id"); if(!/^[a-f0-9]{24}$/.test(aid||"")){aid=novo();poe(L,"bussola-b-id",aid);}
  if(Q.has("teste")) Q.get("teste")==="0"?poe(L,"bussola-b-teste",""):poe(L,"bussola-b-teste","1");
  const teste=le(L,"bussola-b-teste")==="1";
  let feitas; try{feitas=new Set(JSON.parse(le(S,"bussola-b-feitas")||"[]"));}catch(e){feitas=new Set();}
  const ck=n=>(document.cookie.match(new RegExp("(?:^|; )"+n+"=([^;]+)"))||[])[1]||"";
  function origem(){ const o={}, K=["utm_source","utm_medium","utm_campaign","utm_content","utm_term","src","sck"]; K.forEach(k=>{if(Q.get(k))o[k]=Q.get(k).slice(0,120);});
    if(!Object.keys(o).length) try{JSON.parse(le(L,"bussola-b-origem")||"[]").forEach(([k,v])=>{if(K.includes(k))o[k]=String(v).slice(0,120);});}catch(e){} return o; }
  let fila=[], tm=0, ultima="capa", area="";
  function manda(){ clearTimeout(tm); tm=0; if(mudo||!fila.length) return; const ev=fila; fila=[]; const agora=Date.now();
    const c=JSON.stringify({aid,teste,area,origem:origem(),px:!!window.fbq,fbp:ck("_fbp"),fbc:ck("_fbc")||(Q.get("fbclid")?`fb.1.${agora}.${Q.get("fbclid")}`:""),eventos:ev.map(({t,...x})=>({...x,ha:agora-t}))});
    try{ fetch("/api/evento",{method:"POST",headers:{"Content-Type":"application/json"},body:c,keepalive:true}).catch(()=>{}); }catch(e){} }
  function etapa(cod,x){ if(!E[cod]) return; ultima=cod; if(x&&x.area) area=x.area; if(feitas.has(cod)) return; feitas.add(cod); poe(S,"bussola-b-feitas",JSON.stringify([...feitas]));
    const id=novo(), [meta,padrao]=E[cod];
    if(window.fbq&&!teste){ if(meta) fbq("trackCustom",meta,{etapa:cod},{eventID:id}); if(padrao) fbq("track",padrao,VALOR[padrao]||{},{eventID:id+"-p"}); }
    fila.push({cod,id,t:Date.now()}); if(cod==="checkout") manda(); else if(!tm) tm=setTimeout(manda,400); }
  const PROD={content_name:"Bussola Astrologica",content_category:"bussola-2",value:47,currency:"BRL"}, VALOR={ViewContent:PROD,InitiateCheckout:PROD,Lead:{content_name:"Carta da Bussola"}};
  const DE={QuizVideo:"videofim",QuizResultado:"carta",VslAbre:"vsl",VslVolta:"vsl",VslInicio:"vslplay",Vsl25:"vsl25",Vsl50:"vsl50",Vsl75:"vsl75",VslPitch:"oferta",VslFim:"vslfim"};
  /* recebe os avisos que o quiz ja dava */
  function aviso(n,x){ if(n==="QuizEtapa") return etapa(x.etapa,x); if(DE[n]){ etapa(DE[n]); if(n==="VslVolta"&&x&&x.pitch) etapa("oferta"); return; }
    if(n==="QuizInicio"||n==="QuizContinua"||n==="QuizPadrao") return; if(window.fbq&&!teste) fbq("trackCustom",n,x||{}); }
  addEventListener("pagehide",manda); document.addEventListener("visibilitychange",()=>{if(document.hidden)manda();});
  document.addEventListener("click",e=>{ if(e.target.closest&&e.target.closest('a[href*="pay.hotmart.com"]')) etapa("checkout"); },true);
  let pulsos=0; setInterval(()=>{ if(!document.hidden&&pulsos++<120){ fila.push({cod:ultima,pulso:1,t:Date.now()}); manda(); } },30000);
  return {aid,teste,etapa,aviso};
})();
