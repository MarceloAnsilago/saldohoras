from datetime import date, timedelta
from html import escape

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from fichas_inativas import mostrar_fichas_inativas


MESES = [
    "Janeiro",
    "Fevereiro",
    "Marco",
    "Abril",
    "Maio",
    "Junho",
    "Julho",
    "Agosto",
    "Setembro",
    "Outubro",
    "Novembro",
    "Dezembro",
]
SERVIDORES = [
    "Selecione",
    "BIGAIL TUPARI",
    "BRENNER GABRIEL DIAS CRISPIN",
    "CISLEY MUNIS SILVA",
    "ENEDINE DIAS",
    "Geovana Dos Santos Silva",
    "INGRID GRISOLIA CYPRIANO MENEGATT",
    "JESSICA CRISPIM CANTELLI",
    "JULIANA BROZEGUINI CARNEIRO",
    "MARCELO ANTONIO ANSILAGO",
    "MARIA LUCIA FERREIRA SANTANA DA CRUZ",
    "REGINALDO MARCELO DA SILVA",
    "ROBSON TEOFILO VARGAS",
    "THIAGO DE OLIVEIRA ALVES",
]
EQUIPES = ["Equipe 1", "Equipe 2"]
COLUNAS_TABELA = ["Servidor", "Saldo ultimo mes", "Saldo de horas", "Expiram esse mes"]


def aplicar_mascara_hhmm(chave: str) -> None:
    valor = st.session_state.get(chave, "")
    digitos = "".join(caractere for caractere in valor if caractere.isdigit())

    if len(digitos) >= 3:
        digitos = digitos[-5:]
        horas = digitos[:-2].zfill(2)
        minutos = digitos[-2:]
        st.session_state[chave] = f"{horas}:{minutos}"
    elif len(digitos) == 0:
        st.session_state[chave] = ""
    else:
        st.session_state[chave] = digitos


def eh_hhmm_valido(valor: str) -> bool:
    if ":" not in valor:
        return False

    horas, minutos = valor.split(":")
    return (
        2 <= len(horas) <= 3
        and len(minutos) == 2
        and horas.isdigit()
        and minutos.isdigit()
        and int(minutos) <= 59
    )


def horas_para_minutos(valor: str) -> int:
    horas, minutos = valor.split(":")
    return int(horas) * 60 + int(minutos)


def tem_saldo_para_folga(*valores: str) -> bool:
    return any(
        eh_hhmm_valido(valor) and horas_para_minutos(valor) >= 6 * 60
        for valor in valores
    )


def legenda_folga_sem_ponto(registro: dict[str, str]) -> str:
    if tem_saldo_para_folga(registro["Saldo ultimo mes"]):
        return "Hab. folga sem ponto"
    return ""


def montar_registro() -> dict[str, str]:
    return {
        "Servidor": st.session_state["servidor"],
        "Saldo ultimo mes": st.session_state["saldo_ultimo_mes"],
        "Saldo de horas": st.session_state["saldo_horas"],
        "Expiram esse mes": st.session_state["expiram_mes"],
    }


def adicionar_registro() -> None:
    servidor = st.session_state["servidor"]
    saldo_ultimo_mes = st.session_state["saldo_ultimo_mes"]
    saldo_horas = st.session_state["saldo_horas"]
    expiram_mes = st.session_state["expiram_mes"]

    if servidor == "Selecione":
        st.session_state["mensagem_erro"] = "Selecione o nome do servidor."
        return

    if not eh_hhmm_valido(saldo_ultimo_mes):
        st.session_state["mensagem_erro"] = "Preencha o saldo ultimo mes no formato HH:MM ou HHH:MM."
        return

    if not eh_hhmm_valido(saldo_horas):
        st.session_state["mensagem_erro"] = "Preencha o saldo de horas no formato HH:MM ou HHH:MM."
        return

    if not eh_hhmm_valido(expiram_mes):
        st.session_state["mensagem_erro"] = "Preencha as horas que expiram no formato HH:MM ou HHH:MM."
        return

    st.session_state["registros"].append(montar_registro())
    st.session_state["mensagem_erro"] = ""
    st.session_state["mensagem_sucesso"] = "Registro adicionado."


