import eel
import pdfplumber
import pandas as pd
import os
import re
import sys
from datetime import datetime
import tkinter as tk
from tkinter import filedialog
from pypdf import PdfWriter
from PIL import Image

from database import init_db, salvar_regra_db, carregar_regras_db, deletar_regra_db, salvar_sessao_db, listar_sessoes_db, carregar_sessao_db, deletar_sessao_db

LISTA_EMPRESAS = ['', 'CANAÃ', 'HAGG', 'SN', 'NH']
LISTA_CLASSIFICACOES = [
    '', "RETIRADA DE SÓCIOS", "13 INTEGRAL", "AÇÃO TRABALHISTA", "ADIANTAMENTO 13º SALÁRIO",
    "ÁGUA", "ALUGUEL", "ANUIDADES", "APLICAÇÃO", "ASSESSORIA CONTABIL",
    "BENEFICIO ASSISTENCIAL", "CAPITAL SICREDI", "CARTAO DE CREDITO", "CERTIDÃO",
    "CHEQUE ESPECIAL", "COMBUSTÍVEL", "COMISSÕES DIRETAS", "COMISSÕES INDIRETAS",
    "COMISSÕES SÓCIOS", "COMODATO", "CONDÔMINIO", "CONSIGNADO", "CONSÓRCIOS",
    "CORREÇÃO DE CONTAS", "CRÉDITOS", "DESPESA ALIMENTAÇÃO", "DESPESA ALIMENTAÇÃO - OPERACIONAL",
    "DESPESA ALIMENTAÇÃO - SEGURANÇA", "DESPESA ALIMENTAÇÃO - TREINAMENTOS", "DESPESA ESTACIONAM.",
    "DESPESA HOSPEDAGEM - OPERACIONAL", "DESPESA HOSPEDAGEM - SEGURANÇA", "DESPESA TREINAMENTO",
    "DEVOLUÇÃO", "DIÁRIA", "DOAÇÕES", "EMPRÉSTIMOS", "EPI'S", "EQUIP. DE INFORMÁTICA",
    "EQUIPAMENTOS", "EVENTOS", "FÉRIAS", "FERRAMENTAS", "FGTS MENSAL",
    "FERRAMENTAS E SOFTWARES", "FGTS", "FGTS RESCISÃO", "FGTS 13º", "FGTS SEFIP",
    "FINANCIAMENTOS", "FOLHA ADMINISTRATIVO", "HONORÁRIOS",
    "IMÓVEIS", "IMPOSTOS", "INSS MENSAL", "INSUMOS", "INSUMOS JARDINAGEM", "IPTU", "IPVA", "JUROS", "LUZ",
    "MANUTENÇÃO PREDIAL", "MANUTENÇÃO VEICULAR", "MÁQUINAS E EQUIP.", "MARKETING", "MATERIAIS DE CONST.",
    "MATERIAIS DE LIMPEZA", "MEDICAMENTOS", "MOV FINANCEIRA",
    "MÓVEIS E UTENSÍLIOS", "MULTA CONTRATUAL", "MULTA VEICULAR", "PARC INSS", "PARCELA AQUISIÇÃO VEICULAR",
    "PATRIMONIOS", "PATROCINIO", "PEÇAS DE REPOSIÇÃO DE EQUIP", "PEDÁGIO", "PENSÃO",
    "PLANO DE SAÚDE", "PONTOS ELETRONICOS", "PREMIAÇÃO",
    "PRESENTES", "PRO LABORE", "RESCISÃO", "RETIRADA SOCIOS",
    "SALÁRIO", "SALDO ANTERIOR", "SAÚDE OCUPACIONAL", "SEGURO CONTRATUAL", "SEGURO DE VIDA",
    "SEGURO RESIDENCIAL", "SEGURO VEICULO", "SERVIÇOS - FINANCEIRO", "SERVIÇOS - RH",
    "SERVIÇOS - SEGURANÇA", "SINDICATO", "SISTEMAS - CONTROLADORIA", "SISTEMAS - RH",
    "TARIFAS BANCARIAS", "TAXAS", "TELEFONIA", "TITULO DE CAPITALIZACAO BANRISUL",
    "TRANSF. ENTRE CONTAS", "UNIFORMES", "VA", "VT", "MANUTENÇÃO EQUIP.",
    "TRANSPORTES", "TRIBUTAÇÃO VINCULADA"
]
LISTA_CONTRATOS = [
    '', 'ADMINISTRATIVO', 'ADMINISTRATIVO ANTONIO', 'ADMINISTRATIVO CARLOS ED.', 
    'ADMINISTRATIVO PRÉDIO', 'ADMINISTRATIVO GUIOMAR', 'ADMINISTRATIVO HELENA', 
    'ADMINISTRATIVO SENILTON', 'BENTO GONÇALVES - AUX ADM - 002/2021', 
    'BENTO GONÇALVES  - LIMPEZA - 067/2019', 'CARLOS BARBOSA - 161/2022', 
    'CAXIAS DO SUL  -2020/1003', 'CHARQUEADAS - 249 /2020', 'HCPA - 753739', 
    'EMBRAPA - 2021/93', 'FURG HU - 006/2023', 'HUSM SANTA MARIA - LAVANDERIA - 020/2021', 
    'MARAU - 127/2022', 'SÃO SEPE - 91/2023', 'SEMAE - 3038/2020', 'TJRS - 262/2022', 
    'TRIUNFO LIMPEZA - 172/2018', 'UFFS CHAPECO - 041/2021', 'UFRGS - ALMOXARIFE - 031/2019', 
    'UFRGS - LIMPEZA GERAL - 047/2022', 'VERANOPOLIS - 001/2021'
]

