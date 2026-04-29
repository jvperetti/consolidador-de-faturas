let faturaData = [];
let bancoAtual = "";
let caminhoPDFAtual = "";

// Variáveis temporárias para guardar o estado do rateio antes de enviar para o Banco
let regraPendente_origDesc = "";
let regraPendente_origValor = 0;
let regraPendente_idx = -1;
let regraPendente_partes = 0;

const modalSalvar = new bootstrap.Modal(document.getElementById('modalSalvar'));
const modalCarregar = new bootstrap.Modal(document.getElementById('modalCarregar'));
const modalEditarLote = new bootstrap.Modal(document.getElementById('modalEditarLote'));
const modalRegras = new bootstrap.Modal(document.getElementById('modalRegras'));

window.onload = async function() {
    let listas = await eel.get_listas_base()();
    preencherDatalist("list-emp", listas.empresas);
    preencherDatalist("list-class", listas.classificacoes);
    preencherDatalist("list-cc", listas.contratos);
}

function preencherDatalist(id, array) {
    let dl = document.getElementById(id);
    dl.innerHTML = "";
    array.forEach(item => { if(item) dl.innerHTML += `<option value="${item}">`; });
}

async function anexarPDF() {
    let path = await eel.abrir_seletor_arquivo('pdf')();
    if(path) {
        document.getElementById('status-pdf').innerText = "A processar...";
        let result = await eel.carregar_fatura(path)();
        if(result.sucesso) {
            caminhoPDFAtual = path;
            bancoAtual = result.banco;
            faturaData = result.dados;
            document.getElementById('status-pdf').innerHTML = `Banco: <span class="text-neon-blue">${bancoAtual}</span>`;
            document.getElementById('btn-exportar').disabled = false;
            renderizarTabela();
        } else { alert("Erro: " + result.erro); }
    }
}

async function selecionarPastaDestino() {
    let pasta = await eel.abrir_seletor_pasta()();
    if(pasta) {
        document.getElementById('pasta-destino').value = pasta;
    }
}

function renderizarTabela() {
    let tbody = document.getElementById('tbody-dados');
    tbody.innerHTML = "";
    let soma = 0;

    faturaData.forEach((item, index) => {
        let vClean = String(item.valor).replace(/[R$\s]/g, '');
        let strVal = vClean.split('.').join('').replace(',', '.');
        let v = parseFloat(strVal);
        if(!isNaN(v)) { soma += v; }

        let tr = document.createElement('tr');
        
        // NOVA CLASSE: Torna a linha interativa visualmente
        tr.className = "clickable-row";
        
        // NOVO EVENTO: Clicar na linha marca a caixa (Evitando bugs ao digitar)
        tr.onclick = (e) => {
            if(e.target.tagName !== 'INPUT' && e.target.tagName !== 'BUTTON' && e.target.tagName !== 'SELECT') {
                let chk = tr.querySelector('.chk-row');
                chk.checked = !chk.checked;
                faturaData[index].checked = chk.checked;
            }
        };

        tr.innerHTML = `
            <td class="text-center">
                <input type="checkbox" class="chk-row form-check-input check-neon" ${item.checked ? 'checked' : ''} onchange="faturaData[${index}].checked = this.checked">
            </td>
            <td class="fw-bold text-secondary">${item.data}</td>
            <td><input list="list-emp" class="table-input emp-in" value="${item.emp}"></td>
            <td><input list="list-class" class="table-input cl-in" value="${item.classif}"></td>
            <td><input type="text" class="table-input desc-in" value="${item.desc}"></td>
            <td><input list="list-cc" class="table-input cc-in" value="${item.cc}"></td>
            <td><input type="text" class="table-input val-in text-end fw-bold text-neon-orange" value="${item.valor}"></td>
            <td class="text-center position-relative">
                ${item.nf ? `
                    <span class="fs-5 text-neon-blue" title="${item.nf.split('/').pop()}">📄</span>
                    <button class="btn-remove-anexo position-absolute top-0 start-0 translate-middle badge rounded-pill bg-danger border-0" onclick="removerAnexoLinha(${index}, event)">x</button>
                ` : ''}
            </td>
        `;
        tbody.appendChild(tr);
    });

    document.getElementById('total-fatura').innerText = `Total: R$ ${soma.toLocaleString('pt-BR', {minimumFractionDigits: 2})}`;
}

