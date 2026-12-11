# 🛡️ Central de Suporte de TI & Garantia de Equipamentos

> Agente de IA desenvolvido para automatizar a triagem de suporte técnico, validar regras de garantia e SLA em políticas internas e registrar chamados de substituição de equipamentos mediante aprovação humana obrigatória.

**Integrantes:** Elaine Rodrigues Leandro; Fabrício Mendes Ribeiro; Miguel Souza Lima; Tayga Rayanne Rodrigues Oliveira\
**Curso:** Agentes de IA e Arquiteturas com Agentes — Núclea Ser+ Tech (Ada Tech), Turma 1759

---

## 📋 Visão Geral: O que o agente faz?

Na rotina de suporte de TI, decidir se um equipamento com defeito pode ser substituído imediatamente exige cruzar **dados dinâmicos do inventário** (modelo, tempo de uso, status e defeito) com **regras textuais da empresa** (prazos de garantia por linha, exclusões por mau uso e níveis de SLA).

Este agente resolve esse fluxo em três passos:

1. **Consulta o inventário:** Verifica os dados técnicos e o status atual do patrimônio solicitado.
2. **Pesquisa as políticas internas:** Busca nas normas da empresa se o equipamento está coberto, citando exatamente o documento e a seção de onde tirou a informação.
3. **Executa ações com segurança:** Quando o equipamento é elegível e o usuário solicita a troca, prepara a abertura do chamado na logística, mas **pausa a execução** para exigir confirmação humana explícita antes de gravar qualquer alteração irreversível.

---

## 🚀 Evolução do Projeto em 2 Etapas

Para garantir estabilidade e cumprir todos os prazos e exigências técnicas, construímos o projeto em duas fases bem definidas:

### Etapa 1: Núcleo Funcional e Conformidade (MVP)

Construção da arquitetura central em Python utilizando o SDK oficial do Google Gemini (`google-genai`), implementando o loop de decisão do agente com teto de voltas, leitura exata de tokens, busca em documentos com citação de fonte, travas de regra de negócio no código, confirmação humana via terminal (`main.py`), gravação de *traces* e a bateria automatizada de testes (Antes vs. Depois).

### Etapa 2: Persistência Real e Interface Visual (Melhorias)

Com o núcleo validado e versionado, evoluímos a aplicação para uma experiência mais próxima de um produto real:

* **Banco de Dados SQLite (`database.py`):** Substituição do dicionário em memória por persistência relacional (`inventario.db`), atualizando o status do equipamento e registrando protocolos de chamado de forma transacional.
* **Interface Web Interativa (`app.py`):** Criação de um painel em **Streamlit** com chat contínuo (memória na sessão), card visual de aprovação com botões de **Aprovar / Recusar** e barra lateral de observabilidade mostrando tokens, *trace* volta a volta e as tabelas do SQLite ao vivo.

---

## 🏗️ Arquitetura e Decisões Técnicas (Requisitos do Projeto)

### 1. Por que este domínio precisa de um agente?

O problema exige **encadeamento condicional**: o agente não sabe qual regra de garantia pesquisar antes de consultar o patrimônio e descobrir sua linha (*Executive*, *Standard* ou *Monitor*), o tempo desde a compra e o tipo de defeito.

* *Quando um fluxo fixo bastaria?* Para perguntas gerais sobre regras estáticas, como *"Qual é o horário de expediente da logística?"*, uma busca simples sem loop de decisão resolveria. O agente se justifica na investigação em múltiplas etapas e na triagem antes de ações críticas.

### 2. Ferramentas e Níveis de Risco (`tools.py`)

Cada ferramenta possui schema completo com descrição de **quando usar**, **quando não usar**, parâmetros obrigatórios e listas fechadas (`enum`):

| Ferramenta | Categoria | Risco | Função no Sistema |
| :--- | :--- | :--- | :--- |
| `consultar_ativo` | Consulta comum | **Baixo** | Lê os dados cadastrais e o status de um patrimônio na tabela `ativos` do SQLite. |
| `buscar_politica_ti` | Recuperação | **Baixo** | Pesquisa nos 3 documentos da pasta `acervo/` (16 seções) e retorna os 3 trechos mais relevantes com a fonte `(documento, seção)`. |
| `abrir_chamado_substituicao` | Sensível | **Alto** | Registra um protocolo irreversível na tabela `chamados`, muda o status do ativo para `aguardando_envio` e notifica a logística. |

### 3. Travas de Regra de Negócio no Código

Além das instruções no prompt, a função `abrir_chamado_substituicao` valida regras determinísticas em Python antes de gravar no banco:

* Bloqueia patrimônios inexistentes ou que já estejam com status `em_manutencao`, `baixado` ou `aguardando_envio`;
* Aceita apenas níveis de urgência válidos (`alta`, `media`, `baixa`);
* Restringe o envio de notificações exclusivamente ao domínio corporativo permitido (`@exemplo.com`).