def remover_registro(indice: int) -> None:
    if 0 <= indice < len(st.session_state["registros"]):
        st.session_state["registros"].pop(indice)
        st.session_state["mensagem_erro"] = ""
        st.session_state["mensagem_sucesso"] = "Registro removido."


def gerar_linhas_relatorio(registros: list[dict[str, str]]) -> str:
    if not registros:
        return """
            <tr>
                <td colspan="5" class="empty">Nenhum registro adicionado.</td>
            </tr>
        """

    linhas = []
    for registro in registros:
        linhas.append(
            f"""
            <tr>
                <td>{escape(registro["Servidor"])}</td>
                <td>{escape(registro["Saldo ultimo mes"])}</td>
                <td>{escape(registro["Saldo de horas"])}</td>
                <td>{escape(registro["Expiram esse mes"])}</td>
                <td>{escape(legenda_folga_sem_ponto(registro))}</td>
            </tr>
            """
        )
    return "\n".join(linhas)


def gerar_html_relatorio(registros: list[dict[str, str]]) -> str:
    linhas = gerar_linhas_relatorio(registros)
    mes = escape(st.session_state["mes"])
    return f"""
    <!doctype html>
    <html lang="pt-BR">
    <head>
        <meta charset="utf-8">
        <style>
            :root {{
                --border: #d1d5db;
                --line: #d8dde3;
                --header: #f5f6f8;
                --stripe: #f1f1f1;
                --text: #111827;
            }}

            * {{
                box-sizing: border-box;
            }}

            body {{
                margin: 0;
                padding: 0;
                background: #f1f3f5;
                color: var(--text);
                font-family: "Segoe UI", Arial, sans-serif;
            }}

            .actions {{
                margin: 12px 0 12px;
                padding: 0 2px;
            }}

            .print-button {{
                border: 1px solid #cbd5e1;
                border-radius: 6px;
                background: #ffffff;
                color: #111827;
                cursor: pointer;
                font-family: "Segoe UI", Arial, sans-serif;
                font-size: 14px;
                font-weight: 600;
                padding: 8px 14px;
            }}

            .sheet {{
                background: #f4f6f8;
                min-height: 790px;
                padding: 26px 0;
            }}

            .report-card {{
                width: 100%;
                background: #ffffff;
                border: 1px solid var(--border);
                border-radius: 6px;
                box-shadow: 0 2px 5px rgba(17, 24, 39, 0.16);
                overflow: hidden;
            }}

            .report-title {{
                align-items: center;
                border-bottom: 1px solid var(--border);
                display: flex;
                font-size: 20px;
                font-weight: 700;
                gap: 8px;
                line-height: 1.2;
                padding: 15px 24px;
            }}

            .table-icon {{
                border: 2px solid #1f2933;
                border-radius: 2px;
                display: inline-grid;
                grid-template-columns: repeat(3, 6px);
                grid-template-rows: repeat(3, 6px);
                height: 22px;
                overflow: hidden;
                width: 22px;
            }}

            .table-icon span {{
                border-bottom: 1px solid #1f2933;
                border-right: 1px solid #1f2933;
            }}

            .table-icon span:nth-child(3n) {{
                border-right: 0;
            }}

            .table-icon span:nth-last-child(-n+3) {{
                border-bottom: 0;
            }}

            .table-wrap {{
                padding: 24px;
            }}

            table {{
                border-collapse: collapse;
                font-size: 16px;
                width: 100%;
            }}

            th {{
                background: var(--header);
                border-bottom: 1px solid #c7cbd1;
                color: #000000;
                font-weight: 700;
                padding: 9px 6px;
                text-align: left;
            }}

            td {{
                border-bottom: 1px solid var(--line);
                color: #000000;
                font-weight: 400;
                padding: 8px 6px;
                text-align: left;
            }}

            tbody tr:nth-child(odd) td {{
                background: var(--stripe);
            }}

            .empty {{
                color: #4b5563;
                font-size: 16px;
                text-align: center;
            }}

            @media print {{
                body {{
                    background: #ffffff;
                    padding: 0;
                }}

                .actions {{
                    display: none;
                }}

                .sheet {{
                    background: #f4f6f8;
                    min-height: 100vh;
                    padding: 26px 24px;
                }}

                .report-card {{
                    box-shadow: 0 2px 5px rgba(17, 24, 39, 0.16);
                }}

                @page {{
                    margin: 12mm;
                    size: A4 landscape;
                    @top-center {{ content: ""; }}
                }}
            }}
        </style>
    </head>
    <body>
        <div class="actions">
            <button class="print-button" onclick="window.print()">Imprimir relatorio</button>
        </div>
        <main class="sheet">
            <section class="report-card">
                <header class="report-title">
                    <span class="table-icon" aria-hidden="true">
                        <span></span><span></span><span></span>
                        <span></span><span></span><span></span>
                        <span></span><span></span><span></span>
                    </span>
                    Tabela Banco de Horas - {mes}
                </header>
                <div class="table-wrap">
                    <table>
                        <thead>
                            <tr>
                                <th>Servidor</th>
                                <th>Saldo ultimo mes</th>
                                <th>Saldo de horas</th>
                                <th>Expiram esse mes</th>
                                <th>Legenda</th>
                            </tr>
                        </thead>
                        <tbody>
                            {linhas}
                        </tbody>
                    </table>
                </div>
            </section>
        </main>
    </body>
    </html>
    """


