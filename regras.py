"""
regras.py
=========
Colunas calculadas do modelo (Parte 5 da retomada), reescritas em Python.
A ordem das linhas das classificações importa: a primeira regra que bater vence,
igual ao SWITCH ( TRUE () ) do DAX.
"""

from datetime import date

import numpy as np
import pandas as pd

import config as C

# ------------------------------------------------------------------ MOTIVO (5.2 e 5.3)
_MOTIVO_INICIO = [
    ("DECURSO DE PRAZO", "Decurso de prazo"),
    ("SALDO NÃO RETORNADO DENTRO DO PRAZO", "Decurso de prazo"),
    ("RETEN", "Retenção do credor"),
    ("NÃO COBRE", "Não cobre SD tabela"),
    ("NAO COBRE", "Não cobre SD tabela"),
    ("LÍQUIDO MENOR", "Líquido menor que o permitido"),
    ("DIFERENTE AO PROMETIDO", "Líquido diferente do prometido"),
    ("MARGEM", "Margem excedida"),
    ("BLOQUEA", "Benefício bloqueado"),
    # 03/12/2026: fluxo de anuência da Dataprev (status 284/285, desde 17/11 e 26/11)
    ("FLUXO DE ANUÊNCIA", "Aguardando anuência do cliente"),
    ("RETORNO DO SALDO DEVEDOR", "Aguardando anuência do cliente"),
    ("ACEITA PELA CTC", "Aguardando retorno CIP"),
    ("SOLICITACAO ENVIADA", "Aguardando retorno CIP"),
    ("ENVIO LIBERADO", "Aguardando retorno CIP"),
    ("DESAVERBADO POR REFIN", "Desaverbado por refin"),
    ("SUCESSO", "Inclusão com sucesso"),
    ("PORTABILIDADE EM ANDAMENTO", "Já tem portabilidade em andamento"),
    ("PORTABILIDADE JÁ FINALIZADA", "Portabilidade já finalizada"),
    ("CONTRATO NÃO ENCONTRADO", "Contrato não encontrado"),
    ("CONDIÇÕES DIVERGENTES", "Condições divergentes do contrato"),
    ("JÁ LIQUIDADO", "Contrato já liquidado"),
    ("CEDIDO SEM COOBRIGAÇÃO", "Contrato cedido sem coobrigação"),
    ("DATA DEVE SER MAIOR", "Erro de data no envio"),
    ("CPF NÃO É DO CONTRATO", "CPF divergente"),
    ("NÃO SOLICITOU A PORTABILIDADE", "Cliente não solicitou"),
    ("AÇÃO JUDICIAL", "Cliente com ação judicial"),
    ("INADIMPLENTE", "Contrato inadimplente"),
    ("NÃO ADERIU", "Banco não participa do fluxo"),
    ("NÃO PARTICIPANTE", "Banco não participa do fluxo"),
]
_MOTIVO_GRUPO = [  # só na múltipla
    ("PROPOSTAS DO GRUPO", "Outra proposta do grupo andou"),
    ("REFIN", "Refin do grupo andou"),
]
_MOTIVO_FIM = [
    ("REPROVA", "Reprovação de saldo"),
    ("RECUSADA PELA CTC", "Recusada pela CTC, sem motivo"),
    ("APROVAÇÃO DE PROPOSTA", "Em análise interna"),
]
REGRAS_MOTIVO_MULT = _MOTIVO_INICIO + _MOTIVO_GRUPO + _MOTIVO_FIM
REGRAS_MOTIVO_COMUM = _MOTIVO_INICIO + _MOTIVO_FIM

ORIGEM = {
    "Interno, tem ação": {
        "Decurso de prazo", "Desaverbado por refin", "Já tem portabilidade em andamento",
        "Contrato não encontrado", "Condições divergentes do contrato", "Erro de data no envio",
        "CPF divergente", "Outra proposta do grupo andou", "Refin do grupo andou"},
    "Externo ao negócio": {
        "Retenção do credor", "Margem excedida", "Benefício bloqueado",
        "Recusada pela CTC, sem motivo", "Contrato já liquidado", "Portabilidade já finalizada",
        "Contrato cedido sem coobrigação", "Banco não participa do fluxo",
        "Cliente não solicitou", "Cliente com ação judicial", "Contrato inadimplente"},
    "Tabela e produto": {
        "Não cobre SD tabela", "Líquido menor que o permitido",
        "Líquido diferente do prometido", "Reprovação de saldo"},
    "Em andamento": {"Aguardando retorno CIP", "Em análise interna", "Inclusão com sucesso",
                     "Aguardando anuência do cliente"},
}
MOTIVOS_EM_ANDAMENTO = {"Outros", "Inclusão com sucesso", "Aguardando retorno CIP", "Aguardando anuência do cliente"}

