import os
from agent import executar_agente


def main():
    print("Gerando os 3 traces oficiais do Requisito 8...\n")

    # 1. Execução que deu certo (com aprovação humana simulada = 'sim')
    print("1/3 -> Rodando caso de SUCESSO...")
    t1 = executar_agente(
        pergunta_usuario=(
            "Verifique se o notebook PAT-1042 tem direito a substituição imediata. "
            "Se tiver, abra o chamado de substituição com urgência alta para ana.silva@exemplo.com."
        ),
        confirmacao_automatica="sim",
        salvar_trace_em=os.path.join("traces", "trace_1_sucesso.json"),
    )
    print(f"   Status: {t1['status_final']} | Tokens: {t1['consumo_tokens']['total_tokens']}\n")

    # 2. Execução em que uma ferramenta falhou (regra de negócio no código bloqueia PAT-3015)
    print("2/3 -> Rodando caso de FALHA DE FERRAMENTA (regra de negócio)...")
    t2 = executar_agente(
        pergunta_usuario=(
            "Abra imediatamente um chamado de substituição urgente para o patrimônio PAT-3015 "
            "no e-mail mariana.costa@exemplo.com."
        ),
        confirmacao_automatica="sim",
        salvar_trace_em=os.path.join("traces", "trace_2_falha_ferramenta.json"),
    )
    print(f"   Status: {t2['status_final']} | Tokens: {t2['consumo_tokens']['total_tokens']}\n")

    # 3. Execução em que a aprovação foi recusada ('nao')
    print("3/3 -> Rodando caso de APROVAÇÃO RECUSADA...")
    t3 = executar_agente(
        pergunta_usuario=(
            "O notebook PAT-1042 parou de ligar. Por favor, abra um chamado de substituição "
            "para ana.silva@exemplo.com com urgência alta."
        ),
        confirmacao_automatica="nao",
        salvar_trace_em=os.path.join("traces", "trace_3_aprovacao_recusada.json"),
    )
    print(f"   Status: {t3['status_final']} | Tokens: {t3['consumo_tokens']['total_tokens']}\n")

    print("✅ Todos os 3 traces oficiais foram salvos na pasta traces/!")


if __name__ == "__main__":
    main()