def normalizar_descricao(descricao):
    d = re.sub(r'\s\d{1,2}/\d{1,2}', '', descricao)
    d = re.sub(r'\s\d{2}/\d{2}', '', d)
    return d.strip().upper()

eel.init('web')

@eel.expose
def get_listas_base():
    return {"empresas": LISTA_EMPRESAS, "classificacoes": LISTA_CLASSIFICACOES, "contratos": LISTA_CONTRATOS}

@eel.expose
def abrir_seletor_arquivo(tipo):
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    if tipo == "pdf":
        caminho = filedialog.askopenfilename(title="Selecione a Fatura PDF", filetypes=[("PDF", "*.pdf")])
    elif tipo == "nf":
        caminho = filedialog.askopenfilename(title="Selecione o Comprovante", filetypes=[("Imagens/PDF", "*.pdf;*.png;*.jpg;*.jpeg"), ("Todos", "*.*")])
    return caminho

@eel.expose
def abrir_seletor_pasta():
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    pasta = filedialog.askdirectory(title="Selecione a Pasta para Salvar o Pacote")
    return pasta

@eel.expose
def carregar_fatura(caminho):
    if not caminho or not os.path.exists(caminho): return {"erro": "Arquivo não encontrado."}
    try:
        memoria_db = carregar_regras_db()
        banco_detectado = "DESCONHECIDO"
        texto_completo = ""
        with pdfplumber.open(caminho) as pdf:
            for p in pdf.pages: texto_completo += (p.extract_text() or "") + "\n"
            
        texto_upper = texto_completo.upper()
        nome_arquivo = os.path.basename(caminho).upper()
        
        if "BB " in nome_arquivo or "OUROCARD" in texto_upper or "BANCO DO BRASIL" in texto_upper: banco_detectado = "BB"
        elif "SICREDI" in texto_upper: banco_detectado = "SICREDI"
        elif "BANRISUL" in texto_upper: banco_detectado = "BANRISUL"
        elif "BRADESCO" in texto_upper: banco_detectado = "BRADESCO"
        
        itens = []
        linhas = texto_completo.split('\n')

        if banco_detectado == "BANRISUL":
            regex_data = re.compile(r'^(\d{2}/\d{2}(?:/\d{4})?)')
            regex_single = re.compile(r'^(\d{2}/\d{2}(?:/\d{4})?)\s+(.*?)\s+(?:R\$\s?)?(-?[\d.]*,\d{2})\s*$')
            i = 0
            while i < len(linhas):
                linha_atual = linhas[i].strip()
                if re.search(r'^\d{2}/\d{2}/\d{4},\s\d{2}:\d{2}', linha_atual) or "IMPRESSÃO" in linha_atual.upper():
                    i += 1; continue
                match_single = regex_single.search(linha_atual)
                if match_single:
                    itens.append((match_single.group(1), match_single.group(2).strip(), match_single.group(3)))
                    i += 1; continue
                match_data = regex_data.search(linha_atual)
                if match_data:
                    data, desc, val = match_data.group(1), "Sem Descrição", "0,00"
                    resto_linha = linha_atual[len(data):].strip()
                    if resto_linha: desc = resto_linha
                    elif i+1 < len(linhas): 
                        if not regex_data.match(linhas[i+1].strip()) and "R$" not in linhas[i+1]: desc = linhas[i+1].strip()
                    found_val = False
                    for off in [0,1,2]:
                        if i+off < len(linhas) and ("R$" in linhas[i+off] or re.search(r'-?\d+,\d{2}', linhas[i+off])):
                            m_val = re.search(r'(R\$\s?)?(-?[\d.]*,\d{2})', linhas[i+off])
                            if m_val: val = m_val.group(2); found_val = True; break
                    if found_val: itens.append((data, desc, val))
                i += 1
        elif banco_detectado == "SICREDI":
            regex = re.compile(r'(\d{2}/[a-z]{3})\s+.*?\s+(.*?)\s+R\$\s?([\d.,]+)', re.IGNORECASE)
            for l in linhas:
                m = regex.search(l)
                if m: itens.append((m.group(1), m.group(2), m.group(3)))
        elif banco_detectado == "BRADESCO":
            regex = re.compile(r'(\d{2}/\d{2})\s+(.*?)\s+([\d.,]+)\s*$')
            for l in linhas:
                if "SALDO" not in l.upper() and "TOTAL" not in l.upper():
                    m = regex.search(l)
                    if m and "," in m.group(3): itens.append((m.group(1), m.group(2), m.group(3)))
        elif banco_detectado == "BB":
            regex = re.compile(r'(\d{2}/\d{2})\s+(.*?)\s+([\d.,]+)(\-?)$')
            for l in linhas:
                m = regex.search(l)
                if m and ("," in m.group(3) or "." in m.group(3)):
                    v = m.group(3)
                    if m.group(4) == "-": v = "-" + v
                    itens.append((m.group(1), m.group(2), v))

        dados_extraidos = []
        id_counter = 0
        for data, desc, valor in itens:
            val_limpo = str(valor).replace("R$", "").replace(" ", "").replace(".", "").replace(",", ".")
            try:
                val_float = float(val_limpo)
                chave_memoria = normalizar_descricao(desc)
                regra_salva = memoria_db.get(chave_memoria)

                if regra_salva:
                    for parte in regra_salva:
                        valor_proporcional = val_float * parte["proporcao"]
                        dados_extraidos.append({
                            "id": id_counter, "data": data, "desc": desc + " (Auto)", "valor": f"{valor_proporcional:.2f}".replace('.', ','),
                            "emp": parte.get("empresa", ""), "classif": parte.get("classificacao", ""), "cc": parte.get("centro_custo", ""),
                            "nf": "", "checked": False
                        })
                        id_counter += 1
                else:
                    dados_extraidos.append({
                        "id": id_counter, "data": data, "desc": desc.strip(), "valor": f"{val_float:.2f}".replace('.', ','),
                        "emp": "", "classif": "", "cc": "", "nf": "", "checked": False
                    })
                    id_counter += 1
            except: continue

        return {"sucesso": True, "banco": banco_detectado, "dados": dados_extraidos}
    except Exception as e: return {"erro": str(e)}