async function gerarPacote() {
    syncUItoData();
    let pasta = document.getElementById('pasta-destino').value;
    
    if(!pasta) {
        alert("ALERTA: Clique em 📂 Mudar para escolher a pasta de destino!");
        return;
    }
    
    document.getElementById('btn-exportar').innerText = "GERANDO...";
    let res = await eel.exportar_pacote(faturaData, pasta, bancoAtual, caminhoPDFAtual)();
    
    if(res.sucesso) {
        if(res.aviso_pdf) {
            // Caso o PDF falhe mas o rateio (Excel) tenha sido resgatado
            alert(`⚠️ PACOTE RESGATADO COM SUCESSO!\n\n${res.aviso_pdf}\n\nA PLANILHA EXCEL FOI SALVA COM TODO O RATEIO EM: ${res.pasta}`);
        } else {
            alert(`✅ PACOTE GERADO COM SUCESSO!\n\nSalvo em: ${res.pasta}`);
        }
    }
    else alert("Erro ao gerar: " + res.erro);
    
    document.getElementById('btn-exportar').innerText = "🚀 GERAR PACOTE";
}

function syncUItoData() {
    let rows = document.querySelectorAll('#tbody-dados tr');
    rows.forEach((row, i) => {
        if(faturaData[i]) {
            faturaData[i].checked = row.querySelector('.chk-row').checked;
            faturaData[i].emp = row.querySelector('.emp-in').value;
            faturaData[i].classif = row.querySelector('.cl-in').value;
            faturaData[i].desc = row.querySelector('.desc-in').value;
            faturaData[i].cc = row.querySelector('.cc-in').value;
            faturaData[i].valor = row.querySelector('.val-in').value;
        }
    });
}

function getSelecionados() {
    syncUItoData();
    let idxs = [];
    faturaData.forEach((item, i) => { if(item.checked) idxs.push(i); });
    if(idxs.length === 0) alert("Nenhuma linha selecionada. Marque as caixas (☑) clicando nas linhas.");
    return idxs;
}

function toggleAll() {
    syncUItoData();
    let checkMaster = document.getElementById('check-master').checked;
    faturaData.forEach(i => i.checked = checkMaster);
    renderizarTabela();
}

function abrirModalSalvar() {
    if(faturaData.length === 0) return alert("Não há fatura importada.");
    syncUItoData();
    document.getElementById('nome-sessao-input').value = `Fatura ${bancoAtual} - ${new Date().toLocaleDateString('pt-BR')}`;
    modalSalvar.show();
}

async function confirmarSalvarSessaoBD() {
    let nome = document.getElementById('nome-sessao-input').value.trim();
    if(!nome) return alert("Digite um nome para a sessão.");
    let sucesso = await eel.salvar_sessao_bd(nome, faturaData, bancoAtual)();
    if(sucesso) {
        modalSalvar.hide();
        alert("Progresso salvo com sucesso no servidor!");
    } else alert("Erro ao salvar no banco.");
}

async function abrirModalSessoes() {
    let divLista = document.getElementById('lista-sessoes');
    divLista.innerHTML = `<div class="p-4 text-center text-neon-blue">A procurar no banco...</div>`;
    modalCarregar.show();
    
    let sessoes = await eel.listar_sessoes_bd()();
    divLista.innerHTML = "";
    
    if(sessoes.length === 0) {
        divLista.innerHTML = `<div class="p-4 text-center text-secondary">Nenhuma fatura pendente.</div>`;
        return;
    }

    sessoes.forEach(s => {
        let btn = document.createElement('button');
        btn.className = "list-group-item list-group-item-action bg-dark text-light border-secondary d-flex justify-content-between align-items-center py-3";
        btn.innerHTML = `
            <div>
                <h6 class="mb-0 text-neon-orange fw-bold">${s.nome}</h6>
                <small class="text-secondary">Banco: ${s.banco} | Salvo em: ${s.data}</small>
            </div>
            <div>
                <span class="btn btn-sm btn-outline-danger me-2 btn-del" data-id="${s.id}">Apagar</span>
                <span class="btn btn-sm btn-neon btn-load" data-id="${s.id}">Continuar</span>
            </div>
        `;
        
        btn.querySelector('.btn-load').onclick = () => carregarSessao(s.id);
        btn.querySelector('.btn-del').onclick = (e) => { e.stopPropagation(); deletarSessao(s.id); };
        divLista.appendChild(btn);
    });
}