def listar_datas(inicio: date, fim: date) -> list[date]:
    quantidade_dias = (fim - inicio).days + 1
    return [inicio + timedelta(days=indice) for indice in range(quantidade_dias)]


def equipe_trabalha_no_periodo(equipe: str, periodo: int) -> bool:
    return (equipe == "Equipe 1" and periodo == 1) or (
        equipe == "Equipe 2" and periodo == 2
    )


def montar_dias_mapa_plantao(
    intervalos: tuple[tuple[date, date], tuple[date, date]],
) -> list[dict[str, str | bool]]:
    equipe = st.session_state["equipe_mapa_plantao"]
    dias_por_data = {}
    for periodo, (inicio, fim) in enumerate(intervalos, start=1):
        trabalha = equipe_trabalha_no_periodo(equipe, periodo)
        for dia in listar_datas(inicio, fim):
            dias_por_data[dia.isoformat()] = {
                "Periodo": periodo,
                "Trabalha": trabalha,
            }

    return [
        {"Data": data, **informacoes}
        for data, informacoes in sorted(dias_por_data.items())
    ]


def servidor_ja_adicionado_mapa_plantao(servidor: str) -> bool:
    return any(
        normalizar_mapa_plantao(mapa)["Servidor"] == servidor
        for mapa in st.session_state["mapas_plantao"]
    )


def adicionar_mapa_plantao(
    primeiro_periodo: tuple[date, date], segundo_periodo: tuple[date, date]
) -> None:
    servidor = st.session_state["servidor_mapa_plantao"]
    data_inicial_col1, data_final_col1 = primeiro_periodo
    data_inicial_col2, data_final_col2 = segundo_periodo

    if servidor == "Selecione":
        st.session_state["mensagem_erro_mapa_plantao"] = "Selecione o nome do servidor."
        return

    if servidor_ja_adicionado_mapa_plantao(servidor):
        st.session_state["mensagem_erro_mapa_plantao"] = (
            "Este servidor ja foi adicionado ao mapa de plantao."
        )
        return

    if data_final_col1 < data_inicial_col1 or data_final_col2 < data_inicial_col2:
        st.session_state["mensagem_erro_mapa_plantao"] = "A data final deve ser igual ou posterior a data inicial."
        return

    if data_inicial_col2 <= data_final_col1:
        st.session_state["mensagem_erro_mapa_plantao"] = (
            "O segundo periodo deve iniciar depois do primeiro periodo."
        )
        return

    st.session_state["mapas_plantao"].append(
        {
            "Equipe": st.session_state["equipe_mapa_plantao"],
            "Servidor": servidor,
            "Dias": montar_dias_mapa_plantao((primeiro_periodo, segundo_periodo)),
        }
    )
    st.session_state["mensagem_erro_mapa_plantao"] = ""
    st.session_state["mensagem_sucesso_mapa_plantao"] = "Mapa adicionado."