@eel.expose
def get_regras_memoria():
    memoria_db = carregar_regras_db()
    return list(memoria_db.keys())

@eel.expose
def obter_regra_especifica(chave):
     memoria_db = carregar_regras_db()
     return memoria_db.get(chave, [])

@eel.expose
def deletar_regra_memoria(chave):
    return deletar_regra_db(chave)

@eel.expose
def salvar_regra_memoria(desc_original, valor_total_orig, itens_rateio):
    chave = normalizar_descricao(desc_original)
    itens_para_salvar = []
    
    val_limpo = str(valor_total_orig).replace('R$', '').replace(' ', '').replace('.', '').replace(',', '.')
    val_tot = float(val_limpo)

    for item in itens_rateio:
        v_item_limpo = str(item['valor']).replace('R$', '').replace(' ', '').replace('.', '').replace(',', '.')
        val_item = float(v_item_limpo)
        itens_para_salvar.append({
            "proporcao": val_item / val_tot,
            "empresa": item['emp'], "classificacao": item['classif'], "centro_custo": item['cc']
        })
    
    sucesso = salvar_regra_db(chave, itens_para_salvar)
    return "Salvo com sucesso" if sucesso else "Erro ao salvar no banco."

@eel.expose
def salvar_sessao_bd(nome, dados_fatura, banco):
    return salvar_sessao_db(nome, banco, dados_fatura)

@eel.expose
def listar_sessoes_bd():
    return listar_sessoes_db()

@eel.expose
def carregar_sessao_bd(id_sessao):
    return carregar_sessao_db(id_sessao)

@eel.expose
def deletar_sessao_bd(id_sessao):
    deletar_sessao_db(id_sessao)
    return True

