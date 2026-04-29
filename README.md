Sistema de Controle de Compras e Consolidação de Faturas

Uma aplicação desktop robusta desenvolvida em Python para otimizar o lançamento, rateio e consolidação de notas fiscais. O sistema atua como uma interface intermediária segura entre os usuários e as planilhas oficiais de controle corporativo, prevenindo corrupção de arquivos e lidando com cenários de concorrência em rede.

🎯 O Problema e a Solução

Em ambientes corporativos, o uso simultâneo de planilhas complexas do Excel (com macros e vínculos externos) frequentemente gera erros de "Arquivo em Uso" ou corrupção de dados devido à sobrescrita de XML.

Este sistema resolve essa dor centralizando os lançamentos em uma interface gráfica intuitiva (salva em um banco de dados local). Ele utiliza a interface COM do Windows para injetar os dados diretamente no motor do Excel em segundo plano, garantindo a integridade estrutural das planilhas .xlsm. Caso a planilha esteja travada por outro usuário, o sistema possui um mecanismo de Fila de Espera (Sincronização Offline).

✨ Principais Funcionalidades e Desafios Superados

Injeção de Dados Blindada (Win32COM): Substituição de bibliotecas de manipulação de XML (como openpyxl) pelo controle direto do processo EXCEL.EXE via pywin32. Isso evitou a corrupção de macros, botões e formatações preexistentes na planilha oficial.

Mecanismo de "Sincronização de Pendentes": Se o Excel corporativo estiver aberto em outro terminal na rede local, o sistema salva o rateio no banco .json local com uma flag sincronizado: false. O usuário pode continuar trabalhando e clicar em "Sincronizar Pendentes" posteriormente para injetar o lote na planilha via background.

Sensor Dinâmico de Última Linha: Algoritmo customizado (Top-Down e Bottom-Up) para localizar a inserção correta de dados, ignorando células com formatação vazia, validações de dados invisíveis ou cabeçalhos mesclados dinâmicos.

Múltiplos Rateios por Fatura: Permite que o valor total de uma única nota seja dividido em diferentes centros de custos, classes, parcelas e datas de vencimento, validando matematicamente o total antes da submissão.

Exportação Personalizada: Geração de relatórios filtrados instantâneos em .xlsx utilizando pandas, baseados nos itens selecionados no histórico local.

Tratamento de Indexação de UI (Tkinter): Implementação de IDs invisíveis no componente Treeview para prevenir a perda de referências e bugs de tipagem (ex: zeros à esquerda omitidos) durante a edição e exclusão de notas.

🛠️ Tecnologias Utilizadas

Linguagem: Python 3.14

Interface Gráfica: tkinter + ttkbootstrap (tematização moderna)

Automação Windows/Office: pywin32 (win32com.client, pythoncom)

Processamento de Dados: pandas

Banco de Dados: Arquivo local em JSON (NoSQL)

Empacotamento: PyInstaller (geração de binário .exe standalone)

🚀 Como rodar localmente

1. Clone o repositório

Bash
git clone https://github.com/jvperetti/consolidador-de-faturas.git
cd consolidador-de-faturas
2. Crie e ative um ambiente virtual (Opcional, mas recomendado)

Bash
python -m venv venv
venv\Scripts\activate
3. Instale as dependências

Bash
pip install pandas ttkbootstrap pywin32 openpyxl pillow
4. Execute a aplicação

Bash
python app_compras.py
(Nota: Para testar a injeção via Win32COM, é necessário possuir o Microsoft Office instalado na máquina Windows local e ajustar o PATH_PLANILHA_OFICIAL no código fonte).