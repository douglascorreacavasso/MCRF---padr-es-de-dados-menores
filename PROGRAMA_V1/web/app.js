// SUTIL · interface (Claude, 20/11/2026). Telas do desenho V2: Início, Entrada, Fonte Mega, Pista, Varredura, Achados (+ Detalhe),
// Ponte 15, Treino, Grafo, Régua, Relatório, Configurações, Ajuda. Tudo em português, letras grandes, offline.
'use strict';
const ABAS = [['inicio', 'Início', 'estrela'], ['entrada', 'Entrada', 'lista'], ['mega', 'Fonte Mega', 'dado'], ['pista', 'Pista', 'alvo'], ['varredura', 'Varredura', 'busca'], ['achados', 'Achados', 'fio'],
  ['ponte', 'Ponte 15', 'compartilhar'], ['treino', 'Treino', 'camada'], ['grafo', 'Grafo', 'grafo'], ['regua', 'Régua', 'regua'], ['codigo', 'Código', 'raiox'], ['|'],
  ['relatorio', 'Relatório', 'nota'], ['config', 'Configurações', 'engrenagem'], ['ajuda', 'Ajuda', 'livro']];
const E = { aba: 'inicio', res: null, tipo: null, entrada: null };
const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
async function api(acao, dados = {}) {
  const r = await fetch('/api/sutil/' + acao, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(dados) });
  const j = await r.json(); if (!r.ok) throw new Error(j.erro || ('erro ' + r.status)); return j;
}
// Embed read-only campaign observation in an existing native panel.
function campaignView(host,request,style="MRC") {
 if(host.querySelector(":scope > [data-native-campaign-view]"))return;
 const p=document.createElement("section");p.dataset.nativeCampaignView="1";p.className=style==="MRC"?"vidro painel":"caixa";
 const el=(tag,text)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;return e;};
 const header=el("h3","Campanhas em acompanhamento · somente leitura");
 const description=el("p","Lotes externos: os trabalhadores existentes continuam independentes. Checkpoints não comprovam resultado ou treino.");description.className="sub";
 const refresh=el("button","Atualizar observação"),status=el("p"),rows=el("div");refresh.className="bt sec";status.setAttribute("role","status");p.append(header,description,refresh,status,rows);host.append(p);
 const labels={manifest_or_path_hold:"Retido: manifesto ou caminho",directory_hold:"Pasta indisponível",checkpoint_conflict:"Checkpoints inválidos ou regressão",checkpoints_complete:"Todos os checkpoints presentes · validação final pendente",pause_requested:"Pausa solicitada · não confirma parada",progress_observed:"Avanço observado",recent_checkpoint:"Checkpoint recente · processo não comprovado",no_recent_progress:"Sem avanço recente",awaiting_checkpoint:"Aguardando primeiro checkpoint"};
 let busy=false,timer;
 async function poll(){
  if(busy||!p.isConnected)return;clearTimeout(timer);if(document.visibilityState==="hidden"){timer=setTimeout(poll,15000);return;}busy=true;refresh.disabled=true;
  try{
   const d=await request();if(d.schema!=="campanha-observada/1"||!Array.isArray(d.rows))throw Error("Resposta incompatível");
   rows.replaceChildren();
   status.textContent=d.configured?"Observação em "+new Date(d.observed_at*1000).toLocaleString("pt-BR"):"Sem descritor autorizado ou descritor inválido · nada iniciado";
   for(const r of d.rows){
    const box=el("div");box.className="caixa";const progress=el("progress");progress.max=r.total_lots;progress.setAttribute("aria-label",r.id+" "+r.engine);
    if(Number.isInteger(r.accepted_lots))progress.value=r.accepted_lots;else progress.hidden=true;
    box.append(el("h4",r.id+" · "+r.engine),el("p",labels[r.status]||"Estado desconhecido"),progress,
     el("p",(r.accepted_lots===null?"—":r.accepted_lots.toLocaleString("pt-BR"))+" / "+r.total_lots.toLocaleString("pt-BR")+" lotes; "+(r.accepted_evaluations===null?"—":r.accepted_evaluations.toLocaleString("pt-BR"))+" / "+r.total_evaluations.toLocaleString("pt-BR")+" avaliações de lotes. Rejeitados: "+(r.rejected_files??"—")));
    rows.append(box);
   }
  }catch(e){rows.replaceChildren();status.textContent="Observação indisponível; progresso não confirmado.";}
  finally{busy=false;refresh.disabled=false;if(p.isConnected)timer=setTimeout(poll,15000);}
 }
 refresh.onclick=poll; // first request occurs after host mounting, no worker control.
 requestAnimationFrame(poll);
}

