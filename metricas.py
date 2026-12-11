"""
metricas.py
===========
As medidas do modelo (Parte 6 da retomada) reescritas sobre pandas.

Como o Power BI filtra:
  * período pela data de cadastro (relacionamento ativo) -> recorte "cad";
  * período pela data de assinatura (USERELATIONSHIP, medidas "assinatura") -> recorte "ass";
  * sem período (Risco Aberto, Lojas na carteira) -> recorte "tudo".

Cada medida é (recorte, filtro de linha, agregação). A função `calcular` devolve um total
(sem chaves) ou uma tabela agrupada pelas chaves, como uma matriz do Power BI.
"""

from dataclasses import dataclass
from datetime import date
from typing import Callable

import numpy as np
import pandas as pd

import config as C


# ------------------------------------------------------------------ recortes
def recortes(df: pd.DataFrame, ini: date, fim: date, so_rede: bool) -> dict:
    base = df[df["REDE"]] if so_rede else df
    i, f = pd.Timestamp(ini), pd.Timestamp(fim)
    return {
        "tudo": base,
        "cad": base[(base["DATA_CAD"] >= i) & (base["DATA_CAD"] <= f)],
        "ass": base[(base["DATA_ASSINATURA"] >= i) & (base["DATA_ASSINATURA"] <= f)],
    }


@dataclass
class M:
    recorte: str                      # "cad", "ass" ou "tudo"
    filtro: Callable | None           # df -> máscara booleana
    agg: str = "n"                    # "n", "soma:COL", "distintos:COL", "media:COL", "max:COL"


def _agrega(sub: pd.DataFrame, agg: str, chaves):
    tipo, _, col = agg.partition(":")
    if chaves:
        g = sub.groupby(chaves, dropna=False)
        if tipo == "n":
            return g.size()
        if tipo == "soma":
            return g[col].sum()
        if tipo == "distintos":
            return g[col].nunique()
        if tipo == "media":
            return g[col].mean()
        if tipo == "max":
            return g[col].max()
    if tipo == "n":
        return len(sub)
    if tipo == "soma":
        return float(sub[col].sum())
    if tipo == "distintos":
        return int(sub[col].nunique())
    if tipo == "media":
        return float(sub[col].mean()) if len(sub) else np.nan
    if tipo == "max":
        return float(sub[col].max()) if len(sub) else np.nan
    raise ValueError(agg)


def calcular(frames: dict, medidas: dict, chaves: list | None = None):
    """Total (dict) ou tabela (DataFrame indexado pelas chaves)."""
    res = {}
    for nome, m in medidas.items():
        f = frames[m.recorte]
        sub = f[m.filtro(f)] if m.filtro is not None else f
        res[nome] = _agrega(sub, m.agg, chaves)
    if not chaves:
        return res
    return pd.DataFrame(res)


def div(a, b):
    """DIVIDE do DAX: vazio quando o divisor é zero ou vazio."""
    if isinstance(a, pd.Series) or isinstance(b, pd.Series):
        b = b.replace(0, np.nan) if isinstance(b, pd.Series) else (np.nan if not b else b)
        return a / b
    return a / b if b else np.nan


# ------------------------------------------------------------------ filtros de linha
def p17(d):
    return d["TIPO_OPERACAO"] == 17


def r18(d):
    return d["TIPO_OPERACAO"] == 18


def tudo(d):
    return pd.Series(True, index=d.index)


def intenc(d):
    return d["QTD_PEDIDOS_CIP"] >= 1


def e(*fs):
    def f(d):
        m = pd.Series(True, index=d.index)
        for x in fs:
            m &= x(d)
        return m
    return f


def ret(d):
    return d["SALDO_RETORNOU"] == 1


def quit_(d):
    return d["SALDO_QUITADO"] == 1


def assin(d):
    return d["ASSINADO"] == 1


def vivas(d):
    return intenc(d) & (d["SALDO_RETORNOU"] == 0) & ~d["TIPOANALISE"].isin(C.FORA_DAS_VIVAS)


