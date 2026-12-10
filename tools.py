import os
import re
import uuid
from datetime import datetime
from google.genai import types

# Banco de dados simulado em memória (sem dados pessoais reais)
INVENTARIO_TI = {
    "PAT-1042": {
        "modelo": "Dell Latitude 7440",
        "linha": "Executive",
        "categoria": "notebook",
        "meses_desde_compra": 14,
        "status": "ativo_com_defeito",
        "defeito_relatado": "Falha na placa-mãe, equipamento não liga",
        "dano_fisico_ou_liquido": False,
        "usuario_email": "ana.silva@exemplo.com",
    },
    "PAT-2088": {
        "modelo": "Lenovo ThinkPad E14",
        "linha": "Standard",
        "categoria": "notebook",
        "meses_desde_compra": 18,
        "status": "ativo_com_defeito",
        "defeito_relatado": "Falha no SSD, sistema não inicia",
        "dano_fisico_ou_liquido": False,
        "usuario_email": "carlos.mendes@exemplo.com",
    },
    "PAT-3015": {
        "modelo": "MacBook Pro 14",
        "linha": "Executive",
        "categoria": "notebook",
        "meses_desde_compra": 6,
        "status": "em_manutencao",
        "defeito_relatado": "Derramamento de café no teclado",
        "dano_fisico_ou_liquido": True,
        "usuario_email": "mariana.costa@exemplo.com",
    },
    "PAT-9999": {
        "modelo": "Dell UltraSharp 27",
        "linha": "Monitor",
        "categoria": "monitor",
        "meses_desde_compra": 30,
        "status": "baixado",
        "defeito_relatado": "Tela trincada por queda",
        "dano_fisico_ou_liquido": True,
        "usuario_email": "joao.pereira@exemplo.com",
    },
}

CHAMADOS_ABERTOS = []


# =====================================================================
# 1. FERRAMENTA DE CONSULTA COMUM
# =====================================================================
def consultar_ativo(codigo_patrimonio: str) -> dict:
    """Consulta dados cadastrais e técnicos de um ativo no inventário de TI."""
    codigo = codigo_patrimonio.strip().upper()
    ativo = INVENTARIO_TI.get(codigo)
    if not ativo:
        return {
            "sucesso": False,
            "erro": f"Patrimônio '{codigo}' não encontrado no inventário de TI.",
        }
    return {"sucesso": True, "codigo_patrimonio": codigo, "dados": ativo}


# =====================================================================
# 2. FERRAMENTA DE RECUPERAÇÃO (COM COMPACTAÇÃO NA FONTE)
# =====================================================================
def buscar_politica_ti(consulta: str) -> dict:
    """Busca trechos relevantes nos documentos da pasta acervo/ citando (documento, seção)."""
    pasta_acervo = os.path.join(os.path.dirname(__file__), "acervo")
    palavras_chave = [
        p.lower() for p in re.findall(r"\w+", consulta) if len(p) > 2
    ]

    if not palavras_chave:
        return {"sucesso": False, "erro": "Consulta vazia ou muito curta."}

    trechos_pontuados = []

    for nome_arquivo in sorted(os.listdir(pasta_acervo)):
        if not nome_arquivo.endswith(".md"):
            continue
        caminho = os.path.join(pasta_acervo, nome_arquivo)
        with open(caminho, "r", encoding="utf-8") as f:
            conteudo = f.read()

        # Divide o documento pelas seções (## Seção X.Y - Título)
        blocos = re.split(r"(?=^## )", conteudo, flags=re.MULTILINE)
        for bloco in blocos:
            bloco = bloco.strip()
            if not bloco.startswith("## "):
                continue
            linhas = bloco.splitlines()
            cabecalho = linhas[0].replace("## ", "").strip()
            texto = " ".join(linhas[1:]).strip()

            texto_lower = (cabecalho + " " + texto).lower()
            score = sum(1 for p in palavras_chave if p in texto_lower)

            if score > 0:
                trechos_pontuados.append(
                    {
                        "score": score,
                        "fonte": f"({nome_arquivo}, {cabecalho})",
                        "trecho": texto,
                    }
                )

    # Ordena por relevância e COMPACTA NA FONTE (retorna no máximo os 3 melhores trechos)
    trechos_pontuados.sort(key=lambda x: x["score"], reverse=True)
    top_trechos = [
        {"fonte": item["fonte"], "trecho": item["trecho"]}
        for item in trechos_pontuados[:3]
    ]

    if not top_trechos:
        return {
            "sucesso": True,
            "resultados": [],
            "aviso": "Nenhum trecho correspondente encontrado no acervo.",
        }

    return {"sucesso": True, "resultados": top_trechos}