function nativeTechnical(host){
 const box=document.createElement("section");box.className="caixa";box.dataset.nativeTechnical="1";
 const el=(tag,text)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;return e;};
 const heading=el("h3","Modo técnico · análise de benchmarks"),note=el("p","Somente conjuntos civis de benchmark; mantém protocolo de confirmação independente. Não usar dados pessoais, saúde, finanças ou apostas.");note.className="sub";
 const state=el("p","Verificando perfil…");state.setAttribute("role","status");const mode=el("select");mode.setAttribute("aria-label","Modo técnico");
 for(const [id,text] of [["simple","Simples · quatro hipóteses"],["blocks","Blocos independentes"]]){const o=el("option",text);o.value=id;mode.append(o);}
 const input=el("textarea");input.setAttribute("aria-label","JSON de benchmark");input.placeholder="JSON de descoberta e confirmação";
 const macro=el("textarea");macro.setAttribute("aria-label","Macro opcional");macro.placeholder="Macro opcional (JSON)";
 const reg=el("input");reg.type="checkbox";const lreg=el("label","Registrar laudo ");lreg.append(reg);
 const cain=el("input");cain.type="checkbox";const lc=el("label","Propor revisão CAIN ");lc.append(cain);
 const protocol=el("input");protocol.placeholder="Recibo de protocolo opcional";protocol.setAttribute("aria-label","Recibo protocolo");
 const independent=el("input");independent.type="checkbox";const li=el("label","Confirmo lotes independentes ");li.append(independent);
 const demo=el("button","Carregar exemplo sintético"),run=el("button","Analisar e verificar"),review=el("button","Revisar com CAIN"),exp=el("button","Exportar laudo"),read=el("button","Consultar estado");
 for(const b of [demo,run,review,exp,read]){b.className="bt sec";b.disabled=true;}
 const file=el("input");file.type="file";file.accept=".json,application/json";file.setAttribute("aria-label","Arquivo JSON de benchmark");file.hidden=true;const filePick=el("button","Abrir JSON");filePick.className="bt sec";filePick.onclick=()=>file.click();const fileName=el("span","Nenhum arquivo selecionado");fileName.className="sub native-file-name";file.onchange=async()=>{const f=file.files[0];if(!f)return;if(f.size>262144){state.textContent="Arquivo acima de 256 KiB.";return;}input.value=await f.text();fileName.textContent=f.name;};
 const summary=el("div");summary.setAttribute("role","status");const result=el("pre");result.style.whiteSpace="pre-wrap";const details=el("details");details.append(el("summary","Recibo completo (JSON)"),result);
 const feedback=el("div");let last=null,lastSaved=false,available=false,busy=false,lastMode=null;
 const warn=el("p","O perfil técnico é separado e não substitui o histórico SUTIL.");
 const setup=el("div");setup.className="native-technical-row";setup.append(mode,file,filePick,fileName);const inputs=el("div");inputs.className="native-technical-fields";inputs.append(input,macro,lreg,lc,protocol,li);const controls=el("div");controls.className="native-technical-row native-technical-actions";controls.append(demo,run,review,exp,read);box.append(heading,note,state,setup,inputs,controls,warn,summary,details,feedback);host.append(box);
 const sync=()=>{const blocks=mode.value==="blocks";macro.hidden=lc.hidden=protocol.hidden=li.hidden=!blocks;demo.disabled=run.disabled=read.disabled=filePick.disabled=!available||busy;review.disabled=!available||busy||!last||lastMode!=="blocks";exp.disabled=!available||busy||!lastSaved;};
 const show=(obj)=>{feedback.replaceChildren();summary.replaceChildren();result.textContent=JSON.stringify(obj,null,2);
 const report=obj?.resultado;if(report&&Array.isArray(report.achados)){summary.append(el("h4","Evidência · "+report.achados.length+" hipóteses"),el("p","Recibo "+report.event_id+(obj.gravado?" · laudo registrado":" · não registrado")+(obj.reuso_cache?" · reuso do cache":"")));
 const table=el("table"),head=el("tr");for(const h of ["Hipótese","Descoberta / confirmação","q descoberta / confirmação","Estado"])head.append(el("th",h));table.append(head);
 for(const a of report.achados){const tr=el("tr");for(const v of [a.id,(a.n_descoberta??"—")+" / "+(a.n_confirmacao??"—"),(a.q_descoberta??"—")+" / "+(a.q_confirmacao??"—"),a.estado])tr.append(el("td",String(v??"—")));table.append(tr);}summary.append(table);
 }else if(obj?.note)summary.append(el("p",obj.note));else if(Number.isInteger(obj?.relatorios))summary.append(el("p",obj.relatorios+" laudos registrados."));
 const options=obj?.cain?.alternatives||obj?.alternatives||[];if(Array.isArray(options))for(const o of options){if(typeof o.receipt!=="string")continue;const card=el("div",JSON.stringify(o.protocol||{}));const use=el("button","Preparar nova validação");use.className="mini";use.onclick=()=>{protocol.value=o.receipt;independent.checked=false;state.textContent="Cole novos lotes independentes; não há confirmação.";};card.append(use);for(const ok of [true,false]){const b=el("button",ok?"Útil":"Não útil");b.className="mini";b.onclick=()=>action(async()=>{show(await api("technical_feedback",{receipt:o.receipt,ok}));});card.append(b);}feedback.append(card);}};
 async function action(fn){if(!available||busy)return;busy=true;sync();try{await fn();state.textContent="Resposta da bancada integrada.";}catch(e){state.textContent="Não executado: "+e.message;}finally{busy=false;sync();}}
 mode.onchange=()=>{last=null;lastSaved=false;lastMode=null;sync();};
 demo.onclick=()=>action(async()=>{input.value=JSON.stringify(await api(mode.value==="blocks"?"technical_demo_blocks":"technical_demo"),null,2);});
 run.onclick=()=>action(async()=>{last=null;lastSaved=false;lastMode=null;const d={dataset:JSON.parse(input.value),registrar:reg.checked};if(mode.value==="blocks"){d.macro=macro.value.trim()?JSON.parse(macro.value):null;d.cain=cain.checked;d.cainProtocol=protocol.value.trim()?{receipt:protocol.value.trim(),independent:independent.checked}:null;}const o=await api(mode.value==="blocks"?"technical_blocks":"technical_simple",d);last=o.resultado?.event_id||null;lastMode=mode.value;lastSaved=o.gravado===true;show(o);});
 review.onclick=()=>action(async()=>show(await api("technical_review",{event:last})));
 read.onclick=()=>action(async()=>show(await api("technical_status",{})));
 exp.onclick=()=>action(async()=>{const r=await api("technical_export",{event:last});if(!r)throw Error("Laudo não encontrado");const u=URL.createObjectURL(new Blob([JSON.stringify(r,null,2)],{type:"application/json"}));const a=el("a");a.href=u;a.download="mrcf-laudo-"+last+".json";a.click();setTimeout(()=>URL.revokeObjectURL(u),30000);});
 api("technical_profile",{}).then(x=>{available=x.configured===true&&x.ready===true;state.textContent=available?"Perfil técnico autorizado · nenhuma análise iniciada.":"Perfil técnico não configurado · controles retidos.";sync();}).catch(()=>{state.textContent="Bancada técnica indisponível.";sync();});sync();
}

function tela(html) {
 const host=$('#conteudo');host.innerHTML=html;
 if(E.aba==="varredura"){campaignView(host,()=>api("campaign_observation",{}),"MRCF");nativeTechnical(host);}
}

