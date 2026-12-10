import os
from datetime import datetime
from agent import executar_agente


def main():
    print("=" * 60)
    print("🤖 AGENTE DE SUPORTE DE TI E GARANTIA DE EQUIPAMENTOS")
    print("Digite sua solicitação ou 'sair' para encerrar.")
    print("=" * 60)

    while True:
        pergunta = input("\nVocê: ").strip()
        if not pergunta:
            continue
        if pergunta.lower() in ("sair", "exit", "quit"):
            print("Encerrando o agente.")
            break

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        caminho_trace = os.path.join("traces", f"execucao_{timestamp}.json")

        try:
            resultado = executar_agente(
                pergunta_usuario=pergunta,
                max_voltas=6,
                salvar_trace_em=caminho_trace,
            )

            print("\n" + "-" * 60)
            print(f"Agente:\n{resultado['resposta_final']}")
            print("-" * 60)
            tokens = resultado["consumo_tokens"]
            print(
                f"📊 Resumo: {len(resultado['voltas'])} volta(s) | "
                f"Tokens: {tokens['total_tokens']} "
                f"(entrada: {tokens['prompt_tokens']}, saída: {tokens['candidates_tokens']}) | "
                f"Status: {resultado['status_final']}"
            )
            print(f"📝 Trace salvo em: {caminho_trace}")

        except Exception as e:
            print(f"\n❌ Erro durante a execução: {e}")


if __name__ == "__main__":
    main()