def selecionar_semana_plantao(periodo: int) -> tuple[date, date]:
    hoje = date.today()
    referencia = hoje + timedelta(weeks=periodo - 1)
    meses = [
        date(ano, mes, 1)
        for ano in range(hoje.year - 10, hoje.year + 11)
        for mes in range(1, 13)
    ]
    coluna_mes, coluna_semana = st.columns(2)
    mes = coluna_mes.selectbox(
        "Selecione o mês",
        meses,
        index=meses.index(referencia.replace(day=1)),
        format_func=lambda mes: f"{MESES[mes.month - 1]} / {mes.year}",
        key=f"mes_plantao_{periodo}",
    )
    primeira_segunda = mes - timedelta(days=mes.weekday())
    mes_seguinte = (mes + timedelta(days=31)).replace(day=1)
    semanas = [
        (segunda, segunda + timedelta(days=6))
        for segunda in (
            primeira_segunda + timedelta(weeks=indice) for indice in range(6)
        )
        if segunda < mes_seguinte
    ]
    semana_padrao = next(
        (indice for indice, (inicio, fim) in enumerate(semanas) if inicio <= referencia <= fim),
        0,
    )
    return coluna_semana.selectbox(
        "Selecione a semana",
        semanas,
        index=semana_padrao,
        format_func=lambda semana: f"{semana[0]:%d/%m/%Y} a {semana[1]:%d/%m/%Y}",
        key=f"semana_plantao_{periodo}_{mes:%Y_%m}",
    )


def remover_mapa_plantao(indice: int) -> None:
    if 0 <= indice < len(st.session_state["mapas_plantao"]):
        st.session_state["mapas_plantao"].pop(indice)
        st.session_state["mensagem_erro_mapa_plantao"] = ""
        st.session_state["mensagem_sucesso_mapa_plantao"] = "Mapa removido."


def normalizar_mapa_plantao(mapa: dict[str, object]) -> dict[str, object]:
    return {
        "Equipe": mapa.get("Equipe", "Equipe 1"),
        "Servidor": mapa.get("Servidor", ""),
        "Dias": mapa.get("Dias", []),
    }


def gerar_quadrados_mapa_plantao(dias_mapa: list[dict[str, object]], periodo: int) -> str:
    dias = []

    for dia in dias_mapa:
        if dia.get("Periodo") != periodo:
            continue

        data_formatada = str(date.fromisoformat(dia["Data"]).day)
        classe_quadrado = "square filled" if dia["Trabalha"] else "square"
        dias.append(
            f"""
            <span class="{classe_quadrado}">{escape(data_formatada)}</span>
            """
        )

    return "\n".join(dias)


def gerar_linhas_mapa_plantao(mapas: list[dict[str, object]]) -> str:
    if not mapas:
        return """
            <tr>
                <td colspan="4" class="empty">Nenhum mapa adicionado nesta equipe.</td>
            </tr>
        """

    linhas = []
    for mapa in mapas:
        mapa = normalizar_mapa_plantao(mapa)
        dias_primeiro_periodo = gerar_quadrados_mapa_plantao(mapa["Dias"], 1)
        dias_segundo_periodo = gerar_quadrados_mapa_plantao(mapa["Dias"], 2)

        linhas.append(
            f"""
            <tr>
                <td class="server-name">{escape(mapa["Servidor"])}</td>
                <td class="days-cell">
                    <div class="days-grid">
                        {dias_primeiro_periodo}
                    </div>
                </td>
                <td class="days-cell">
                    <div class="days-grid">
                        {dias_segundo_periodo}
                    </div>
                </td>
                <td class="signature-cell"><div class="signature-line"></div></td>
            </tr>
            """
        )

    return "\n".join(linhas)


def gerar_tabela_equipe_mapa_plantao(equipe: str, mapas: list[dict[str, object]]) -> str:
    linhas = gerar_linhas_mapa_plantao(mapas)
    situacoes_periodos = {
        (dia.get("Periodo"), bool(dia.get("Trabalha")))
        for mapa in mapas
        for dia in normalizar_mapa_plantao(mapa)["Dias"]
    }
    titulos = []
    for periodo, titulo in enumerate(("Primeiro período", "Segundo período"), start=1):
        if (periodo, True) in situacoes_periodos:
            titulo += " [Trabalha]"
        elif (periodo, False) in situacoes_periodos:
            titulo += " [Folga]"
        titulos.append(titulo)
    primeiro_periodo, segundo_periodo = titulos
    return f"""
        <section class="team-section">
            <h2>{escape(equipe)}</h2>
            <div class="table-wrap">
                <table>
                    <thead>
                        <tr>
                            <th class="server-heading">Servidor</th>
                            <th class="period-heading">{primeiro_periodo}</th>
                            <th class="period-heading">{segundo_periodo}</th>
                            <th class="signature-heading">Ciência</th>
                        </tr>
                    </thead>
                    <tbody>
                        {linhas}
                    </tbody>
                </table>
            </div>
        </section>
    """


