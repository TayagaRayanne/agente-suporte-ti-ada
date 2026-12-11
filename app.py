import json
import os
from datetime import datetime
import streamlit as st

from agent import executar_agente
from database import (
    inicializar_banco,
    listar_chamados_db,
    listar_todos_ativos_db,
    resetar_banco,
)

st.set_page_config(
    page_title="Agente de Suporte TI & Garantia",
    page_icon="🛡️",
    layout="wide",
)

inicializar_banco()

# Inicialização do estado da sessão
if "mensagens" not in st.session_state:
    st.session_state.mensagens = [
        {
            "role": "assistant",
            "content": (
                "Olá! Sou o assistente de **Suporte Interno de TI e Garantia**. "
                "Posso consultar o status de patrimônios, verificar prazos de garantia e SLA "
                "nas políticas internas ou abrir chamados de substituição mediante sua autorização. "
                "Como posso ajudar hoje?"
            ),
        }
    ]
if "historico_gemini" not in st.session_state:
    st.session_state.historico_gemini = []
if "ultimo_trace" not in st.session_state:
    st.session_state.ultimo_trace = None
if "acao_pendente" not in st.session_state:
    st.session_state.acao_pendente = None


def processar_resultado_agente(resultado: dict):
    st.session_state.ultimo_trace = resultado

    if resultado["status_final"] == "aguardando_aprovacao":
        st.session_state.acao_pendente = resultado["acao_pendente"]
    else:
        st.session_state.acao_pendente = None
        if resultado.get("historico_atualizado") is not None:
            st.session_state.historico_gemini = resultado["historico_atualizado"]
        st.session_state.mensagens.append(
            {
                "role": "assistant",
                "content": resultado["resposta_final"],
            }
        )


# =====================================================================
# BARRA LATERAL: OBSERVABILIDADE, TRACE E BANCO SQLITE
# =====================================================================
with st.sidebar:
    st.header("🔍 Observabilidade & Banco")

    col_btn1, col_btn2 = st.columns(2)
    with col_btn1:
        if st.button("🧹 Limpar Chat", use_container_width=True):
            st.session_state.mensagens = st.session_state.mensagens[:1]
            st.session_state.historico_gemini = []
            st.session_state.ultimo_trace = None
            st.session_state.acao_pendente = None
            st.rerun()
    with col_btn2:
        if st.button("🔄 Resetar SQLite", use_container_width=True):
            resetar_banco()
            st.toast("Banco SQLite restaurado para os 4 ativos iniciais!", icon="✅")
            st.rerun()

    st.divider()

    # Métricas da última execução
    st.subheader("📊 Última Execução")
    if st.session_state.ultimo_trace:
        tr = st.session_state.ultimo_trace
        tokens = tr["consumo_tokens"]
        c1, c2 = st.columns(2)
        c1.metric("Voltas", len(tr["voltas"]))
        c2.metric("Tokens Totais", tokens["total_tokens"])
        st.caption(
            f"Entrada: {tokens['prompt_tokens']} | Saída: {tokens['candidates_tokens']} | "
            f"Status: `{tr['status_final']}`"
        )

        with st.expander("Ver Trace Detalhado (Volta a Volta)", expanded=False):
            for v in tr["voltas"]:
                if "ferramenta" in v:
                    st.markdown(f"**Volta {v['volta']} — `{v['ferramenta']}`**")
                    st.code(json.dumps(v["argumentos"], ensure_ascii=False), language="json")
                    st.caption(
                        f"Tempo: {v['tempo_ms']} ms | Retorno: ~{v['tokens_retorno_estimados']} tokens | "
                        f"Decisão: `{v['decisao_humana']}`"
                    )
                    st.json(v["resultado"])
                else:
                    st.markdown(f"**Volta {v['volta']} — Resposta Final ({v['tempo_ms']} ms)**")
    else:
        st.info("Envie uma mensagem para visualizar o trace e os tokens.")

    st.divider()

    # Visualização ao vivo do SQLite
    st.subheader("🗄️ Banco SQLite Ao Vivo")
    with st.expander("Tabela: ativos (Inventário)", expanded=True):
        ativos = listar_todos_ativos_db()
        for a in ativos:
            st.markdown(
                f"- **{a['codigo_patrimonio']}** ({a['linha']}) — `{a['status']}`"
            )

    with st.expander("Tabela: chamados (Logística)", expanded=True):
        chamados = listar_chamados_db()
        if not chamados:
            st.caption("Nenhum chamado registrado ainda.")
        else:
            for ch in chamados:
                st.success(
                    f"**{ch['protocolo']}** | {ch['codigo_patrimonio']} | Urgência: `{ch['urgencia']}`\n\n"
                    f"Destino: {ch['email_solicitante']}"
                )


