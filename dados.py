"""
dados.py
========
Lê o FAC-DB53 (só leitura) com as mesmas consultas do Power Query e monta as tabelas
que as telas usam:

  mult    -> fPortabilidade (múltipla, tipos 17 e 18) já com as colunas calculadas
  comum   -> fPortComum (comum, só tipo 17)
  cor     -> dCorretor (ativos, todos os canais) com REGIONAL, CANAL, GESTOR, COORDENADOR

A base fica guardada na memória do app por config.MINUTOS_CACHE minutos e é a mesma
para todos os usuários. Nada é gravado em disco.
"""

from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

import config as C
import regras as R

PASTA = Path(__file__).parent
PASTA_SQL = PASTA / "sql"
PASTA_TESTE = PASTA / "teste"

DATAS = ["DATA_CADASTRO", "DATA3", "DATAEFETIVACAO", "DT_PRIMEIRO_PEDIDO_CIP", "DT_ULTIMO_PEDIDO_CIP",
         "DT_ACEITE_CTC", "DT_RETORNO_SALDO", "DT_SALDO_QUITADO", "DT_ASSINATURA", "DT_ULTIMO_EVENTO",
         "DT_STATUS_ATUAL", "DT_MOTIVO", "DT_REFIN", "DT_EFETIVACAO_REFIN", "DT_EFETIVACAO_PAGA"]
FLAGS = ["TEVE_ACEITE", "SALDO_RETORNOU", "SALDO_QUITADO", "ASSINADO", "QTD_PEDIDOS_CIP"]
VALORES = ["VLRAF", "saldodevedor", "basecomissao", "vlrprestacao", "VLRAF_REFIN"]
# Colunas da dCorretor que as telas usam (as da fato com o mesmo nome são descartadas,
# porque no modelo a hierarquia vem da dimensão).
COLS_COR = ["CORRETOR_NOME", "UF_CORRETOR", "CLASSIFICACAO_CADASTRO", "CALL_CENTER", "Franquia",
            "QUARTEIRIZADO", "CoordenadorLojas", "COORDENADOR_NOME", "supervisorloja", "SUPERVISOR_NOME",
            "GERENTE", "GERENTE_NOME", "DT_CADASTRO_LOJA", "REGIONAL", "CANAL", "GESTOR", "COORDENADOR"]


# ------------------------------------------------------------------ leitura
def _ler_sql(nome: str) -> pd.DataFrame:
    import pyodbc  # só existe na máquina que lê o banco
    texto = (PASTA_SQL / f"{nome}.sql").read_text(encoding="utf-8")
    with pyodbc.connect(C.CONEXAO_ODBC, readonly=True, timeout=30) as cx:
        cur = cx.cursor()
        cur.execute(texto)
        colunas = [c[0] for c in cur.description]
        linhas = cur.fetchall()
    return pd.DataFrame.from_records(linhas, columns=colunas)


def _ler_teste(nome: str) -> pd.DataFrame:
    return pd.read_parquet(PASTA_TESTE / f"{nome}.parquet")


def _ler(nome: str) -> pd.DataFrame:
    return _ler_teste(nome) if C.MODO_TESTE else _ler_sql(nome)


# ------------------------------------------------------------------ transformação
def _tipos(df: pd.DataFrame) -> pd.DataFrame:
    for c in DATAS:
        if c in df:
            df[c] = pd.to_datetime(df[c], errors="coerce")
    for c in FLAGS:
        if c in df:
            df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0).astype(int)
    for c in VALORES:
        if c in df:
            df[c] = pd.to_numeric(df[c], errors="coerce").astype(float)
    for c in ["TIPO_OPERACAO", "TIPOANALISE", "CORRETOR", "BANCO_PORTADO", "idAgrupador", "TIPO_AF_PAGA",
              "CONTIDO_NO_REFIN"]:
        if c in df:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def _corretor(cor: pd.DataFrame) -> pd.DataFrame:
    cor = cor.copy()
    cor["CORRETOR"] = pd.to_numeric(cor["CORRETOR"], errors="coerce")
    cor = cor.drop_duplicates("CORRETOR")
    for c in ["CALL_CENTER", "Franquia", "QUARTEIRIZADO"]:
        cor[c] = cor[c].astype("string").str.strip()
    cor["DT_CADASTRO_LOJA"] = pd.to_datetime(cor["DT_CADASTRO_LOJA"], errors="coerce")
    cor["REGIONAL"] = R.regional(cor)
    cor["CANAL"] = R.canal(cor)
    cor["GESTOR"] = R.gestor(cor)
    cor["COORDENADOR"] = cor["COORDENADOR_NOME"].fillna("SEM COORDENADOR")
    cor["REDE"] = cor["REGIONAL"].notna() & cor["REGIONAL"].ne(C.OUTRAS)
    return cor


def _bancos(nomes: pd.DataFrame, codigos: pd.Series) -> dict:
    nomes = nomes.copy()
    nomes["BANCO_PORTADO"] = pd.to_numeric(nomes["BANCO_PORTADO"], errors="coerce")
    de_para = dict(zip(nomes["BANCO_PORTADO"], nomes["BANCO_NOME"]))
    out = {}
    for cod in codigos.dropna().unique():
        cod = int(cod)
        if cod == 999:
            out[cod] = "Não identificado"
        elif cod in de_para and pd.notna(de_para[cod]):
            out[cod] = str(de_para[cod]).strip()
        else:
            out[cod] = f"Não cadastrado ({cod})"
    return out