def gerar_html_mapa_plantao(mapas: list[dict[str, object]]) -> str:
    titulo = "Escala de plantão de fim de ano"
    datas_por_periodo = {1: [], 2: []}
    for mapa in mapas:
        for dia in normalizar_mapa_plantao(mapa)["Dias"]:
            periodo = dia.get("Periodo")
            if periodo in datas_por_periodo:
                datas_por_periodo[periodo].append(date.fromisoformat(dia["Data"]))

    if datas_por_periodo[1] and datas_por_periodo[2]:
        inicio = min(datas_por_periodo[1])
        fim = max(datas_por_periodo[2])
        titulo += f" - {inicio:%d/%m/%Y} a {fim:%d/%m/%Y}"

    tabelas = "\n".join(
        gerar_tabela_equipe_mapa_plantao(
            equipe,
            [
                mapa
                for mapa in mapas
                if normalizar_mapa_plantao(mapa)["Equipe"] == equipe
            ],
        )
        for equipe in EQUIPES
    )
    return f"""
    <!doctype html>
    <html lang="pt-BR">
    <head>
        <meta charset="utf-8">
        <style>
            :root {{
                --border: #d1d5db;
                --line: #d8dde3;
                --header: #f5f6f8;
                --text: #111827;
            }}

            * {{
                box-sizing: border-box;
            }}

            body {{
                margin: 0;
                padding: 0;
                background: #f1f3f5;
                color: var(--text);
                font-family: "Segoe UI", Arial, sans-serif;
            }}

            .actions {{
                margin: 12px 0 12px;
                padding: 0 2px;
            }}

            .print-button {{
                border: 1px solid #cbd5e1;
                border-radius: 6px;
                background: #ffffff;
                color: #111827;
                cursor: pointer;
                font-family: "Segoe UI", Arial, sans-serif;
                font-size: 14px;
                font-weight: 600;
                padding: 8px 14px;
            }}

            .sheet {{
                background: #f1f3f5;
                min-height: 790px;
                padding: 0;
            }}

            .report-card {{
                width: 100%;
                background: transparent;
                border: 0;
                border-radius: 0;
                box-shadow: none;
                overflow: hidden;
            }}

            .report-title {{
                background: #ffffff;
                color: #000000;
                font-size: 20px;
                font-weight: 700;
                padding: 10px 0 14px;
                text-align: center;
            }}

            .table-wrap {{
                padding: 2px 0 0;
            }}

            .team-section {{
                margin-bottom: 18px;
            }}

            .team-section h2 {{
                background: #d9d9d9;
                border: 1px solid #aeb4bb;
                border-bottom: 0;
                color: #000000;
                font-size: 15px;
                margin: 0;
                padding: 7px 8px;
            }}

            table {{
                border-collapse: collapse;
                background: #ffffff;
                font-size: 14px;
                table-layout: fixed;
                width: 100%;
            }}

            th {{
                background: #d9d9d9;
                border: 1px solid #aeb4bb;
                color: #000000;
                font-weight: 700;
                padding: 6px 8px;
                text-align: center;
            }}

            td {{
                border: 1px solid #d6dbe0;
                color: #000000;
                padding: 4px 4px;
                text-align: left;
                vertical-align: middle;
            }}

            .server-heading, .signature-heading {{
                width: 24%;
            }}

            .period-heading {{
                width: 26%;
            }}

            .server-name {{
                overflow-wrap: anywhere;
            }}

            .days-grid {{
                display: flex;
                flex-wrap: wrap;
                gap: 3px;
                justify-content: center;
                width: 100%;
            }}

            .days-cell {{
                text-align: center;
            }}

            .signature-cell {{
                padding: 4px 12px 8px;
                vertical-align: bottom;
            }}

            .signature-line {{
                border-bottom: 1px solid #4b5563;
                height: 24px;
            }}

            .square {{
                align-items: center;
                background: #ffffff;
                border: 1px solid #d5dce3;
                border-radius: 5px;
                color: #4b5563;
                display: inline-flex;
                font-size: 12px;
                height: 22px;
                justify-content: center;
                line-height: 1;
                width: 22px;
                print-color-adjust: exact;
                -webkit-print-color-adjust: exact;
            }}

            .square.second-period {{
                margin-left: 14px;
            }}

            .square.second-period ~ .square.second-period {{
                margin-left: 0;
            }}

            .square.filled {{
                background: #111827;
                border-color: #111827;
                box-shadow: inset 0 0 0 999px #111827;
                color: #ffffff;
                print-color-adjust: exact;
                -webkit-print-color-adjust: exact;
            }}

            .empty {{
                color: #4b5563;
                font-size: 16px;
                text-align: center;
            }}

            @media print {{
                * {{
                    print-color-adjust: exact;
                    -webkit-print-color-adjust: exact;
                }}

                body {{
                    background: #ffffff;
                    padding: 0;
                }}

                .actions {{
                    display: none;
                }}

                .sheet {{
                    background: #f1f3f5;
                    min-height: 100vh;
                    padding: 0;
                }}

                @page {{
                    margin: 12mm;
                    size: A4 landscape;
                    @top-center {{ content: ""; }}
                }}
            }}
        </style>
    </head>
    <body>
        <div class="actions">
            <button class="print-button" onclick="window.print()">Imprimir mapa</button>
        </div>
        <main class="sheet">
            <section class="report-card">
                <header class="report-title">{titulo}</header>
                {tabelas}
            </section>
        </main>
    </body>
    </html>
    """