def cancelado_status(d):
    return d["STATUS_NOME"].fillna("").str.upper().str.contains("CANCELADO", regex=False)


# ------------------------------------------------------------------ funil
def funil(produto: str, recorte: str = "cad") -> dict:
    """Medidas do funil. produto 'mult' trava o tipo 17; 'comum' já vem só com 17."""
    base = p17 if produto == "mult" else tudo
    r = recorte
    return {
        "Cadastradas": M("cad", base),
        "Valor cadastrado": M("cad", base, "soma:basecomissao"),
        "Assinadas": M(r, e(base, assin)),
        "Valor assinado": M(r, e(base, assin), "soma:basecomissao"),
        "Intencionado": M(r, e(base, intenc)),
        "Valor intencionado": M(r, e(base, intenc), "soma:basecomissao"),
        "Retornado": M(r, e(base, intenc, ret)),
        "Valor retornado": M(r, e(base, intenc, ret), "soma:basecomissao"),
        "Efetivado": M(r, e(base, intenc, quit_)),
        "Valor efetivado": M(r, e(base, intenc, quit_), "soma:basecomissao"),
        "Intenções vivas": M(r, e(base, vivas)),
        "Valor em risco": M(r, e(base, vivas), "soma:basecomissao"),
        "Pedidos CIP": M(r, e(base, intenc), "soma:QTD_PEDIDOS_CIP"),
    }


def derivadas(t):
    """Taxas e diferenças (aceita dict de totais ou DataFrame)."""
    g = t.__getitem__
    t["Sem pedido CIP"] = g("Cadastradas") - g("Intencionado")
    t["Taxa de assinatura"] = div(g("Assinadas"), g("Cadastradas"))
    t["Taxa de chegada à CIP"] = div(g("Intencionado"), g("Cadastradas"))
    t["Taxa de envio à CIP"] = div(g("Intencionado"), g("Assinadas"))
    t["Taxa de retorno"] = div(g("Retornado"), g("Intencionado"))
    t["Taxa de efetivação"] = div(g("Efetivado"), g("Intencionado"))
    t["Efetivação sobre retornado"] = div(g("Efetivado"), g("Retornado"))
    t["Perdidos no motivo"] = g("Intencionado") - g("Efetivado")
    t["Valor perdido no motivo"] = g("Valor intencionado") - g("Valor efetivado")
    t["Custo CIP"] = g("Pedidos CIP") * C.TARIFA_CIP
    t["Custo por efetivado"] = div(g("Custo CIP"), g("Efetivado"))
    return t


# ------------------------------------------------------------------ carteira (rede)
def lojas_na_carteira(cor: pd.DataFrame, fim: date, hoje: date, chaves: list | None):
    fim_periodo = min(fim, hoje)
    corte = pd.Timestamp(fim_periodo) - pd.DateOffset(months=3)
    sub = cor[cor["REDE"] & cor["CLASSIFICACAO_CADASTRO"].isin([2, 3])
              & (cor["DT_CADASTRO_LOJA"] <= corte)]
    if not chaves:
        return int(sub["CORRETOR"].nunique())
    return sub.groupby(chaves, dropna=False)["CORRETOR"].nunique()


# ------------------------------------------------------------------ tabela com total
def com_total(tab: pd.DataFrame, total: dict, rotulo: str = "Total") -> pd.DataFrame:
    tab = tab.reset_index()
    linha = {c: total.get(c, "") for c in tab.columns}
    primeira = tab.columns[0]
    for c in tab.columns:
        if tab[c].dtype == object and c not in total:
            linha[c] = ""
    linha[primeira] = rotulo
    return pd.concat([tab, pd.DataFrame([linha])], ignore_index=True)


def ranking(valores: pd.Series) -> pd.Series:
    """RANKX ( ..., DESC ) com empates pulando posição."""
    return valores.rank(ascending=False, method="min")