function erro(e) { tela(`<div class="erro"><b>Não deu certo:</b> ${esc(e.message || e)}</div>`); }
function abas() {
  $('#abas').innerHTML = '<span class="marca">SUTIL</span>' + ABAS.map(([k, t, i]) => k === '|' ? '<span class="sep"></span>' : `<button data-aba="${k}" class="${k === E.aba ? 'on' : ''}">${typeof ico === 'function' ? ico(i, 20) : ''}${t}</button>`).join('');
  const a = ABAS.find(x => x[0] === E.aba); $('#titulo-tela').textContent = 'SUTIL · Padrões sutis (MCR Leve) — ' + (a ? a[1] : '');
}
function ir(aba, foco) { E.aba = aba; abas(); (TELAS[aba] || TELAS.inicio)(foco).catch(erro); }
document.addEventListener('click', ev => {
  const b = ev.target.closest('[data-aba],[data-acao]'); if (!b) return;
  if (b.dataset.aba) return ir(b.dataset.aba, b.dataset.foco);
  const f = ACOES[b.dataset.acao]; if (f) { ev.preventDefault(); Promise.resolve(f(b)).catch(erro); }
});
function pd(frase) { return esc(frase).replace(/^(Poucos dados \(\d+\):)/, '<span class="pd">$1</span>'); }
function cartao(x, classe, tag) {
  const fb = x.id ? `<button class="mini" data-acao="detalhe" data-id="${x.id}">detalhe e gráfico</button>
    <button class="mini" data-acao="fb" data-id="${x.id}" data-t="e_sorte">é sorte</button><button class="mini" data-acao="fb" data-id="${x.id}" data-t="ja_sabia">já sabia</button>
    <button class="mini" data-acao="fb" data-id="${x.id}" data-t="nao_faz_sentido">não faz sentido</button><button class="mini" data-acao="fb" data-id="${x.id}" data-t="desconfiado">continua desconfiado</button>` : '';
  return `<div class="frase ${classe}"><div>${pd(x.frase_final || x.frase)}${tag ? `<span class="tag ${classe || 'ok'}">${tag}</span>` : ''}</div>
    ${x.ja_disse ? `<div class="sub">${esc(x.ja_disse)}</div>` : ''}<div class="sub" style="font-size:15px">${esc(x.nome_familia || x.familia || '')}</div><div id="fb-${x.id}">${fb}</div></div>`;
}
function todos() { const r = E.res || {}; return [...(r.passaram || []), ...(r.defeitos || []), ...(r.quase || [])]; }