def _fato(df: pd.DataFrame, cor: pd.DataFrame, multipla: bool, hoje: date) -> pd.DataFrame:
    df = _tipos(df.copy())
    # Banco: nulo (e 0, na múltipla) vira 999 antes de unificar o PARATI 908 no 326.
    b = df["BANCO_PORTADO"].fillna(999)
    if multipla:
        b = b.replace(0, 999)
    df["BANCO_PORTADO"] = b.replace(908, 326).astype(int)

    df["DATA_CAD"] = df["DATA_CADASTRO"].dt.normalize()
    df["DATA_ASSINATURA"] = df["DT_ASSINATURA"].dt.normalize()

    df["MOTIVO"] = R.motivo(df["OBS_MOTIVO"], multipla)
    df["ORIGEM_PERDA"] = R.origem_perda(df["MOTIVO"])
    df["MOTIVO_ENCERRADO"] = np.where(df["MOTIVO"].isin(R.MOTIVOS_EM_ANDAMENTO), "Em andamento", "Encerrado")
    df["IDADE_PEDIDO"] = R.dias_uteis(df["DT_PRIMEIRO_PEDIDO_CIP"].dt.normalize() + pd.Timedelta(days=1), hoje)
    df["FAIXA_IDADE"], df["ORDEM_FAIXA"] = R.faixa_idade(df["IDADE_PEDIDO"])
    df["IDADE_CADASTRO"] = (pd.Timestamp(hoje) - df["DATA_CAD"]).dt.days
    df["ORDEM_CADASTRO"] = R.faixa_cadastro(df["IDADE_CADASTRO"])
    pago = (df["SALDO_RETORNOU"] == 1) & df["DT_SALDO_QUITADO"].notna()
    df["DIAS_ATE_PAGAMENTO"] = np.where(
        pago, (df["DT_SALDO_QUITADO"].dt.normalize() - df["DT_RETORNO_SALDO"].dt.normalize()).dt.days, np.nan)

    if multipla:
        df["MOTIVO_PRE_CIP"] = R.motivo_pre_cip(df["OBS_MOTIVO"], df["TIPOANALISE"])
        p17 = df["TIPO_OPERACAO"] == 17
        por_grupo = df[p17].groupby("idAgrupador").size()
        df["CONTRATOS_PORT_GRUPO"] = df["idAgrupador"].map(por_grupo)
        df["CONTRATOS_TAMANHO"] = df["CONTRATOS_PORT_GRUPO"].fillna(1).clip(upper=5).astype(int)
        dped, dpaga = df["DT_PRIMEIRO_PEDIDO_CIP"], df["DT_EFETIVACAO_PAGA"]
        df["NO_PRAZO_NA_EFETIVACAO"] = (
            dped.notna() & dpaga.notna() & (df["SALDO_RETORNOU"] == 0)
            & ((dpaga.dt.normalize() - dped.dt.normalize()).dt.days <= 6)).astype(int)
        no_prazo = df[p17].groupby("idAgrupador")["NO_PRAZO_NA_EFETIVACAO"].sum()
        df["PORTS_NO_PRAZO_GRUPO"] = df["idAgrupador"].map(no_prazo).fillna(0)

    # Hierarquia pela dCorretor (corretor inativo fica com a hierarquia vazia, como no modelo).
    df = df.drop(columns=[c for c in COLS_COR if c in df.columns])
    df = df.merge(cor[["CORRETOR"] + COLS_COR + ["REDE"]], on="CORRETOR", how="left")
    df["REDE"] = df["REDE"].fillna(False).astype(bool)
    return df


@st.cache_data(ttl=C.MINUTOS_CACHE * 60, show_spinner="Lendo a base de portabilidade no FAC-DB53…")
def _carregar_banco() -> dict:
    return montar()


# ------------------------------------------------------------------ nuvem (07/12/2026)
PASTA_NUVEM = PASTA / "dados_nuvem"


@st.cache_resource(show_spinner="Abrindo a base de portabilidade…", max_entries=1)
def _carregar_nuvem(versao: str) -> dict:
    """versao = conteúdo do meta.json: muda a cada retrato novo e invalida o cache.
    cache_resource (07/12/2026): uma única base na memória, sem cópia a cada chamada (cache_data copiava
    a base inteira em cada CX.base() e derrubava o app no limite de memória do Streamlit Cloud).
    As telas só leem a base; nenhuma altera os frames no lugar."""
    import json
    meta = json.loads(versao)
    out = {n: pd.read_parquet(PASTA_NUVEM / f"{n}.parquet") for n in ("mult", "comum", "cor")}
    out["hoje"] = date.fromisoformat(meta["hoje"])
    out["carregado_em"] = datetime.fromisoformat(meta["carregado_em"])
    return out


def carregar() -> dict:
    if C.NUVEM:
        return _carregar_nuvem((PASTA_NUVEM / "meta.json").read_text(encoding="utf-8"))
    return _carregar_banco()


carregar.clear = _carregar_banco.clear   # botão "Reler o banco agora" (só na rede interna)


def montar() -> dict:
    hoje = date.today()
    cor = _corretor(_ler("corretor"))
    mult_bruta, comum_bruta = _ler("base_port_mult"), _ler("port_comum")
    mult = _fato(mult_bruta, cor, True, hoje)
    comum = _fato(comum_bruta, cor, False, hoje)
    bancos = _bancos(_ler("banco"), pd.concat([mult["BANCO_PORTADO"], comum["BANCO_PORTADO"]]))
    mult["BANCO_NOME"] = mult["BANCO_PORTADO"].map(bancos)
    comum["BANCO_NOME"] = comum["BANCO_PORTADO"].map(bancos)
    return {"mult": mult, "comum": comum, "cor": cor, "hoje": hoje, "carregado_em": datetime.now()}
