"""views/inicio.py: porta de entrada (mesmo papel da tela INÍCIO dos dois relatórios)."""

import streamlit as st

import config as C
import contexto as CX
import ui


def inicio():
    b = CX.base()
    ui.faixa("Portabilidade · Monitoria e Desempenho", *CX.periodo())
    st.markdown("Escolha a tela no menu do topo. "
                "As duas visões seguem as mesmas regras e o mesmo período selecionado.")
    c1, c2 = st.columns(2)
    c1.markdown(f'<div class="card" style="border-left:6px solid {C.AZUL}"><div class="v">PORTABILIDADE MÚLTIPLA</div>'
                '<div class="s">Com agrupador. Cada linha é um contrato portado.</div></div>', unsafe_allow_html=True)
    c2.markdown(f'<div class="card" style="border-left:6px solid {C.LARANJA}"><div class="v">PORTABILIDADE COMUM</div>'
                '<div class="s">Sem agrupador. Cada linha é uma proposta inteira.</div></div>', unsafe_allow_html=True)
    ui.rodape("Visão Produto: competência pela data de cadastro. Visão Rede: digitado e carteira pela data de "
              "cadastro; assinado, enviado à CIP, retornado e efetivado pela data de assinatura. "
              "Efetivado quando o saldo devedor foi quitado.")
    if C.NUVEM:
        st.caption(f"Retrato do FAC-DB53 de {b['carregado_em']:%d/%m/%Y} às {b['carregado_em']:%H:%M}. "
                   "Ele é atualizado na máquina interna algumas vezes por dia.")
    else:
        st.caption(f"Base lida do FAC-DB53 às {b['carregado_em']:%H:%M} de {b['carregado_em']:%d/%m/%Y}. "
                   f"Ela é relida a cada {C.MINUTOS_CACHE // 60} horas.")