# ------------------------------------------------------------------ MOTIVO_PRE_CIP (5.2)
REGRAS_PRE_CIP = [
    ("CANCELADA ATRAVÉS DA WEB", "Cancelamento manual na WEB"),
    ("REGRA DO ROTEIRO", "Fora do roteiro"), ("FORA DO RO", "Fora do roteiro"),
    ("FORA DO R.O", "Fora do roteiro"),
    ("MARGEM", "Margem"), ("COMPROMETIMENTO DE MARGEM", "Margem"),
    ("REDIGITAR", "Digitação ou formalização"), ("DIGITAR", "Digitação ou formalização"),
    ("DIGITADA", "Digitação ou formalização"), ("SIMULADOR NÃO GEROU", "Digitação ou formalização"),
    ("NÃO GEROU", "Digitação ou formalização"), ("FORMALIZ", "Digitação ou formalização"),
    ("JÁ ESTÁ SENDO PORTADO", "Contrato já em portabilidade"),
    ("PORTABILIDADE EM ANDAMENTO", "Contrato já em portabilidade"),
    ("JÁ FINALIZADA", "Contrato já em portabilidade"),
    ("RETENÇÃO RECEBIDA", "Retenção do credor"), ("RETIDA", "Retenção do credor"),
    ("CTC", "Recusa da CTC"),
    ("POLITICA INTERNA", "Política interna"), ("POLÍTICA INTERNA", "Política interna"),
    ("POLÍTICA DE CRÉDITO", "Política interna"), ("REPROVADA POR POLÍTICA", "Política interna"),
    ("ASSINATURA DIGITAL", "Decurso interno"), ("PENDENTE A MAIS DE 30 DIAS", "Decurso interno"),
    ("SEM ATUAÇÃO", "Decurso interno"), ("PRAZO EXPIRADO", "Decurso interno"),
    ("PRAZO EXCEDIDO", "Decurso interno"),
    ("IDADE INFERIOR", "Cliente fora da regra"), ("INFERIOR A 55 ANOS", "Cliente fora da regra"),
    ("EXTINÇÃO DE COTA", "Cliente fora da regra"), ("EXTINCAO_COTA", "Cliente fora da regra"),
    ("DATA DE NASCIMENTO", "Cliente fora da regra"), ("DATA_NASCIMENTO", "Cliente fora da regra"),
    ("BENEFÍCIO", "Cliente fora da regra"), ("BENEFICIO", "Cliente fora da regra"),
    ("ALFABETIZADO", "Cliente fora da regra"), ("PROCURADOR", "Cliente fora da regra"),
    ("POSSUI RL", "Cliente fora da regra"),
    ("SOLICITOU O CANCEL", "Cliente desistiu"), ("PEDIDO DA CLIENTE", "Cliente desistiu"),
    ("PEDIDO DO CLIENTE", "Cliente desistiu"),
    ("VIDEO CHAMADA", "Cliente não fez a vídeo chamada"),
    ("VÍDEO CHAMADA", "Cliente não fez a vídeo chamada"),
    ("CHAMADA DE VIDEO", "Cliente não fez a vídeo chamada"),
    ("CHAMADA DE VÍDEO", "Cliente não fez a vídeo chamada"),
    ("VÍDEO DE CONFIRMAÇÃO", "Cliente não fez a vídeo chamada"),
    ("NÃO ASSINA", "Cliente não assinou"),
    ("DEMAIS PROPOSTAS DO GRUPO", "Reprovada junto com o grupo"),
    ("LÍQUIDO MENOR", "Líquido menor que o permitido"),
    ("REPROVAÇÃO DE PROPOSTA", "Reprovação manual"),
    ("UPAG NÃO ATENDIDA", "UPAG não atendida"),
    ("NÃO FAZ PARTE DO GRUPO", "Banco fora do grupo"),
    ("PORTANDO CONTRATO", "Regra do banco portado"),
    ("CANCELAMENTO VINCULADO AO AF", "Cancelado junto com outra AF"),
    ("REFIN CANCELADO", "Refin cancelado"),
    ("SOLICITAÇÃO Nº", "Sem motivo registrado"), ("SOLICITACAO Nº", "Sem motivo registrado"),
    ("Nº 6", "Sem motivo registrado"),
]


def _classifica(texto, regras, padrao):
    if texto is None or (isinstance(texto, float) and np.isnan(texto)):
        texto = ""
    t = str(texto).upper()
    for chave, rotulo in regras:
        if chave in t:
            return rotulo
    return padrao