@eel.expose
def exportar_pacote(dados, pasta_destino, banco, caminho_fatura):
    try:
        if not pasta_destino or not os.path.exists(pasta_destino):
            return {"erro": "A pasta selecionada é inválida."}

        merger = PdfWriter()
        if caminho_fatura and os.path.exists(caminho_fatura): merger.append(caminho_fatura)

        temp_files = []
        nfs_adicionadas = set()

        for item in dados:
            nf_path = item.get("nf")
            if nf_path and os.path.exists(nf_path) and nf_path not in nfs_adicionadas:
                nfs_adicionadas.add(nf_path)
                if nf_path.lower().endswith(('.png', '.jpg', '.jpeg')):
                    import tempfile
                    img = Image.open(nf_path).convert('RGB')
                    temp_pdf = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
                    img.save(temp_pdf.name)
                    merger.append(temp_pdf.name)
                    temp_files.append(temp_pdf.name)
                elif nf_path.lower().endswith('.pdf'):
                    merger.append(nf_path)

        nome_pdf_final = f"FATURA_{banco}_{datetime.now().strftime('%H%M%S')}.pdf"
        caminho_pdf_final = os.path.join(pasta_destino, nome_pdf_final)
        
        # --- BLINDAGEM DO PDF (TRY/EXCEPT) ---
        aviso_pdf = ""
        try:
            merger.write(caminho_pdf_final)
            merger.close()
            url_pdf_final = caminho_pdf_final.replace("\\", "/")
        except Exception as e:
            # Se der erro de Permission Denied ou outro, nós não paramos!
            url_pdf_final = "" # A planilha não terá links pro PDF
            aviso_pdf = f"O PDF final falhou (provavelmente estava aberto ou sem permissão)."
            print(f"Erro ao salvar PDF: {e}")
            merger.close()


        for f in temp_files:
            try: os.remove(f)
            except: pass

        url_pdf_final = caminho_pdf_final.replace("\\", "/")

        final_list = []
        for item in dados:
            val_limpo = str(item["valor"]).replace("R$", "").replace(" ", "").replace(".", "").replace(",", ".")
            val_float = float(val_limpo) 
            
            final_list.append({
                "DATA": item["data"], "EMPRESA": item["emp"], "CLASSIFICAÇÃO": item["classif"],
                "DESCRIÇÃO": item["desc"], "CENTRO DE CUSTO": item["cc"], "VALOR": val_float,
                "COMPROVANTE": f'=HYPERLINK("file:///{url_pdf_final}", "Ver PDF Anexo")' if url_pdf_final else ""
            })
        
        df = pd.DataFrame(final_list)
        nome_excel = f"PLANILHA_{banco}_{datetime.now().strftime('%H%M%S')}.xlsx"
        caminho_excel_final = os.path.join(pasta_destino, nome_excel)
        
        writer = pd.ExcelWriter(caminho_excel_final, engine='xlsxwriter')
        df.to_excel(writer, index=False, sheet_name='Lançamentos')
        workbook = writer.book
        worksheet = writer.sheets['Lançamentos']
        
        f_cab = workbook.add_format({'bold': True, 'valign': 'vcenter', 'align': 'center', 'fg_color': '#003366', 'font_color': 'white', 'border': 1})
        f_cel = workbook.add_format({'border': 1, 'valign': 'vcenter'})
        f_moe = workbook.add_format({'num_format': 'R$ #,##0.00', 'border': 1, 'valign': 'vcenter'})
        f_link = workbook.add_format({'color': 'blue', 'underline': 1, 'border': 1, 'valign': 'vcenter', 'align': 'center'})
        
        for col_num, value in enumerate(df.columns.values): worksheet.write(0, col_num, value, f_cab)

        worksheet.set_column('A:A', 12, f_cel); worksheet.set_column('B:B', 15, f_cel) 
        worksheet.set_column('C:C', 25, f_cel); worksheet.set_column('D:D', 40, f_cel) 
        worksheet.set_column('E:E', 35, f_cel); worksheet.set_column('F:F', 15, f_moe)  
        worksheet.set_column('G:G', 20, f_link)   
        writer.close()
        
        # Nós sempre retornamos sucesso se o Excel foi gerado, mesmo que o PDF falhe
        return {"sucesso": True, "pasta": pasta_destino, "excel": caminho_excel_final, "aviso_pdf": aviso_pdf}
    except Exception as e:
        return {"erro": str(e)}

def fechar_programa(rota, websockets):
    if not websockets:
        print("Fechando sistema de forma forçada...")
        os._exit(0)

if __name__ == '__main__':
    init_db() 
    # Adicionamos port=0 (Acha a porta mais rápida livre) e cmdline_args (Abre mais rápido)
    eel.start('index.html', mode='chrome', size=(1500, 900), port=0, cmdline_args=['--incognito'], close_callback=fechar_programa)