const TELAS = {
  async inicio() {
    const r = await api('inicio');
    $('#st-nucleo').textContent = 'núcleo de acaso v' + r.nucleo; $('#st-fila').textContent = 'fila do 15: ' + (r.ponte.na_fila || []).length + ' pacote(s)';
    tela(`<h1>SUTIL · padrões sutis</h1><p class="sub">O 15 (MCR) olha a massa; o SUTIL olha o miúdo: um par que volta, um ritmo, um grupo de linhas que foge do resto, um defeito que se repete. Cada frase diz com quantos dados e qual a chance de ser sorte.</p>
      <div class="grade">
        <button class="bt" data-aba="entrada">Colar uma tabela</button><button class="bt" data-aba="mega">Fonte Mega</button>
        <button class="bt sec" data-aba="pista">Dar uma pista</button><button class="bt sec" data-aba="treino">Dados dos outros programas</button></div>
      <h2>Últimas análises</h2><div class="caixa">${(r.ultimas || []).length ? `<table><tr><th>quando</th><th>fonte</th><th>linhas</th><th>testes</th><th>passaram</th></tr>${r.ultimas.map(u => `<tr><td>${esc(u.quando)}</td><td>${esc(u.fonte)}</td><td>${u.linhas ?? ''}</td><td>${u.testes}</td><td>${u.passaram}</td></tr>`).join('')}</table>` : '<span class="sub">nenhuma ainda</span>'}</div>
      <div class="grade"><div class="kpi"><b>${r.grafo.gep_episodios ?? '-'}</b><small>episódios no grafo (${r.grafo.gep_nos ?? '-'} nós)</small></div>
        <div class="kpi"><b>${(r.ponte.na_fila || []).length}</b><small>pacotes esperando o 15 · ${(r.ponte.voltas || []).length} voltas</small></div>
        <div class="kpi ${r.regua && r.regua.F !== 'liberado' ? 'av' : ''}"><b>${r.regua ? esc(r.regua.F) : 'não rodou'}</b><small>régua do acaso <button class="mini" data-aba="regua">abrir régua</button></small></div></div>`);
  },
  async entrada(foco) {
    tela(`<h1>Entrada · entendi assim</h1><div class="caixa"><p>Cole aqui uma tabela do Excel, de um CSV ou uma lista (até 50.000 linhas × 60 colunas).</p>
      <textarea id="colado" placeholder="cole aqui (Ctrl+V)"></textarea>
      <div style="margin-top:8px">De onde vem esta tabela? <input id="origem" size="40" placeholder="ex.: relatório de vendas de outubro"></div>
      <p style="margin-top:12px">Ou abra um arquivo (CSV, TXT ou XLSX só com valores): <input id="caminho" size="60" placeholder="E:\\pasta\\arquivo.csv"></p>
      <button class="bt" data-acao="ler">Ler a tabela</button></div><div id="entendi"></div>`);
    if (foco === 'caminho') $('#caminho').focus(); else $('#colado').focus();
    if (E.entrada) mostrarEntrada(E.entrada);
  },
  async mega() {
    const f = await api('fonte_mega');
    tela(`<h1>Fonte Mega</h1><div class="aviso">${esc(f.aviso)}</div>
      <div class="caixa"><p>Pasta só de leitura: <span class="sub">${esc(f.pasta)}</span> ${f.existe ? '' : '<b class="er">(não encontrei a fonte limpa)</b>'}</p>
      <p>Divisão fixada antes de olhar: o SUTIL procura em <b>${f.inicio}–${f.fim}</b>; os concursos depois disso ficam <b>guardados para o 15</b> conferir.</p>
      <p>De <input id="m-ini" value="${f.inicio}" size="6"> a <input id="m-fim" value="${f.fim}" size="6">
      &nbsp; Pista (opcional): <input id="m-pista" size="50" placeholder="quando sai a 53, a 10 volta em 2 a 4 concursos"></p>
      <button class="bt" data-acao="mega">Usar recorte e achar</button> <button class="bt sec" data-aba="ponte">O que o 15 já sabe</button></div>
      <h2>Arquivos da pasta</h2><div class="caixa"><table><tr><th>arquivo</th><th>tamanho</th><th>situação</th></tr>${f.arquivos.map(a => `<tr><td>${esc(a.arquivo)}</td><td>${(a.tamanho / 1024).toFixed(0)} KB</td><td>${esc(a.nota)}</td></tr>`).join('')}</table></div>`);
  },
  async pista(foco) {
    tela(`<h1>Pista · o que você desconfia?</h1><div class="caixa"><input id="p-frase" style="width:100%" placeholder="ex.: quando sai a 53, a 10 volta em 2 a 4 concursos · ou: A + 20 = resultado">
      <div style="margin-top:10px"><button class="bt sec" data-acao="p_entender">O que entendi</button> <button class="bt" data-acao="p_testar">Testar a pista primeiro</button></div>
      <div id="p-saida" style="margin-top:12px"></div></div>
      <div class="caixa sub">Como a pista é tratada: 1) testada primeiro e à parte (1 teste, sem se misturar na varredura); 2) o que não está na tabela entra como <b>variável fantasma</b> (hipótese, nunca dado); 3) como você viu a ideia nestes mesmos dados, fica <b>pista não confirmada</b> até o 15 conferir em dados guardados.
      <br>Fórmula: aceita números, nomes de coluna, + − × ÷ ^, mod, abs, mín, máx. Nada é executado como código (ex.: <span class="log">__import__('os')</span> é recusado).
      <br>Sem tabela aberta, a pista vale para a Mega.</div>`);
    $('#p-frase').focus(); if (foco === 'formula') $('#p-frase').placeholder = 'fórmula: (A + B) mod 9 = C';
  },
  async varredura() {
    const r = E.res;
    if (!r) return tela('<h1>Varredura</h1><div class="caixa">Nenhuma análise ainda. Cole uma tabela ou use a Fonte Mega.</div>');
    const fam = r.por_familia ? Object.entries(r.por_familia).map(([k, v]) => `<tr><td>${k}</td><td>${v}</td></tr>`).join('') : '';
    tela(`<h1>Varredura</h1><div class="grade"><div class="kpi"><b>${r.testes}</b><small>testes feitos (todos entram na conta do acaso)</small></div>
      <div class="kpi"><b>${r.segundos}s</b><small>tempo · ${r.embaralhamentos || r.simulacoes} ${r.simulacoes ? 'Megas simuladas' : 'embaralhamentos por teste'}</small></div></div>
      ${fam ? `<div class="caixa"><table><tr><th>família</th><th>testes</th></tr>${fam}</table></div>` : ''}
      <h2>Registro</h2><div class="caixa log">${(r.registro || []).map(esc).join('\n')}</div><button class="bt" data-aba="achados">Ver achados</button>`);
  },
  async achados() {
    const r = E.res;
    if (!r) return tela('<h1>Achados</h1><div class="caixa">Nenhuma análise ainda.</div>');
    const mega = E.tipo === 'mega';
    let h = `<h1>Achados</h1>${mega ? `<div class="aviso">${esc(r.aviso)}</div>` : ''}
      <div class="grade" style="margin:12px 0"><div class="kpi"><b>${r.testes.toLocaleString('pt-BR')}</b><small>testes feitos nesta ${mega ? 'Mega' : 'tabela'}</small></div>
      <div class="kpi"><b>${r.passaram.length}</b><small>passaram o ajuste dos ${r.testes.toLocaleString('pt-BR')}</small></div>
      ${r.pista ? `<div class="kpi av"><b>${Math.round(r.pista.p * 100)}/100</b><small>sua pista: ${esc(r.pista.estado)}</small></div>` : ''}
      <div class="kpi"><b>0</b><small>palpites de jogo (não é o objetivo)</small></div></div>`;
    if (r.ja_vista) h += `<div class="aviso">${esc(r.ja_vista)}</div>`;
    if (r.pista) h += `<h2>Sua pista · à parte</h2><div class="frase pista">${pd(r.pista.frase)}<span class="tag pista">${esc(r.pista.estado)}</span></div>`;
    h += '<h2>Passaram o ajuste</h2>' + (r.passaram.length ? r.passaram.map(x => cartao(x, '', x.confirmado === undefined ? 'candidato' : (x.confirmado ? 'confirmado' : 'não se repetiu'))).join('') : '<div class="caixa">Nenhum. <b>Resultado: não difere do acaso</b> em tudo o que foi testado.</div>');
    if ((r.defeitos || []).length) h += '<h2>Defeitos de dado</h2>' + r.defeitos.map(x => cartao(x, 'def', 'defeito de dado')).join('');
    if ((r.formato || []).length) h += '<h2>Formato do jogo (não é padrão)</h2>' + r.formato.map(f => `<div class="frase formato">${esc(f.frase)}<span class="tag formato">formato do jogo</span></div>`).join('');
    if ((r.quase || []).length) h += `<h2>Não passaram (os mais fortes)</h2><p class="sub">Com ${r.testes.toLocaleString('pt-BR')} testes, uns ${r.esperado_quase} "quase achados" assim são esperados só por sorte.</p>` + r.quase.slice(0, 8).map(x => cartao(x, 'quase', 'não passou')).join('');
    h += `<div style="margin-top:14px"><button class="bt" data-aba="relatorio">Relatório</button> <button class="bt sec" data-aba="ponte">Conferir no 15</button> <button class="bt sec" data-aba="grafo">O que foi aprendido</button></div>`;
    tela(h);
  },
  async ponte() {
    const e = await api('estado15');
    tela(`<h1>Ponte com o 15 (MCR grande)</h1><div class="caixa">O SUTIL manda <b>pistas</b> ao 15 num pacote <b>TROCA_MCR v1</b> (referência à tabela, tipos sem colunas pessoais, achados com N, chance de acaso, número de testes, recorte, versão do núcleo e impressão digital). O 15 confere na parte guardada; só então vira padrão. Pacote repetido ou incompleto é recusado.
      <div style="margin-top:10px"><button class="bt" data-acao="ao15" ${E.res ? '' : 'disabled'}>Pôr na fila do 15</button></div><div id="p15"></div></div>
      <h2>Fila</h2><div class="caixa">${e.na_fila.length ? e.na_fila.map(esc).join('<br>') : '<span class="sub">vazia</span>'}<div class="sub">pasta: ${esc(e.pasta)} · o lado do 15 roda <span class="log">conferir_no_15.py</span> pela fila do executor (um processo pesado por vez)</div></div>
      <h2>Voltas do 15</h2><div class="caixa">${e.voltas.filter(v => v.contrato && v.contrato.includes('volta')).map(v => `<p><b>${esc(v.quando)}</b> · guardada: ${v.guardada} concursos · ${v.achados.map(a => esc(a.titulo) + (a.confirmado ? ' <span class="tag ok">confirmado</span>' : ' <span class="tag nao">não se repetiu</span>')).join(', ') || 'nenhum achado para conferir'}${v.pista ? '<br>pista: ' + esc(v.pista.frase) : ''}</p>`).join('') || '<span class="sub">nenhuma ainda</span>'}</div>`);
  },
  async treino() {
    const t = await api('treino');
    tela(`<h1>Treino com outros programas</h1><p class="sub">Só leitura. As tabelas que os outros programas deixam em ENTRADA_DOS_PROGRAMAS e os grafos GEP deles.</p>
      <div class="caixa"><table><tr><th>tabela</th><th>tamanho</th><th></th></tr>${t.tabelas.map(x => `<tr><td>${esc(x.arquivo)}</td><td>${(x.tamanho / 1024).toFixed(0)} KB</td><td><button class="mini" data-acao="treino_abrir" data-c="${esc(x.caminho)}">analisar</button></td></tr>`).join('')}</table></div>
      <div class="caixa"><table><tr><th>grafo</th><th>nós</th><th>episódios</th></tr>${t.geps.map(g => `<tr><td>${esc(g.arquivo)}</td><td>${g.nos ?? esc(g.erro)}</td><td>${g.episodios ?? ''}</td></tr>`).join('')}</table></div>`);
  },
  async grafo() {
    const g = await api('grafo');
    if (g.erro) return tela(`<div class="erro">aprendizado desligado: ${esc(g.erro)}</div>`);
    const tipos = g.nos.filter(n => n.camada === 'tipos_de_achado'), N = tipos.length, R = 220, cx = 430, cy = 270;
    const pos = {}; tipos.forEach((n, i) => { const a = 2 * Math.PI * i / N; pos[n.id] = [cx + R * Math.cos(a), cy + R * Math.sin(a)]; });
    const vars = id => g.variaveis.filter(v => v.nome.startsWith(id.split('achado_')[1] + '__'));
    const peso = id => { const v = vars(id).find(v => v.nome.endsWith('__peso')); return v ? v.valor : 1; };
    const svg = `<svg viewBox="0 0 960 540" width="960" height="540">${g.arestas.filter(a => pos[a.de] && pos[a.para]).map(a => `<line x1="${pos[a.de][0]}" y1="${pos[a.de][1]}" x2="${pos[a.para][0]}" y2="${pos[a.para][1]}" stroke="#5eead4" stroke-opacity=".5"/>`).join('')}
      ${tipos.map(n => `<circle cx="${pos[n.id][0]}" cy="${pos[n.id][1]}" r="${8 + 10 * peso(n.id)}" fill="#14b8a6" fill-opacity=".55" stroke="#99f6e4"/><text x="${pos[n.id][0] + 14}" y="${pos[n.id][1] + 5}">${esc(n.id.split('achado_')[1])} (${peso(n.id).toFixed(2)})</text>`).join('')}</svg>`;
    tela(`<h1>Grafo de aprendizado</h1><p class="sub">${esc(g.arquivo)} · contrato GEP V1 · só o TIPO de achado vira nó (nome de coluna e valor nunca). Bolinha maior = tipo que você mais aprovou.</p>
      <div class="grade"><div class="kpi"><b>${g.nos.length}</b><small>nós</small></div><div class="kpi"><b>${g.arestas.length}</b><small>arestas</small></div><div class="kpi"><b>${g.variaveis.length}</b><small>variáveis</small></div>
      <div class="kpi"><b>${Object.values(g.episodios).reduce((a, b) => a + b, 0)}</b><small>episódios: ${Object.entries(g.episodios).map(([k, v]) => k + ' ' + v).join(' · ')}</small></div></div>
      <div class="caixa" style="overflow:auto">${svg}</div>
      <div class="caixa"><table><tr><th>variável</th><th>valor</th></tr>${g.variaveis.filter(v => !v.nome.endsWith('__peso') || v.valor !== 1).slice(0, 80).map(v => `<tr><td>${esc(v.nome)}</td><td>${esc(v.valor)}</td></tr>`).join('')}</table></div>`);
  },
  async regua() {
    const r = await api('regua_ver'); const u = r.ultima;
    tela(`<h1>Régua do acaso · o programa prova que não inventa achados</h1>
      <div class="caixa">${r.rodando ? '<b>Rodando…</b> (pode levar alguns minutos; a tela atualiza sozinha)' : ''}
      ${u ? `<table><tr><th>bateria</th><th>resultado</th></tr>
        <tr><td>A · tabelas aleatórias</td><td>${esc(u.A)} (${(u.A_taxa * 100).toFixed(1)}%; meta 5%)</td></tr>
        <tr><td>B · Megas simuladas</td><td>${esc(u.B)} (${(u.B_taxa * 100).toFixed(1)}%)</td></tr>
        <tr><td>C · colagens do Excel BR</td><td>${esc(u.C)} ${u.C_falhas.length ? '· falhas: ' + esc(u.C_falhas.join(', ')) : ''}</td></tr>
        <tr><td>D · 5 tabelas do doug</td><td>${esc(u.D)}</td></tr>
        <tr><td>E · séries de sensor</td><td>${esc(u.E)} (${(u.E_taxa * 100).toFixed(1)}%)</td></tr>
        <tr><td>F · portão do núcleo</td><td><b>${esc(u.F)}</b></td></tr></table><p class="sub">última: ${esc(u.quando)} · ${u.segundos}s</p>` : '<p>A régua ainda não rodou.</p>'}
      <button class="bt" data-acao="regua" ${r.rodando ? 'disabled' : ''}>Rodar régua rápida</button> <button class="bt sec" data-acao="regua_cheia" ${r.rodando ? 'disabled' : ''}>Rodar régua completa</button></div>
      <div class="caixa sub">Bateria D: mande 5 tabelas reais suas e escreva, para cada uma, o que você espera que o SUTIL encontre. O programa só fica "pronto" quando achar esses 5.</div>`);
    if (r.rodando) setTimeout(() => { if (E.aba === 'regua') ir('regua'); }, 5000);
  },
  async codigo() {
    tela(`<h1>Código · suspeitas de lógica</h1><p class="sub">O SUTIL (o miúdo) e o MCR (a massa) varrem a pasta inteira de um programa, sem limite de contexto, e listam o que parece erro de lógica: arquivo, linha e motivo. Só lê; nada é executado nem alterado.</p>
      <div class="caixa">Pasta do programa: <input id="cod-pasta" size="70" value="${esc(E.cod_pasta || 'E:\pasta\programa')}">
      <label style="margin-left:10px"><input type="checkbox" id="cod-raiz" ${E.cod_raiz !== false ? 'checked' : ''}> só a pasta de cima</label>
      <div style="margin-top:10px"><button class="bt" data-acao="codigo">Varrer o código</button></div></div><div id="cod-saida">${E.cod ? htmlCodigo(E.cod) : ''}</div>`);
  },
  async relatorio() {
    const r = E.res;
    if (!r) return tela('<h1>Relatório</h1><div class="caixa">Nenhuma análise ainda.</div>');
    const fr = [...r.passaram, ...(r.defeitos || [])].map(x => x.frase_final);
    tela(`<h1>Relatório</h1><div class="caixa"><p class="sub">Fonte: ${esc(r.fonte)} · ${r.testes} testes</p>${fr.map(f => `<p>• ${pd(f)}</p>`).join('') || '<p>Resultado: não difere do acaso em tudo o que foi testado.</p>'}
      <button class="bt" data-acao="exportar">Exportar (Markdown + CSV seguro)</button> <button class="bt sec" data-acao="copiar">Copiar frases para a conversa</button><div id="exp"></div></div>`);
  },
  async config() {
    const c = await api('config');
    tela(`<h1>Configurações</h1><div class="caixa"><table>
      <tr><td>Embaralhamentos por teste</td><td><input id="c-emb" value="${c.embaralhamentos}" size="7"> (9.999 = menor chance mostrável 1 em 10.000)</td></tr>
      <tr><td>Megas simuladas por análise</td><td><input id="c-sim" value="${c.simulacoes_mega}" size="7"></td></tr>
      <tr><td>Ajuste por muitos testes</td><td><select id="c-aj"><option ${c.ajuste === 'BH' ? 'selected' : ''}>BH</option><option ${c.ajuste === 'Bonferroni' ? 'selected' : ''}>Bonferroni</option></select> (BH = Benjamini-Hochberg, padrão; Bonferroni = mais duro)</td></tr>
      <tr><td>Recorte da Mega (descoberta do 16)</td><td><input id="c-ini" value="${c.inicio_mega}" size="6"> a <input id="c-fim" value="${c.fim_mega}" size="6"></td></tr>
      <tr><td>Analisar sem aprender</td><td><input type="checkbox" id="c-sem" ${c.sem_aprender ? 'checked' : ''}> nada vai ao grafo (use para dados de terceiros)</td></tr></table>
      <p class="sub">Limites fixos: 50.000 linhas × 60 colunas · até 2.000 testes mostrados · mínimo de 5 linhas por achado · meta de 5% de falsos.</p>
      <button class="bt" data-acao="salvar_cfg">Salvar</button> <button class="bt sec" data-acao="restaurar">Restaurar padrão</button> <button class="bt sec" data-aba="regua">Rodar régua depois de mudar</button></div>`);
  },
  async ajuda() {
    const b = ['<b>Colar / Abrir</b>: a tabela entra e você confere como cada coluna foi lida antes de calcular.', '<b>Mega</b>: o primeiro exemplo. A régua são Megas simuladas (sorteio justo).',
      '<b>Pista</b>: o que você desconfia vira 1 teste à parte.', '<b>Achar</b>: roda as 8 famílias (F1 repetição curta … F8 defeito que se repete).',
      '<b>Número de testes</b>: com muitos testes, alguns "achados" saem por sorte; o ajuste corta esses.', '<b>"Poucos dados (N):"</b>: vem escrito no começo da frase, não só como cor.',
      '<b>"De cada 100 embaralhadas, X"</b>: a chance de ser sorte em linguagem do dia a dia.', '<b>É sorte / já sabia / não faz sentido</b>: o grafo aprende e muda a ordem dos achados.',
      '<b>Formato do jogo</b>: o que é só a matemática do sorteio (soma, pares) fica marcado para não enganar.', '<b>Ao 15</b>: o achado vira pista para o MCR grande conferir em dados guardados.',
      '<b>Régua</b>: prova, com tabelas sem padrão nenhum, que o programa não inventa achados.'];
    tela(`<h1>Ajuda · modo instrução</h1><div class="caixa">${b.map((x, i) => `<p><span class="balao">${i + 1}</span>${x}</p>`).join('')}</div>
      <div class="caixa"><b>Primeiros passos:</b> Colar → conferir "entendi assim" → Achar → ler as frases → dar retorno → mandar ao 15 o que merece. <br><b>Aviso:</b> na Mega, nenhum achado é palpite de jogo.</div>`);
  },
};