async function carregarSessao(id) {
    let sessao = await eel.carregar_sessao_bd(id)();
    if(sessao) {
        faturaData = sessao.itens;
        bancoAtual = sessao.banco;
        document.getElementById('status-pdf').innerHTML = `Sessão: <span class="text-neon-blue">${bancoAtual}</span>`;
        document.getElementById('btn-exportar').disabled = false;
        renderizarTabela();
        modalCarregar.hide();
    }
}

async function deletarSessao(id) {
    if(confirm("Tem a certeza que deseja apagar?")) {
        await eel.deletar_sessao_bd(id)();
        abrirModalSessoes(); 
    }
}

function abrirModalEdicaoLote() {
    let sel = getSelecionados();
    if(sel.length > 0) modalEditarLote.show();
}

function aplicarLote() {
    let sel = getSelecionados();
    let e = document.getElementById('lote-emp').value;
    let c = document.getElementById('lote-classif').value;
    let cc = document.getElementById('lote-cc').value;

    sel.forEach(i => {
        if(e) faturaData[i].emp = e;
        if(c) faturaData[i].classif = c;
        if(cc) faturaData[i].cc = cc;
    });
    
    document.getElementById('lote-emp').value = "";
    document.getElementById('lote-classif').value = "";
    document.getElementById('lote-cc').value = "";
    modalEditarLote.hide();
    renderizarTabela();
}

function clonarSelecionados() {
    let sel = getSelecionados();
    if(sel.length === 0) return;
    sel.forEach(i => {
        if(i + 1 < faturaData.length) {
            faturaData[i+1].emp = faturaData[i].emp;
            faturaData[i+1].classif = faturaData[i].classif;
            faturaData[i+1].cc = faturaData[i].cc;
        }
    });
    faturaData.forEach(item => item.checked = false);
    sel.forEach(i => { if(i + 1 < faturaData.length) faturaData[i+1].checked = true; });
    renderizarTabela();
}

async function anexarNFLote() {
    let sel = getSelecionados();
    if(sel.length === 0) return;
    let path = await eel.abrir_seletor_arquivo('nf')();
    if(path) {
        sel.forEach(i => faturaData[i].nf = path);
        renderizarTabela();
    }
}

function excluirSelecionados() {
    let sel = getSelecionados();
    if(sel.length === 0) return;
    if(confirm(`Excluir as ${sel.length} linhas marcadas?`)) {
        sel.reverse().forEach(i => faturaData.splice(i, 1));
        renderizarTabela();
    }
}

async function ratearSelecionados() {
    let sel = getSelecionados();
    if(sel.length === 0) return;
    let partes = parseInt(prompt("✂️ Dividir em quantas partes?"));
    if(partes >= 2) {
        let memorizar = false;
        if(sel.length === 1) {
            memorizar = confirm("Deseja salvar este rateio na Memória do Banco para uso automático futuro?");
        }
        
        sel.reverse().forEach(idx => {
            let orig = faturaData[idx];
            
            let valLimpo = String(orig.valor).replace(/[R$\s]/g, '').split('.').join('').replace(',', '.');
            let vTot = parseFloat(valLimpo);
            let vNovo = (vTot / partes).toLocaleString('pt-BR', {minimumFractionDigits:2});
            
            faturaData.splice(idx, 1); 
            
            for(let p=0; p<partes; p++) {
                let nova = {...orig, valor: vNovo, desc: orig.desc + " (Rateio)", checked: false};
                faturaData.splice(idx + p, 0, nova);
            }

            if(memorizar) {
                // Guarda os dados na memória temporária do JS
                regraPendente_origDesc = orig.desc;
                regraPendente_origValor = orig.valor;
                regraPendente_idx = idx;
                regraPendente_partes = partes;
                
                // Exibe a DIV do Botão de Salvar lá do HTML
                document.getElementById('container-salvar-regra').classList.remove('d-none');
            }
        });
        renderizarTabela();
    }
}

