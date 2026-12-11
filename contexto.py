"""
contexto.py
===========
O que toda tela precisa: a base carregada e o período escolhido.
Sem login (decisão de 30/11): quem está na rede interna e tem o link vê todas as telas.
"""

from datetime import date

import pandas as pd
import streamlit as st

import dados
import metricas as MT


def base() -> dict:
    return dados.carregar()


def periodo() -> tuple[date, date]:
    return st.session_state["periodo"]


def frames(produto: str, so_rede: bool) -> dict:
    """Recortes (cad, ass, tudo) do produto ('mult' ou 'comum')."""
    b = base()
    df = b[produto]
    ini, fim = periodo()
    return MT.recortes(df, ini, fim, so_rede)


def carteira() -> pd.DataFrame:
    return base()["cor"]