### 4. Loop com Parada Natural e Teto (`max_voltas = 6`)

O loop encerra naturalmente quando o modelo responde sem solicitar ferramentas. Como as tarefas do domínio levam de **1 a 4 voltas** (consulta simples, encadeamento ou abertura de chamado), definimos o teto de **6 voltas** como margem de segurança. Se o limite for atingido, o sistema interrompe como **falha controlada** (`falha_teto_voltas`), sem retornar respostas incompletas.

### 5. Controle de Histórico (Compactação na Fonte)

Optamos por **compactar na fonte** dentro de `buscar_politica_ti`: o Python pontua as seções localmente e devolve apenas os **3 trechos mais relevantes** para o histórico do modelo.

* **Vantagem:** Reduz drasticamente o consumo de tokens e evita ruído no contexto.
* **Trade-off observado:** Se uma única busca misturar dois temas distintos (ex.: garantia e SLA na mesma query), o corte *top-3* pode priorizar apenas um dos arquivos. Já a alternativa de *resumir o histórico* exigiria chamadas extras ao LLM, aumentando latência e gasto de tokens.

### 6. Aprovação Humana (Atual vs. Produção)

* **No projeto:** O fluxo pausa antes da ferramenta sensível e exibe os 4 itens obrigatórios (**ferramenta, argumentos, efeito e motivo**), aguardando aprovação no terminal (`main.py`) ou nos botões da interface web (`app.py`). Em caso de recusa, o modelo recebe o aviso de decisão humana e não tenta repetir a ação.
* **Em um sistema real:** A execução seria assíncrona — o backend salvaria o estado pendente no banco (`AGUARDANDO_APROVACAO`), enviaria um webhook com botões para o Slack/Teams do analista responsável e retomaria o agente somente após o callback autenticado.

---

## 🔧 Adaptações Realizadas

1. **Modelo e SDK:** Em substituição à API paga da Anthropic utilizada nos exemplos de aula, adotamos o SDK oficial `google-genai` (`gemini-3.5-flash-lite`) via Google AI Studio (Free Tier), utilizando suporte nativo a *Function Calling* e leitura exata de tokens pelo campo `usage_metadata`.
2. **Controle de Taxa (Rate Limit):** Nos testes automatizados (`avaliacao/rodar_testes.py`), incluímos pausas entre os casos para respeitar o limite de 15 requisições por minuto (RPM) do plano gratuito.
3. **Ambiente Simulado:** Todos os patrimônios, colaboradores e e-mails (`@exemplo.com`) são fictícios.

---

## 📁 Estrutura de Pastas

```text
meu-agente/
├── acervo/                      # Base de conhecimento (3 documentos, 16 seções + teste de prompt injection)
│   ├── politica_garantia.md
│   ├── procedimentos_estoque.md
│   └── sla_atendimento.md
├── avaliacao/                   # Bateria de 5 testes e resultados comparativos (Antes vs. Depois)
│   ├── relatorio_testes.md
│   ├── resultados_antes_depois.json
│   └── rodar_testes.py
├── traces/                      # Logs detalhados das 3 execuções obrigatórias (Requisito 8)
│   ├── trace_1_sucesso.json
│   ├── trace_2_falha_ferramenta.json
│   └── trace_3_aprovacao_recusada.json
├── agent.py                     # Motor do agente (loop, teto, tokens, trace e pausa para aprovação)
├── app.py                       # Interface visual interativa em Streamlit
├── database.py                  # Camada de persistência em SQLite
├── gerar_traces.py              # Script gerador dos 3 traces oficiais
├── main.py                      # Interface interativa via terminal
├── requirements.txt             # Dependências do projeto
├── tools.py                     # Declaração e implementação das 3 ferramentas
└── README.md                    # Documentação do projeto
```

---

## ▶️ Como Executar o Projeto

### 1. Preparar o ambiente

```bash
# Criar e ativar o ambiente virtual (Windows PowerShell)
python -m venv .venv
.venv\Scripts\Activate.ps1

# Instalar as dependências
pip install -r requirements.txt
```

### 2. Configurar a chave de API

Crie um arquivo `.env` na raiz do projeto com a sua chave gratuita do Google AI Studio:

```env
GEMINI_API_KEY=sua_chave_aqui
```

### 3. Rodar a aplicação

* **Pela interface visual (recomendado):**

```bash
streamlit run app.py
```

* **Pelo terminal:**

```bash
python main.py
```

### 4. Reproduzir os traces e os testes de avaliação

```bash
# Gerar os 3 traces oficiais na pasta traces/
python gerar_traces.py

# Executar os 5 casos de teste (Rodada 1: Antes vs. Rodada 2: Depois)
python avaliacao/rodar_testes.py
```