function mostrarEntrada(r) {
  const s = r.resumo;
  $('#entendi').innerHTML = `<div class="caixa"><h2>Entendi assim · ${s.linhas} linhas</h2><p class="sub">${s.notas.map(esc).join(' · ')}</p>
    <table><tr>${s.colunas.map(c => `<th>${esc(c.nome)}<br><span class="tc ${c.tipo}">${esc(c.tipo)}</span></th>`).join('')}</tr>
    ${r.previa.map(l => `<tr>${l.map(v => `<td>${v === null ? '<i class="sub">falta</i>' : esc(v)}</td>`).join('')}</tr>`).join('')}</table>
    <p class="sub">${s.colunas.map(c => `${esc(c.nome)}: ${esc(c.nota)}`).join(' · ')}</p>
    ${s.separadas.length ? `<p>Separado da análise: ${s.separadas.map(esc).join('; ')}. Vazio nunca vira zero.</p>` : ''}
    ${s.duvidas.length ? `<div class="aviso"><b>${s.duvidas.length} dúvida(s) para você:</b><br>${s.duvidas.map(esc).join('<br>')}</div>` : ''}
    <div style="margin-top:10px"><button class="bt" data-acao="achar">Confirmar leitura e achar padrões</button> <button class="bt sec" data-aba="pista">Dar uma pista antes</button></div></div>`;
}