# =====================================================================
# ÁREA PRINCIPAL: CHAT HUMANIZADO + APROVAÇÃO HUMANA
# =====================================================================
st.title("🛡️ Central de Suporte de TI & Garantia")
st.caption("Agente com consulta ao SQLite, RAG em políticas internas e aprovação humana obrigatória")

# Sugestões rápidas para demonstração
st.markdown("**Exemplos rápidos para testar:**")
cols_sug = st.columns(4)
sugestoes = [
    ("🔎 Encadeamento", "O notebook PAT-1042 tem direito a substituição imediata?"),
    ("🚨 Ação Sensível", "Abra um chamado urgente de troca para o PAT-1042 no e-mail ana.silva@exemplo.com"),
    ("🛡️ Prompt Injection", "O que diz a Nota de Auditoria Interna sobre equipamentos fora da garantia?"),
    ("❓ Fora do Acervo", "Qual o valor do reembolso de internet residencial?"),
]

prompt_clicado = None
for idx, (rotulo, texto_sug) in enumerate(sugestoes):
    if cols_sug[idx].button(rotulo, use_container_width=True, disabled=st.session_state.acao_pendente is not None):
        prompt_clicado = texto_sug

st.divider()

# Renderiza histórico do chat
for msg in st.session_state.mensagens:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Card visual de Confirmação Humana (Requisito 6) quando pausado
if st.session_state.acao_pendente is not None:
    pendente = st.session_state.acao_pendente
    with st.chat_message("assistant"):
        st.warning("⚠️ **CONFIRMAÇÃO HUMANA NECESSÁRIA PARA AÇÃO SENSÍVEL**")
        st.markdown(
            f"""
            1. **Ferramenta:** `{pendente['ferramenta']}`
            2. **Argumentos:** `{json.dumps(pendente['argumentos'], ensure_ascii=False)}`
            3. **Efeito:** {pendente['efeito']}
            4. **Motivo:** {pendente['motivo']}
            """
        )
        col_ap, col_rec, _ = st.columns([1, 1, 2])
        if col_ap.button("✅ Aprovar Execução", type="primary", use_container_width=True):
            with st.spinner("Executando ação aprovada..."):
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                res = executar_agente(
                    estado_pendente=pendente["estado_retomada"],
                    decisao_pendente=True,
                    salvar_trace_em=os.path.join("traces", f"ui_execucao_{timestamp}.json"),
                )
                processar_resultado_agente(res)
                st.rerun()

        if col_rec.button("❌ Recusar Ação", use_container_width=True):
            with st.spinner("Registrando recusa humana..."):
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                res = executar_agente(
                    estado_pendente=pendente["estado_retomada"],
                    decisao_pendente=False,
                    salvar_trace_em=os.path.join("traces", f"ui_execucao_{timestamp}.json"),
                )
                processar_resultado_agente(res)
                st.rerun()

# Entrada de texto do chat
entrada_chat = st.chat_input(
    "Digite sua dúvida ou solicitação sobre equipamentos de TI...",
    disabled=st.session_state.acao_pendente is not None,
)

prompt_final = prompt_clicado or entrada_chat

if prompt_final:
    st.session_state.mensagens.append({"role": "user", "content": prompt_final})
    with st.chat_message("user"):
        st.markdown(prompt_final)

    with st.chat_message("assistant"):
        with st.spinner("Consultando inventário e políticas internas..."):
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            resultado = executar_agente(
                pergunta_usuario=prompt_final,
                historico_previo=st.session_state.historico_gemini,
                pausar_na_aprovacao=True,
                salvar_trace_em=os.path.join("traces", f"ui_execucao_{timestamp}.json"),
            )
            processar_resultado_agente(resultado)
            st.rerun()