def gerar_html_checklist_recesso() -> str:
    linhas = "\n".join(
        f"""
        <tr>
            <th scope="row">{escape(servidor)}</th>
            <td><span class="quadrado"></span></td>
            <td><span class="quadrado"></span></td>
            <td><span class="quadrado"></span></td>
        </tr>
        """
        for servidor in SERVIDORES
        if servidor != "Selecione"
    )
    return f"""
    <!doctype html>
    <html lang="pt-BR">
    <head>
        <meta charset="utf-8">
        <title>Recesso Administrativo 2026</title>
        <style>
            @page {{
                size: A4 portrait;
                margin: 14mm;
                @top-center {{ content: ""; }}
            }}
            * {{ box-sizing: border-box; }}
            body {{ margin: 0; color: #111827; font: 14px/1.4 "Segoe UI", Arial, sans-serif; }}
            main {{ max-width: 182mm; margin: 0 auto; padding: 12px; }}
            h1 {{ margin: 0; font-size: 23px; }}
            .subtitulo {{ margin: 2px 0 14px; font-size: 16px; }}
            p {{ margin: 8px 0; }}
            table {{ width: 100%; border-collapse: collapse; margin: 12px 0; }}
            th, td {{ border: 1px solid #9ca3af; padding: 5px 8px; }}
            thead th {{ background: #e5e7eb; }}
            th:first-child {{ text-align: left; }}
            tbody th {{ font-weight: 400; }}
            td {{ text-align: center; }}
            tbody tr {{ break-inside: avoid; }}
            .quadrado {{ display: inline-block; width: 13px; height: 13px; border: 1px solid; vertical-align: middle; }}
            .acoes {{ margin-bottom: 12px; }}
            .acoes button {{ padding: 6px 12px; cursor: pointer; }}
            @media print {{
                .acoes {{ display: none; }}
                main {{ max-width: none; padding: 0; }}
            }}
        </style>
    </head>
    <body>
        <main>
            <div class="acoes"><button type="button" onclick="window.print()">Imprimir checklist</button></div>
            <h1>RECESSO ADMINISTRATIVO 2026</h1>
            <p class="subtitulo">Consulta de preferência dos servidores e estagiários</p>
            <p>Referência: Memorando nº 816/2026/IDARON-DIPES</p>
            <p>
                <strong>1º período:</strong> 21 a 25 de dezembro de 2026<br>
                <strong>2º período:</strong> 28 de dezembro de 2026 a 1º de janeiro de 2027
            </p>
            <p>Assinale uma opção por pessoa. “Tanto faz” indica ausência de preferência.</p>
            <p>
                Não havendo consenso quanto à divisão, a chefia imediata estabelecerá a escala
                conforme a necessidade e a conveniência do serviço, assegurando o atendimento
                da unidade. O levantamento de preferências não constitui garantia de escolha do período.
            </p>
            <table>
                <thead>
                    <tr>
                        <th scope="col">SERVIDOR(A) / ESTAGIÁRIO(A)</th>
                        <th scope="col">1º período</th>
                        <th scope="col">2º período</th>
                        <th scope="col">Tanto faz</th>
                    </tr>
                </thead>
                <tbody>{linhas}</tbody>
            </table>
            <p>Formulário consultivo. A escala oficial será definida pela chefia imediata.</p>
        </main>
    </body>
    </html>
    """


