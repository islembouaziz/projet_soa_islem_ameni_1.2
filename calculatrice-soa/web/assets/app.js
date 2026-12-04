(function () {
  'use strict';
  const API = location.protocol === 'file:' ? 'http://127.0.0.1:8100' : location.origin;
  const SOAP_NS='http://schemas.xmlsoap.org/soap/envelope/';
  const SERVICE_NS='https://calceo.fr/ws/';
  const narrator=new FrenchNarrator(); narrator.bindControls();
  const form=document.querySelector('#calculatorForm');
  const a=document.querySelector('#numberA'), b=document.querySelector('#numberB');
  const result=document.querySelector('#result'), error=document.querySelector('#error');
  const button=document.querySelector('#calculateButton'), readButton=document.querySelector('#speakResult');
  const symbols={add:'+',subtract:'−',multiply:'×',divide:'÷'};
  const spoken={add:'plus',subtract:'moins',multiply:'multiplié par',divide:'divisé par'};
  let last=null, sequence=0, controller=null;
  const history=[];
  const currentRoute=()=>form.elements.route.value;
  const operation=()=>form.elements.operation.value;
  const french=value=>String(value).replace('.',',');
  function number(text) {
    const normalized=text.trim().replace(',','.');
    if(!/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)$/.test(normalized)) throw new Error('Saisissez deux nombres valides, avec une virgule ou un point.');
    if(Math.abs(Number(normalized))>1e12 || (normalized.split('.')[1]||'').length>12) throw new Error('Utilisez au maximum 12 décimales et une valeur absolue inférieure ou égale à 10¹².');
    return normalized.replace(/^\+/,'');
  }
  async function fetchWithTimeout(url,options={}) {
    const timeout=new AbortController(); const timer=setTimeout(()=>timeout.abort(),7000);
    const forward=()=>timeout.abort(); options.signal?.addEventListener('abort',forward,{once:true});
    try { return await fetch(url,{...options,signal:timeout.signal}); }
    finally {clearTimeout(timer);options.signal?.removeEventListener('abort',forward);}
  }
  const getText=(doc,name)=>doc.getElementsByTagNameNS('*',name)[0]?.textContent;
  function soapBody(first,second,op) {
    const doc=document.implementation.createDocument(SOAP_NS,'soap:Envelope',null);
    const body=doc.createElementNS(SOAP_NS,'soap:Body');
    const calculate=doc.createElementNS(SERVICE_NS,'tns:calculate');
    for(const [key,value] of Object.entries({a:first,b:second,operation:op})) {
      const element=doc.createElement(key); element.textContent=value; calculate.append(element);
    }
    body.append(calculate);doc.documentElement.append(body);
    return new XMLSerializer().serializeToString(doc);
  }
  async function compute(first,second,op,route,signal) {
    let response,requestBody;
    if(route==='soap') {
      const entryResponse=await fetchWithTimeout(API+'/registry/CalculatorService',{signal});
      if(!entryResponse.ok) throw new Error('Le service SOAP n’est pas encore publié dans l’annuaire. Démarrez les services.');
      const entry=await entryResponse.json();
      requestBody=soapBody(first,second,op);
      document.querySelector('#requestMessage').textContent=requestBody;
      response=await fetchWithTimeout(entry.endpoint,{method:'POST',headers:{'Content-Type':'text/xml; charset=utf-8',SOAPAction:'""'},body:requestBody,signal});
      const xml=await response.text();document.querySelector('#responseMessage').textContent=xml;
      const doc=new DOMParser().parseFromString(xml,'application/xml');
      if(getText(doc,'parsererror')) throw new Error('La réponse SOAP est illisible.');
      if(doc.getElementsByTagNameNS('*','Fault').length) throw new Error(getText(doc,'faultstring')||'Le service SOAP a signalé une erreur.');
      if(!response.ok) throw new Error('Le service SOAP n’a pas pu effectuer le calcul.');
      return {value:getText(doc,'value'),expression:getText(doc,'expression'),operation:getText(doc,'operation'),rounded:getText(doc,'rounded')==='true'};
    }
    requestBody=JSON.stringify({a:first,b:second,operation:op},null,2);
    document.querySelector('#requestMessage').textContent=requestBody;
    response=await fetchWithTimeout(API+'/calculate',{method:'POST',headers:{'Content-Type':'application/json'},body:requestBody,signal});
    const json=await response.json();document.querySelector('#responseMessage').textContent=JSON.stringify(json,null,2);
    if(!response.ok) throw new Error(json.detail?.message||'Vérifiez les nombres et l’opération demandée.');
    return json;
  }
  function reset() {
    sequence++; controller?.abort(); narrator.stop(); last=null; readButton.disabled=true;
    result.textContent='—'; result.classList.remove('compact'); error.hidden=true;
    document.querySelector('#resultExpression').textContent='Le résultat apparaîtra ici.';
    document.querySelector('#resultRoute').textContent='Prêt pour votre calcul';
    document.querySelector('#resultNote').textContent='Le calcul est exécuté par le service.';
    button.disabled=false;button.innerHTML='Calculer <span aria-hidden="true">↗</span>';
    document.querySelector('#between').textContent=symbols[operation()];
    const soap=currentRoute()==='soap';
    document.querySelector('#soapStep').hidden=!soap;
    document.querySelector('#pythonNumber').textContent=soap?'3':'2';
    document.querySelector('#journeyDescription').textContent=soap?'SOAP décrit l’appel en XML. Java le transmet à Python en JSON.':'REST transmet directement vos nombres à Python en JSON. La logique de calcul est la même.';
  }
  form.addEventListener('input',reset);
  form.addEventListener('submit',async event=>{
    event.preventDefault();
    const run=++sequence;
    controller?.abort();controller=new AbortController();narrator.stop();
    last=null;readButton.disabled=true;error.hidden=true;
    result.textContent='…';document.querySelector('#resultExpression').textContent='Calcul en cours…';
    button.disabled=true;button.textContent='Calcul en cours…';
    try {
      const first=number(a.value),second=number(b.value),op=operation(),route=currentRoute();
      const started=performance.now();
      const value=await compute(first,second,op,route,controller.signal);
      if(run!==sequence) return;
      if(typeof value.value!=='string'||! /^-?\d+(?:\.\d+)?$/.test(value.value)) throw new Error('Le service a renvoyé un résultat invalide.');
      last={...value,a:first,b:second,operation:op,route};
      result.textContent=french(value.value);result.classList.toggle('compact',value.value.length>15);
      document.querySelector('#resultExpression').textContent=french(value.expression);
      document.querySelector('#resultRoute').textContent=`${route.toUpperCase()} · ${Math.round(performance.now()-started)} ms`;
      document.querySelector('#resultNote').textContent=value.rounded?'Division arrondie à 12 décimales.':'Résultat calculé par le service Python.';
      const panel=document.querySelector('#resultPanel');panel.classList.remove('fresh');void panel.offsetWidth;panel.classList.add('fresh');
      readButton.disabled=false;
      history.unshift(last);history.splice(4);renderHistory();
    } catch(problem) {
      if(run!==sequence) return;
      result.textContent='—';document.querySelector('#resultExpression').textContent='Aucun résultat disponible.';
      document.querySelector('#resultRoute').textContent='Calcul non effectué';
      error.textContent=problem.name==='AbortError'?'Le service a mis trop de temps à répondre. Vérifiez sa disponibilité.':problem instanceof TypeError?'Connexion impossible. Vérifiez que les services Calcéo sont démarrés.':problem.message;
      error.hidden=false;
    } finally {if(run===sequence){button.disabled=false;button.innerHTML='Calculer <span aria-hidden="true">↗</span>';}}
  });
  function renderHistory() {
    document.querySelector('#historyEmpty').hidden=history.length>0;
    const list=document.querySelector('#history');list.replaceChildren();
    for(const entry of history) {
      const li=document.createElement('li'),expression=document.createElement('span'),value=document.createElement('strong'),route=document.createElement('small');
      expression.className='history-expression';expression.textContent=french(entry.expression);
      value.textContent='= '+french(entry.value);route.textContent=entry.route.toUpperCase()+(entry.rounded?' · arrondi':'');
      li.append(expression,value,route);list.append(li);
    }
  }
  readButton.addEventListener('click',()=>{
    if(last) narrator.speak(`${french(last.a)} ${spoken[last.operation]} ${french(last.b)} égale ${french(last.value)}. ${last.rounded?'Le résultat est arrondi à douze décimales.':''}`);
  });
  document.querySelector('#explain').addEventListener('click',()=>narrator.speak(currentRoute()==='soap'?
    'Vous avez choisi le parcours SOAP. Le navigateur découvre le service dans l’annuaire, puis envoie un message XML à Java. Java transmet les nombres en JSON à Python. Le service Python calcule et le résultat revient par le même chemin.':
    'Vous avez choisi le parcours REST. Le navigateur transmet directement les nombres en JSON à FastAPI. Le service Python valide les données, effectue le calcul décimal et renvoie le résultat.'));
  document.querySelector('#stopVoice').addEventListener('click',()=>narrator.stop());
  async function status() {
    const refresh=document.querySelector('#refresh');refresh.disabled=true;
    const checks=[['restStatus',API+'/health'],['soapStatus','http://127.0.0.1:7100/CalculatorService?wsdl']];
    await Promise.allSettled(checks.map(async([id,url])=>{
      const element=document.getElementById(id);element.dataset.state='checking';
      try {const response=await fetchWithTimeout(url);element.dataset.state=response.ok?'ready':'down';}
      catch(_){element.dataset.state='down';}
      element.textContent=`● ${id==='restStatus'?'REST':'SOAP'} ${element.dataset.state==='ready'?'disponible':'indisponible'}`;
    }));
    refresh.disabled=false;
  }
  document.querySelector('#refresh').addEventListener('click',status);
  status();
})();