function grafico(x) {
  const g = x.grafico || {}, W = 620, H = 300, m = 40;
  if (g.tipo === 'pontos' || g.tipo === 'linha') {
    const ys = g.y || [], xs = g.tipo === 'linha' ? ys.map((_, i) => i) : (g.x || []);
    if (!ys.length) return '';
    const mn = a => Math.min(...a), mx = a => Math.max(...a), sx = v => m + (v - mn(xs)) / ((mx(xs) - mn(xs)) || 1) * (W - 2 * m), sy = v => H - m - (v - mn(ys)) / ((mx(ys) - mn(ys)) || 1) * (H - 2 * m);
    const marcas = g.tipo === 'linha' ? `<polyline fill="none" stroke="#5eead4" stroke-width="2" points="${ys.map((v, i) => sx(i) + ',' + sy(v)).join(' ')}"/>` : ys.map((v, i) => `<circle cx="${sx(xs[i])}" cy="${sy(v)}" r="3.5" fill="#5eead4"/>`).join('');
    return `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}"><rect x="${m}" y="${m / 2}" width="${W - 2 * m}" height="${H - 1.5 * m}" fill="none" stroke="#335"/>${marcas}
      <text x="${W / 2 - 40}" y="${H - 8}">${esc(g.tipo === 'linha' ? 'linha (ordem do tempo)' : g.rx)}</text><text x="4" y="14">${esc(g.tipo === 'linha' ? g.rotulo : g.ry)}</text></svg>`;
  }
  if (g.tipo === 'barras') {
    const v = g.valores || [], M = Math.max(...v, 1), bw = (W - 2 * m) / Math.max(v.length, 1);
    return `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}">${v.map((y, i) => `<rect x="${m + i * bw + 2}" y="${H - m - y / M * (H - 2 * m)}" width="${bw - 4}" height="${y / M * (H - 2 * m)}" fill="#14b8a6"/><text x="${m + i * bw + 4}" y="${H - m + 16}">${esc(String((g.rotulos || [])[i] ?? '').slice(0, 8))}</text>`).join('')}<text x="4" y="14">${esc(g.rotulo)}</text></svg>`;
  }
  return '<p class="sub">sem gráfico para este tipo de achado</p>';
}