for chave_hora in ("saldo_ultimo_mes", "saldo_horas", "expiram_mes"):
    st.session_state.setdefault(chave_hora, "00:00")

st.session_state.setdefault("registros", [])
st.session_state.setdefault("mensagem_erro", "")
st.session_state.setdefault("mensagem_sucesso", "")
st.session_state.setdefault("mapas_plantao", [])
st.session_state.setdefault("equipe_mapa_plantao", EQUIPES[0])
st.session_state.setdefault("mensagem_erro_mapa_plantao", "")
st.session_state.setdefault("mensagem_sucesso_mapa_plantao", "")


st.set_page_config(
    page_title="Saldo de Horas",
    page_icon=":clock3:",
    layout="wide",
)

st.title("Tabela Banco de Horas")

aba_banco_horas, aba_mapa_plantao, aba_fichas_inativas = st.tabs(
    ["Tabela Banco de Horas", "Mapa de Plantao", "Fichas inativas"]
)

with aba_banco_horas:
    st.subheader("Filtros")

    mes_atual_indice = date.today().month - 1
    filtro_col1, filtro_col2, filtro_col3, filtro_col4, filtro_col5 = st.columns(5)

    with filtro_col1:
        st.selectbox("Mes", MESES, index=mes_atual_indice, key="mes")
    with filtro_col2:
        st.selectbox("Nome do servidor", SERVIDORES, key="servidor")
    with filtro_col3:
        st.text_input(
            "Saldo ultimo mes",
            key="saldo_ultimo_mes",
            max_chars=6,
            placeholder="HHH:MM",
            on_change=aplicar_mascara_hhmm,
            args=("saldo_ultimo_mes",),
        )
    with filtro_col4:
        st.text_input(
            "Expiram esse mes",
            key="expiram_mes",
            max_chars=6,
            placeholder="HHH:MM",
            on_change=aplicar_mascara_hhmm,
            args=("expiram_mes",),
        )
    with filtro_col5:
        st.text_input(
            "Saldo de horas",
            key="saldo_horas",
            max_chars=6,
            placeholder="HHH:MM",
            on_change=aplicar_mascara_hhmm,
            args=("saldo_horas",),
        )

    saldo_ultimo_mes = st.session_state["saldo_ultimo_mes"]
    saldo_horas = st.session_state["saldo_horas"]
    expiram_mes = st.session_state["expiram_mes"]

    if saldo_ultimo_mes and not eh_hhmm_valido(saldo_ultimo_mes):
        st.warning("Preencha o saldo ultimo mes no formato HH:MM ou HHH:MM.")

    if saldo_horas and not eh_hhmm_valido(saldo_horas):
        st.warning("Preencha o saldo de horas no formato HH:MM ou HHH:MM.")

    if expiram_mes and not eh_hhmm_valido(expiram_mes):
        st.warning("Preencha as horas que expiram no formato HH:MM ou HHH:MM.")

    st.button("Adicionar", type="primary", on_click=adicionar_registro)

    if st.session_state["mensagem_erro"]:
        st.error(st.session_state["mensagem_erro"])

    if st.session_state["mensagem_sucesso"]:
        st.success(st.session_state["mensagem_sucesso"])

    st.divider()

    st.subheader("Tabela")

    df = pd.DataFrame(st.session_state["registros"], columns=COLUNAS_TABELA)
    st.dataframe(df, use_container_width=True, hide_index=True)

    if st.session_state["registros"]:
        opcoes_remocao = [
            f"{indice + 1} - {registro['Servidor']}"
            for indice, registro in enumerate(st.session_state["registros"])
        ]
        indice_remocao = st.selectbox(
            "Linha para remover",
            range(len(opcoes_remocao)),
            format_func=opcoes_remocao.__getitem__,
        )
        st.button(
            "Remover linha selecionada",
            on_click=remover_registro,
            args=(indice_remocao,),
        )

    csv = df.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Baixar CSV",
        data=csv,
        file_name="banco_de_horas.csv",
        mime="text/csv",
    )

    st.subheader("Relatorio para impressao")
    components.html(
        gerar_html_relatorio(st.session_state["registros"]),
        height=760,
        scrolling=True,
    )

