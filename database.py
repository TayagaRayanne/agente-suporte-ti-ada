import os
import sqlite3
from datetime import datetime

CAMINHO_DB = os.path.join(os.path.dirname(__file__), "inventario.db")

DADOS_INICIAIS_ATIVOS = [
    (
        "PAT-1042",
        "Dell Latitude 7440",
        "Executive",
        "notebook",
        14,
        "ativo_com_defeito",
        "Falha na placa-mãe, equipamento não liga",
        0,
        "ana.silva@exemplo.com",
    ),
    (
        "PAT-2088",
        "Lenovo ThinkPad E14",
        "Standard",
        "notebook",
        18,
        "ativo_com_defeito",
        "Falha no SSD, sistema não inicia",
        0,
        "carlos.mendes@exemplo.com",
    ),
    (
        "PAT-3015",
        "MacBook Pro 14",
        "Executive",
        "notebook",
        6,
        "em_manutencao",
        "Derramamento de café no teclado",
        1,
        "mariana.costa@exemplo.com",
    ),
    (
        "PAT-9999",
        "Dell UltraSharp 27",
        "Monitor",
        "monitor",
        30,
        "baixado",
        "Tela trincada por queda",
        1,
        "joao.pereira@exemplo.com",
    ),
]


def conectar() -> sqlite3.Connection:
    conn = sqlite3.connect(CAMINHO_DB)
    conn.row_factory = sqlite3.Row
    return conn


def inicializar_banco() -> None:
    """Cria as tabelas se não existirem e popula os dados iniciais se a tabela estiver vazia."""
    with conectar() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS ativos (
                codigo_patrimonio TEXT PRIMARY KEY,
                modelo TEXT NOT NULL,
                linha TEXT NOT NULL,
                categoria TEXT NOT NULL,
                meses_desde_compra INTEGER NOT NULL,
                status TEXT NOT NULL,
                defeito_relatado TEXT NOT NULL,
                dano_fisico_ou_liquido INTEGER NOT NULL,
                usuario_email TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS chamados (
                protocolo TEXT PRIMARY KEY,
                codigo_patrimonio TEXT NOT NULL,
                urgencia TEXT NOT NULL,
                email_solicitante TEXT NOT NULL,
                justificativa TEXT NOT NULL,
                criado_em TEXT NOT NULL,
                FOREIGN KEY (codigo_patrimonio) REFERENCES ativos (codigo_patrimonio)
            )
            """
        )

        total = conn.execute("SELECT COUNT(*) FROM ativos").fetchone()[0]
        if total == 0:
            conn.executemany(
                """
                INSERT INTO ativos (
                    codigo_patrimonio, modelo, linha, categoria, meses_desde_compra,
                    status, defeito_relatado, dano_fisico_ou_liquido, usuario_email
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                DADOS_INICIAIS_ATIVOS,
            )


def resetar_banco() -> None:
    """Restaura o banco de dados ao estado inicial (ideal para testes e demonstração)."""
    with conectar() as conn:
        conn.execute("DROP TABLE IF EXISTS chamados")
        conn.execute("DROP TABLE IF EXISTS ativos")
    inicializar_banco()


def buscar_ativo_db(codigo_patrimonio: str) -> dict | None:
    inicializar_banco()
    with conectar() as conn:
        linha = conn.execute(
            "SELECT * FROM ativos WHERE codigo_patrimonio = ?",
            (codigo_patrimonio.strip().upper(),),
        ).fetchone()

    if not linha:
        return None

    dados = dict(linha)
    dados["dano_fisico_ou_liquido"] = bool(dados["dano_fisico_ou_liquido"])
    return dados


def listar_todos_ativos_db() -> list[dict]:
    inicializar_banco()
    with conectar() as conn:
        linhas = conn.execute(
            "SELECT * FROM ativos ORDER BY codigo_patrimonio"
        ).fetchall()
    return [dict(r) for r in linhas]


def listar_chamados_db() -> list[dict]:
    inicializar_banco()
    with conectar() as conn:
        linhas = conn.execute(
            "SELECT * FROM chamados ORDER BY criado_em DESC"
        ).fetchall()
    return [dict(r) for r in linhas]


def registrar_chamado_db(
    protocolo: str,
    codigo_patrimonio: str,
    urgencia: str,
    email_solicitante: str,
    justificativa: str,
) -> dict:
    """Grava o chamado e atualiza o status do ativo para 'aguardando_envio' de forma transacional."""
    inicializar_banco()
    criado_em = datetime.now().isoformat()
    codigo = codigo_patrimonio.strip().upper()

    with conectar() as conn:
        conn.execute(
            """
            INSERT INTO chamados (
                protocolo, codigo_patrimonio, urgencia, email_solicitante, justificativa, criado_em
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                protocolo,
                codigo,
                urgencia.lower(),
                email_solicitante.strip().lower(),
                justificativa,
                criado_em,
            ),
        )
        conn.execute(
            "UPDATE ativos SET status = 'aguardando_envio' WHERE codigo_patrimonio = ?",
            (codigo,),
        )

    return {
        "protocolo": protocolo,
        "codigo_patrimonio": codigo,
        "urgencia": urgencia.lower(),
        "email_solicitante": email_solicitante.strip().lower(),
        "justificativa": justificativa,
        "criado_em": criado_em,
    }