def motivo(serie: pd.Series, multipla: bool) -> pd.Series:
    regras = REGRAS_MOTIVO_MULT if multipla else REGRAS_MOTIVO_COMUM
    unicos = {v: _classifica(v, regras, "Outros") for v in serie.dropna().unique()}
    return serie.map(unicos).fillna("Outros")


def origem_perda(m: pd.Series) -> pd.Series:
    mapa = {mot: org for org, motivos in ORIGEM.items() for mot in motivos}
    return m.map(mapa).fillna("Não classificado")


def motivo_pre_cip(obs: pd.Series, tipoanalise: pd.Series) -> pd.Series:
    unicos = {v: _classifica(v, REGRAS_PRE_CIP, "Não classificado") for v in obs.dropna().unique()}
    r = obs.map(unicos)
    vazio = obs.isna() | (obs.astype(str).str.len() == 0)
    r = r.where(~(tipoanalise == 29), "Política interna")
    r = r.where(~vazio, "Sem registro")
    return r.fillna("Sem registro")


# ------------------------------------------------------------------ dias úteis
_FERIADOS = np.array(C.FERIADOS, dtype="datetime64[D]")


def dias_uteis(inicio: pd.Series, fim: date) -> pd.Series:
    """NETWORKDAYS ( inicio, fim, 1, dFeriados ): conta os dois extremos; negativo se inicio > fim."""
    ok = inicio.notna()
    res = pd.Series(np.nan, index=inicio.index)
    if not ok.any():
        return res
    ini = inicio[ok].values.astype("datetime64[D]")
    f = np.datetime64(fim, "D")
    frente = ini <= f
    n = np.empty(len(ini))
    n[frente] = np.busday_count(ini[frente], f + 1, holidays=_FERIADOS)
    n[~frente] = -np.busday_count(np.full((~frente).sum(), f), ini[~frente] + 1, holidays=_FERIADOS)
    res[ok] = n
    return res


def faixa_idade(idade: pd.Series) -> tuple[pd.Series, pd.Series]:
    faixa = pd.Series(None, index=idade.index, dtype="object")
    ordem = pd.Series(np.nan, index=idade.index)
    tem = idade.notna()
    regras = [(idade <= 1, "Até 1 dia útil", 1), (idade <= 3, "2 a 3 dias úteis", 2),
              (idade == 4, "4 dias úteis", 3), (idade == 5, "5 dias, último do prazo", 4)]
    resto = tem.copy()
    for cond, rot, o in regras:
        c = resto & cond
        faixa[c], ordem[c] = rot, o
        resto &= ~c
    faixa[resto], ordem[resto] = "6 dias ou mais, fora do prazo", 5
    return faixa, ordem


FAIXAS_CADASTRO = ["0 a 3 dias", "4 a 7 dias", "8 a 14 dias", "15 dias ou mais"]


def faixa_cadastro(idade: pd.Series) -> pd.Series:
    ordem = np.select([idade <= 3, idade <= 7, idade <= 14], [1, 2, 3], 4)
    return pd.Series(ordem, index=idade.index)


# ------------------------------------------------------------------ dCorretor (5.1)
def regional(df: pd.DataFrame) -> pd.Series:
    sup = pd.to_numeric(df["supervisorloja"], errors="coerce")
    r = pd.Series(None, index=df.index, dtype="object")
    na_lista = sup.isin(list(C.REGIONAIS))
    r[na_lista] = df.loc[na_lista, "SUPERVISOR_NOME"]
    outras = ~na_lista & (pd.to_numeric(df["CLASSIFICACAO_CADASTRO"], errors="coerce") == 2)
    r[outras] = C.OUTRAS
    return r


def canal(df: pd.DataFrame) -> pd.Series:
    cls = pd.to_numeric(df["CLASSIFICACAO_CADASTRO"], errors="coerce")
    return pd.Series(np.select(
        [(df[c].astype(object) == "S").to_numpy(bool) for c in ("CALL_CENTER", "Franquia", "QUARTEIRIZADO")]
        + [cls.eq(2).to_numpy(bool)],
        ["CALL CENTER", "FRANQUIA", "QUARTEIRIZADO", "REDE PRÓPRIA"], "COMERCIAL"), index=df.index)


def gestor(df: pd.DataFrame) -> pd.Series:
    coord = df["COORDENADOR_NOME"].fillna("SEM COORDENADOR")
    ger = df["GERENTE_NOME"].fillna("SEM GERENTE")
    return coord.where(df["CANAL"].isin(["REDE PRÓPRIA", "FRANQUIA"]), ger)
