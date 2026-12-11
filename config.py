"""
config.py
=========
Regras fixas do painel de Portabilidade. Tudo que vem da retomada (Partes 2, 4, 5 e 9)
e que muda com o negócio fica aqui, num lugar só.
"""

import os
from datetime import date
from pathlib import Path

# 07/12/2026 (Mike: "mande para o streamlit"): na nuvem o app não lê o banco. Lê o retrato já tratado
# (pasta dados_nuvem, sem cliente, contrato nem texto livre) que o exportar_nuvem.py grava na FPC-2375.
# O arquivo nuvem.flag só existe na cópia que vai para o GitHub.
NUVEM = (Path(__file__).parent / "nuvem.flag").exists()

# ---------------------------------------------------------------- banco de dados
SQL_SERVIDOR = os.environ.get("SQL_SERVIDOR", "FAC-DB53.facta.com.br")
SQL_BASE = os.environ.get("SQL_BASE", "Facta_01_BaseDados")
CONEXAO_ODBC = (
    "Driver={ODBC Driver 18 for SQL Server};"
    f"Server={SQL_SERVIDOR};Database={SQL_BASE};"
    "ApplicationIntent=ReadOnly;Encrypt=yes;TrustServerCertificate=yes;"
    "Trusted_Connection=yes;"
)
# Minutos que a base fica guardada na memória do app antes de ler o banco de novo (4 horas).
MINUTOS_CACHE = int(os.environ.get("PORT_MINUTOS_CACHE", "240"))
# Chave do botão "Reler o banco agora" (abrir o app com ?chave=<valor>). Vazia = sem botão.
CHAVE_ATUALIZAR = os.environ.get("PORT_CHAVE_ATUALIZAR", "")
# Modo teste: lê os parquet de teste/ em vez do banco (nunca usar em produção).
MODO_TESTE = os.environ.get("PORT_MODO_TESTE", "") == "1"

# ---------------------------------------------------------------- regras de negócio
BASE_INICIO = date(2026, 6, 1)
TARIFA_CIP = 15.72
PRAZO_CIP_DIAS_UTEIS = 5

REGIONAIS = {
    763: "Adriele da Silva Souza",
    3026: "Mayara Novais Lopes",
    3826: "Cinara Regina Kemerich",
    5452: "Cristiane Carvalho Gebelatto",
    6621: "Thaysa Sandim de Souza",
    15556: "Fernanda Aparecida Tomazini",
}
OUTRAS = "OUTRAS ESTRUTURAS"

CANCELADOS = {28, 29, 108, 156, 275}
FORA_DAS_VIVAS = CANCELADOS | {280}
REFIN_NAO_ANDAMENTO = {16, 28, 29, 108, 156, 275, 280}
PAGOS = {16, 17, 31}

# Feriados nacionais (dFeriados). Atualizar na virada do ano.
FERIADOS = [
    "2026-01-01", "2026-02-16", "2026-02-17", "2026-04-03", "2026-04-21", "2026-05-01",
    "2026-06-04", "2026-09-07", "2026-10-12", "2026-11-02", "2026-11-15", "2026-11-20",
    "2026-12-25", "2026-12-31",   # 31/12: sem expediente (regra do Mike, 01/12/2026)
]

# ---------------------------------------------------------------- régua de cores (Parte 9)
# 08/12/2026 (Mike: "organize e corrija de maneira mais limpa"): mesma régua, tons mais sóbrios que
# funcionam no tema claro da nuvem e no escuro da rede interna. O vermelho puro (#FF0000) da Visão Rede
# passou para o vermelho da régua. Valores antigos no config.py.bak_08dez_formatacao.
CINZA = "#8A94A6"
AZUL = "#2563C9"
LARANJA = "#E8792B"
AMARELO = "#E5A823"
VERMELHO = "#D14343"
AZUL_ESCURO = "#0A2A6B"
AZUL_CLARO = "#7AAEF0"        # barras do ASSINADO POR DIA (decisão de 02/10, hex a confirmar)
PALETA_CANAL = ["#2563C9", "#E8792B", "#2E9E8F", "#8E5BC8", "#8A94A6"]
COR_GRAFICO_PERDA_REDE = VERMELHO
COR_GRAFICO_EFETIVA_REDE = LARANJA