function htmlCodigo(r) {
  const nomes = { alta: 'Força alta · quase certo que é erro', media: 'Força média · vale olhar', baixa: 'Força baixa · limpeza' };
  return `<div class="grade" style="margin:10px 0"><div class="kpi"><b>${r.arquivos}</b><small>arquivos · ${r.linhas.toLocaleString('pt-BR')} linhas · ${r.funcoes} funções</small></div>
    <div class="kpi ${r.contagem.alta ? 'av' : ''}"><b>${r.contagem.alta || 0}</b><small>suspeitas fortes</small></div><div class="kpi"><b>${(r.contagem.media || 0) + (r.contagem.baixa || 0)}</b><small>médias e de limpeza</small></div></div>
    <p class="sub">Relatório gravado em ${esc(r.pasta_relatorio || '')}</p>` +
    ['alta', 'media', 'baixa'].map(f => { const xs = r.suspeitas.filter(s => s.forca === f); return xs.length ? `<h2>${nomes[f]} (${xs.length})</h2>` + xs.slice(0, 80).map(s =>
      `<div class="frase ${f === 'alta' ? 'def' : f === 'media' ? 'pista' : 'quase'}"><b class="log">${esc(s.arquivo)}:${s.linha}</b> — ${esc(s.motivo)}${s.trecho ? `<div class="log">${esc(s.trecho)}</div>` : ''}</div>`).join('') : ''; }).join('');
}