// NOVA FUNÇÃO: Acionada no botão que pisca no topo!
async function confirmarSalvarRegra() {
    syncUItoData();
    let atualizados = faturaData.slice(regraPendente_idx, regraPendente_idx + regraPendente_partes);
    
    let msg = await eel.salvar_regra_memoria(regraPendente_origDesc, regraPendente_origValor, atualizados)();
    alert(msg);
    
    // Esconde o botão de volta
    document.getElementById('container-salvar-regra').classList.add('d-none');
    
    // Limpa a memória temporária
    regraPendente_origDesc = "";
    regraPendente_origValor = 0;
    regraPendente_idx = -1;
    regraPendente_partes = 0;
}

// GESTÃO DE REGRAS NO BANCO
async function abrirModalRegras() {
    let divLista = document.getElementById('lista-regras');
    divLista.innerHTML = `<div class="p-4 text-center text-neon-purple">A carregar banco de regras...</div>`;
    modalRegras.show();
    await carregarListaRegras();
}

async function carregarListaRegras() {
    let regras = await eel.get_regras_memoria()();
    let divLista = document.getElementById('lista-regras');
    divLista.innerHTML = "";

    if(regras.length === 0) {
        divLista.innerHTML = `<div class="p-4 text-center text-secondary">Nenhuma regra de rateio foi salva.</div>`;
        return;
    }

    regras.forEach(r => {
        let div = document.createElement('div');
        div.className = "list-group-item bg-dark text-light border-secondary d-flex justify-content-between align-items-center py-3";
        div.innerHTML = `
            <div>
                <h6 class="mb-0 text-neon-purple fw-bold">${r}</h6>
            </div>
            <div>
                <button class="btn btn-sm btn-outline-danger me-2" onclick="excluirRegra('${r}')">🗑️ Apagar</button>
                <button class="btn btn-sm btn-outline-neon" onclick="aplicarRegra('${r}')">✅ Aplicar</button>
            </div>
        `;
        divLista.appendChild(div);
    });
}

async function excluirRegra(chave) {
    if(confirm(`Tem a certeza que deseja apagar a regra "${chave}" permanentemente do servidor?`)) {
        await eel.deletar_regra_memoria(chave)();
        carregarListaRegras(); 
    }
}

async function aplicarRegra(nome_regra) {
    let sel = getSelecionados();
    if(sel.length === 0) {
        modalRegras.hide();
        return;
    }

    let regra_dados = await eel.obter_regra_especifica(nome_regra)();
    
    sel.reverse().forEach(idx => {
        let orig = faturaData[idx];
        let valLimpo = String(orig.valor).replace(/[R$\s]/g, '').split('.').join('').replace(',', '.');
        let vTot = parseFloat(valLimpo);
        faturaData.splice(idx, 1);
        
        regra_dados.forEach((parte, p_idx) => {
            let vProp = (vTot * parte.proporcao).toLocaleString('pt-BR', {minimumFractionDigits:2});
            faturaData.splice(idx + p_idx, 0, {
                ...orig, valor: vProp, desc: orig.desc + ` (Auto: ${nome_regra})`, checked: false,
                emp: parte.empresa, classif: parte.classificacao, cc: parte.centro_custo
            });
        });
    });
    
   renderizarTabela();
    modalRegras.hide();
}

// ==========================================
// GESTÃO DE ANEXOS DE NF
// ==========================================
function removerAnexoLinha(index, event) {
    // Impede que o clique no botão 'X' marque a checkbox da linha
    event.stopPropagation();
    
    if(confirm("Deseja remover o anexo desta NF?")) {
        faturaData[index].nf = "";
        renderizarTabela();
    }
}

// function removerAnexosLote() {
//     let sel = getSelecionados();
//     if(sel.length === 0) return;
    
//     if(confirm(`Deseja remover os anexos das ${sel.length} linhas marcadas?`)) {
//         sel.forEach(i => faturaData[i].nf = "");
//         renderizarTabela();
//     }
// }