aba_escala, aba_recesso = aba_mapa_plantao.tabs(["Escala", "Checklist de Recesso"])

with aba_escala:
    st.subheader("Mapa de Plantao")

    aba_datas, aba_semanas = st.tabs(
        ["Por datas", "Por semana"], key="modo_periodos_plantao", on_change="rerun"
    )
    titulos_periodos = ("Primeiro período", "Segundo período")

    with aba_datas:
        periodos_por_datas = []
        for periodo, (coluna, titulo) in enumerate(zip(st.columns(2), titulos_periodos), start=1):
            with coluna.container(border=True):
                st.markdown(f"**{titulo}**")
                coluna_inicio, coluna_fim = st.columns(2)
                inicio = coluna_inicio.date_input(
                    "Data inicial", key=f"data_inicial_mapa_plantao_col{periodo}"
                )
                fim = coluna_fim.date_input(
                    "Data final", key=f"data_final_mapa_plantao_col{periodo}"
                )
                periodos_por_datas.append((inicio, fim))

    with aba_semanas:
        periodos_por_semana = []
        for periodo, (coluna, titulo) in enumerate(zip(st.columns(2), titulos_periodos), start=1):
            with coluna.container(border=True):
                st.markdown(f"**{titulo}**")
                periodos_por_semana.append(selecionar_semana_plantao(periodo))

    st.selectbox("Equipe", EQUIPES, key="equipe_mapa_plantao")
    st.selectbox("Nome do servidor", SERVIDORES, key="servidor_mapa_plantao")
    if st.session_state["equipe_mapa_plantao"] == "Equipe 1":
        st.caption("Primeiro periodo: trabalha | Segundo periodo: folga")
    else:
        st.caption("Primeiro periodo: folga | Segundo periodo: trabalha")

    if st.button("Adicionar", type="primary", key="adicionar_mapa_plantao"):
        periodos = periodos_por_semana if aba_semanas.open else periodos_por_datas
        adicionar_mapa_plantao(*periodos)

    if st.session_state["mensagem_erro_mapa_plantao"]:
        st.error(st.session_state["mensagem_erro_mapa_plantao"])

    if st.session_state["mensagem_sucesso_mapa_plantao"]:
        st.success(st.session_state["mensagem_sucesso_mapa_plantao"])

    if st.session_state["mapas_plantao"]:
        opcoes_remocao_mapa = [
            (
                f"{indice + 1} - {normalizar_mapa_plantao(mapa)['Equipe']} - "
                f"{normalizar_mapa_plantao(mapa)['Servidor']}"
            )
            for indice, mapa in enumerate(st.session_state["mapas_plantao"])
        ]
        indice_remocao_mapa = st.selectbox(
            "Mapa para remover",
            range(len(opcoes_remocao_mapa)),
            format_func=opcoes_remocao_mapa.__getitem__,
            key="indice_remocao_mapa_plantao",
        )
        st.button(
            "Remover mapa selecionado",
            on_click=remover_mapa_plantao,
            args=(indice_remocao_mapa,),
            key="remover_mapa_plantao",
        )

    st.divider()

    st.subheader("Mapa para impressao")
    components.html(
        gerar_html_mapa_plantao(st.session_state["mapas_plantao"]),
        height=760,
        scrolling=True,
    )

with aba_recesso:
    components.html(gerar_html_checklist_recesso(), height=820, scrolling=True)

with aba_fichas_inativas:
    mostrar_fichas_inativas()