const ACOES = {
  async codigo(b) {
    E.cod_pasta = $('#cod-pasta').value.trim(); E.cod_raiz = $('#cod-raiz').checked; b.disabled = true;
    $('#cod-saida').innerHTML = '<p class="sub">varrendo… (pastas grandes podem levar alguns minutos)</p>';
    try { E.cod = await api('codigo', { pasta: E.cod_pasta, so_raiz: E.cod_raiz }); $('#cod-saida').innerHTML = htmlCodigo(E.cod); } finally { b.disabled = false; }
  },
  async ler() {
    const c = $('#caminho').value.trim(), t = $('#colado').value;
    E.entrada = c ? await api('abrir', { caminho: c }) : await api('colar', { texto: t, origem: $('#origem').value });
    mostrarEntrada(E.entrada);
  },
  async achar() {
    tela('<h1>Varredura</h1><div class="caixa">Procurando… cópia congelada da tabela, 8 famílias e o ajuste pelo número de testes.</div>');
    try { E.res = await api('analisar'); E.tipo = 'tabela'; ir('achados'); } catch (e) { erro(e); }
  },
  async mega(b) {
    b.disabled = true; const p = { inicio: $('#m-ini').value, fim: $('#m-fim').value, pista: $('#m-pista').value.trim() };
    tela('<h1>Varredura · Mega</h1><div class="caixa">Comparando com Megas simuladas (sorteio justo)…</div>');
    E.res = await api('mega', p); E.tipo = 'mega'; ir('achados');
  },
  async p_entender() { const r = await api('pista_entender', { frase: $('#p-frase').value }); $('#p-saida').innerHTML = `<div class="frase pista">Entendi como: <b>${esc(r.entendi)}</b>${r.tipos ? '<br>Tipos: ' + r.tipos.map(esc).join(' · ') : ''}</div>`; },
  async p_testar() {
    $('#p-saida').innerHTML = '<p class="sub">testando…</p>';
    const r = await api('pista_testar', { frase: $('#p-frase').value });
    $('#p-saida').innerHTML = r.frase ? `<div class="frase pista">${pd(r.frase)}<span class="tag pista">${esc(r.estado)}</span></div>` : `<div class="frase pista">${esc(r.entendi)}${r.tipos ? '<br>Tipos: ' + r.tipos.map(esc).join(' · ') : ''}</div>`;
  },
  async fb(b) { const r = await api('feedback', { id: b.dataset.id, tipo: b.dataset.t }); const d = $('#fb-' + b.dataset.id); if (d) d.innerHTML = `<span class="sub">anotado: ${esc(b.textContent)}${r.grafo ? ' · o grafo aprendeu (' + esc(r.grafo.tipo) + ')' : ''}</span>`; },
  detalhe(b) {
    const x = todos().find(a => a.id === b.dataset.id); if (!x) return;
    $('#modal-corpo').innerHTML = `<h2>${esc(x.titulo)}</h2><p>${pd(x.frase_final || x.frase)}</p>${grafico(x)}
      <table><tr><td>linhas que sustentam (N)</td><td>${x.n}</td></tr><tr><td>chance de acaso (sozinho)</td><td>${(x.p * 100).toPrecision(3)}%</td></tr>
      <tr><td>chance de acaso contando todos os testes</td><td>${((x.q ?? x.p) * 100).toPrecision(3)}%</td></tr>
      ${x.extra && x.extra.n_efetivo ? `<tr><td>leituras vizinhas: N efetivo</td><td>${x.extra.n_efetivo}</td></tr>` : ''}
      ${x.extra && x.extra.some_linha ? `<tr><td>tirar 1 linha</td><td>some sem a linha ${x.extra.some_linha}</td></tr>` : ''}
      ${x.extra && x.extra.fantasma ? `<tr><td>variável fantasma</td><td>hipótese: ${esc(x.extra.fantasma.valores.join(', '))} nas linhas ${esc(x.extra.fantasma.linhas.slice(0, 12).join(', '))}${esc(x.extra.fantasma.ritmo)}</td></tr>` : ''}
      ${x.p_guardada !== undefined ? `<tr><td>nos concursos guardados</td><td>${x.confirmado ? 'se repetiu' : 'não se repetiu'} (${(x.p_guardada * 100).toFixed(1)}%)</td></tr>` : ''}</table>
      <div style="margin-top:12px"><button class="bt sec" onclick="document.getElementById('modal').style.display='none'">Voltar</button></div>`;
    $('#modal').style.display = 'flex';
  },
  async ao15() { const r = await api('ao15'); $('#p15').innerHTML = r.enviado ? `<p class="ok">Na fila (posição ${r.posicao}). O botão fica travado até a volta.</p>` : `<p class="avt">${esc(r.motivo)}</p>`; },
  async treino_abrir(b) { E.entrada = await api('abrir_treino', { caminho: b.dataset.c }); ir('entrada'); },
  async regua() { await api('regua', { rapida: true }); ir('regua'); },
  async regua_cheia() { await api('regua', { rapida: false }); ir('regua'); },
  async exportar() { const r = await api('exportar'); $('#exp').innerHTML = `<p class="ok">Gravado em ${esc(r.pasta)}</p>`; },
  async copiar() { const r = E.res; const t = [...r.passaram, ...(r.defeitos || [])].map(x => x.frase_final).join('\n') || 'Resultado: não difere do acaso.'; try { await navigator.clipboard.writeText(t); $('#exp').innerHTML = '<p class="ok">Copiado.</p>'; } catch (e) { $('#exp').innerHTML = `<textarea>${esc(t)}</textarea>`; } },
  async salvar_cfg() { await api('config', { novo: { embaralhamentos: $('#c-emb').value, simulacoes_mega: $('#c-sim').value, ajuste: $('#c-aj').value, inicio_mega: $('#c-ini').value, fim_mega: $('#c-fim').value, sem_aprender: $('#c-sem').checked } }); ir('config'); },
  async restaurar() { await api('restaurar'); ir('config'); },
};
document.getElementById('modal').addEventListener('click', ev => { if (ev.target.id === 'modal') ev.target.style.display = 'none'; });
abas();
// atalhos para abrir direto numa tela (usados também nas fotos do relatório): #mega roda a Fonte Mega; #tabela analisa a tabela aberta; #<aba> abre a aba
(async () => {
  api('inicio').then(r => { $('#st-nucleo').textContent = 'núcleo de acaso v' + r.nucleo; $('#st-fila').textContent = 'fila do 15: ' + (r.ponte.na_fila || []).length + ' pacote(s)'; }).catch(() => {});
  const h = location.hash.slice(1);
  if (h === 'mega') { E.res = await api('mega', {}); E.tipo = 'mega'; return ir('achados'); }
  if (h === 'tabela') { E.res = await api('analisar'); E.tipo = 'tabela'; return ir('achados'); }
  ir(ABAS.some(a => a[0] === h) ? h : 'inicio');
})().catch(erro);