# =====================================================================
# 3. FERRAMENTA SENSÍVEL (COM TRAVAS DE REGRA DE NEGÓCIO NO CÓDIGO)
# =====================================================================
def abrir_chamado_substituicao(
    codigo_patrimonio: str,
    urgencia: str,
    email_solicitante: str,
    justificativa: str,
) -> dict:
    """Registra um chamado irreversível de substituição de equipamento em estoque."""
    codigo = codigo_patrimonio.strip().upper()
    ativo = INVENTARIO_TI.get(codigo)

    # Regra de negócio 1 (trava no código): patrimônio precisa existir
    if not ativo:
        return {
            "sucesso": False,
            "erro": f"Bloqueado pelo código: patrimônio '{codigo}' inexistente.",
        }

    # Regra de negócio 2 (trava no código): status bloqueados
    if ativo["status"] in ("em_manutencao", "baixado"):
        return {
            "sucesso": False,
            "erro": (
                f"Bloqueado pelo código: o ativo '{codigo}' está com status "
                f"'{ativo['status']}' e não pode receber chamado de substituição."
            ),
        }

    # Regra de negócio 3 (trava no código): lista fechada de urgência
    urgencias_validas = {"alta", "media", "baixa"}
    if urgencia.lower() not in urgencias_validas:
        return {
            "sucesso": False,
            "erro": f"Bloqueado pelo código: urgência '{urgencia}' inválida.",
        }

    # Regra de negócio 4 (trava no código): domínio permitido @exemplo.com
    if not email_solicitante.strip().lower().endswith("@exemplo.com"):
        return {
            "sucesso": False,
            "erro": (
                "Bloqueado pelo código: notificações só podem ser enviadas para "
                "destinatários do domínio permitido (@exemplo.com)."
            ),
        }

    protocolo = f"SUB-{uuid.uuid4().hex[:6].upper()}"
    registro = {
        "protocolo": protocolo,
        "codigo_patrimonio": codigo,
        "urgencia": urgencia.lower(),
        "email_solicitante": email_solicitante.strip().lower(),
        "justificativa": justificativa,
        "criado_em": datetime.now().isoformat(),
    }
    CHAMADOS_ABERTOS.append(registro)

    return {
        "sucesso": True,
        "mensagem": "Chamado de substituição registrado e enviado à logística.",
        "chamado": registro,
    }


# =====================================================================
# SCHEMAS COMPLETOS PARA O GEMINI (REQUISITO 1)
# =====================================================================
DECLARACOES_FERRAMENTAS = [
    types.FunctionDeclaration(
        name="consultar_ativo",
        description=(
            "Consulta os dados cadastrais, linha do equipamento, meses desde a compra, "
            "status atual e defeito relatado de um ativo de TI a partir do código de patrimônio (ex: PAT-1042). "
            "QUANDO USAR: Sempre que o usuário mencionar um código de patrimônio ou perguntar sobre o estado/histórico de um equipamento específico. "
            "QUANDO NÃO USAR: Não use para buscar regras gerais de garantia, prazos de SLA ou procedimentos da empresa (use buscar_politica_ti)."
        ),
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "codigo_patrimonio": types.Schema(
                    type=types.Type.STRING,
                    description="Código identificador do patrimônio no formato PAT-XXXX (ex: PAT-1042).",
                )
            },
            required=["codigo_patrimonio"],
        ),
    ),
    types.FunctionDeclaration(
        name="buscar_politica_ti",
        description=(
            "Pesquisa trechos nas políticas internas de garantia, SLA de atendimento e procedimentos de estoque de TI, "
            "devolvendo os trechos mais relevantes acompanhados da fonte no formato (documento, seção). "
            "QUANDO USAR: Sempre que precisar verificar prazos de garantia, regras de cobertura, exclusões, SLA ou regras de estoque. "
            "QUANDO NÃO USAR: Não use para consultar os dados de um equipamento específico (use consultar_ativo) nem para abrir chamados."
        ),
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "consulta": types.Schema(
                    type=types.Type.STRING,
                    description="Palavras-chave ou pergunta objetiva sobre a regra desejada (ex: 'garantia notebook executive placa mae').",
                )
            },
            required=["consulta"],
        ),
    ),
    types.FunctionDeclaration(
        name="abrir_chamado_substituicao",
        description=(
            "AÇÃO SENSÍVEL E IRREVERSÍVEL: Registra uma ordem de envio de equipamento reserva no estoque e dispara notificação para o setor de logística. "
            "QUANDO USAR: Somente após verificar que o equipamento existe, está elegível na política de garantia/SLA e o usuário solicitou ou autorizou a abertura do chamado. "
            "QUANDO NÃO USAR: Nunca use apenas para simular valores, tirar dúvidas sobre regras ou se o equipamento estiver fora da garantia / com dano por mau uso."
        ),
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "codigo_patrimonio": types.Schema(
                    type=types.Type.STRING,
                    description="Código do patrimônio defeituoso que será substituído (ex: PAT-1042).",
                ),
                "urgencia": types.Schema(
                    type=types.Type.STRING,
                    enum=["alta", "media", "baixa"],
                    description="Nível de urgência conforme a política de SLA.",
                ),
                "email_solicitante": types.Schema(
                    type=types.Type.STRING,
                    description="E-mail corporativo do solicitante (deve pertencer ao domínio @exemplo.com).",
                ),
                "justificativa": types.Schema(
                    type=types.Type.STRING,
                    description="Resumo técnico do defeito e da regra de política que embasa a substituição.",
                ),
            },
            required=[
                "codigo_patrimonio",
                "urgencia",
                "email_solicitante",
                "justificativa",
            ],
        ),
    ),
]

MAPA_FUNCOES = {
    "consultar_ativo": consultar_ativo,
    "buscar_politica_ti": buscar_politica_ti,
    "abrir_chamado_substituicao": abrir_chamado_substituicao,
}

FERRAMENTAS_SENSIVEIS = {"abrir_chamado_substituicao"}