import hashlib
import hmac
import re
from html import escape

import streamlit as st
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError


LIMITE_RESULTADOS = 200
COM_ACENTO = "ÁÀÂÃÄÉÈÊËÍÌÎÏÓÒÔÕÖÚÙÛÜÇáàâãäéèêëíìîïóòôõöúùûüç"
SEM_ACENTO = "AAAAAEEEEIIIIOOOOOUUUUC" * 2
COLUNAS = {
    "nome": "Nome",
    "cpf": "CPF",
    "endereco": "Endereço",
    "cidade": "Cidade",
    "pasta": "Pasta",
    "numero": "Nº",
}


def conectar():
    # prepare_threshold=None: o Neon usa um agrupador de conexoes.
    return st.connection(
        "neon",
        type="sql",
        pool_pre_ping=True,
        connect_args={"prepare_threshold": None},
    )


def acesso_liberado() -> bool:
    if st.session_state.get("fichas_liberadas"):
        return True

    senha_correta = st.secrets.get("senha_fichas_inativas", "")
    if not senha_correta:
        st.error("Senha de acesso não configurada (senha_fichas_inativas nos secrets).")
        return False

    with st.form("form_senha_fichas"):
        senha = st.text_input("Senha de acesso", type="password", key="senha_fichas")
        entrar = st.form_submit_button("Entrar", type="primary")

    if entrar:
        if hmac.compare_digest(senha.encode(), str(senha_correta).encode()):
            st.session_state["fichas_liberadas"] = True
            st.rerun()
        st.error("Senha incorreta.")
    return False


def buscar_fichas(filtros_tela: dict):
    """Combina os filtros preenchidos; os vazios sao ignorados."""
    filtros = []
    parametros = {"limite": LIMITE_RESULTADOS}

    for campo in ("nome", "endereco", "cidade"):
        termo = filtros_tela[campo].strip()
        if termo:
            filtros.append(f"strpos(upper(translate({campo}, :com, :sem)), :{campo}) > 0")
            parametros[campo] = termo.translate(str.maketrans(COM_ACENTO, SEM_ACENTO)).upper()
            parametros |= {"com": COM_ACENTO, "sem": SEM_ACENTO}

    cpf = filtros_tela["cpf"].strip()
    if cpf:
        digitos = re.sub(r"\D", "", cpf)
        coluna = "regexp_replace(cpf, '[^0-9]', '', 'g')" if digitos else "cpf"
        filtros.append(f"strpos({coluna}, :cpf) > 0")
        parametros["cpf"] = digitos or cpf

    pasta = filtros_tela["pasta"].strip().upper()
    if pasta:
        # So a letra traz todas as pastas dela; com numero, a pasta exata.
        so_letra = len(pasta) == 1 and pasta.isalpha()
        filtros.append("left(pasta, 1) = :pasta" if so_letra else "pasta = :pasta")
        parametros["pasta"] = pasta

    if filtros_tela["numero"] is not None:
        filtros.append("numero = :numero")
        parametros["numero"] = int(filtros_tela["numero"])

    onde = f"WHERE {' AND '.join(filtros)}" if filtros else ""
    return conectar().query(
        f"""
        SELECT id, nome, cpf, endereco, cidade, pasta, numero,
               count(*) OVER () AS total
        FROM fichas_inativas {onde}
        ORDER BY nome, pasta, numero, id
        LIMIT :limite
        """,
        params=parametros,
        ttl=0,
    )


def normalizar_ficha(ficha: dict) -> dict:
    ficha = {
        campo: valor.strip().upper() if isinstance(valor, str) else valor
        for campo, valor in ficha.items()
    }
    digitos = re.sub(r"\D", "", ficha["cpf"])
    if len(digitos) == 11:
        ficha["cpf"] = f"{digitos[:3]}.{digitos[3:6]}.{digitos[6:9]}-{digitos[9:]}"
    return ficha


def validar_ficha(ficha: dict, original: dict | None = None) -> str:
    """Valida so o que mudou, para permitir corrigir fichas antigas aos poucos."""
    original = original or {}
    if not ficha["nome"]:
        return "Preencha o nome."
    if ficha["cpf"] != original.get("cpf", ""):
        if ficha["cpf"] and len(re.sub(r"\D", "", ficha["cpf"])) != 11:
            return "O CPF deve ter 11 dígitos."
    if ficha["pasta"] != original.get("pasta"):
        if not re.fullmatch(r"[A-Z][0-9]{1,2}", ficha["pasta"]):
            return "A pasta deve ter a letra e o número, como A1."
    return ""


def salvar_ficha(ficha: dict, original: dict | None = None) -> str:
    """Grava a ficha e devolve a mensagem de erro, ou vazio se deu certo."""
    ficha = normalizar_ficha(ficha)
    erro = validar_ficha(ficha, original)
    if erro:
        return erro

    posicao = (ficha["pasta"], ficha["numero"])
    mudou_posicao = not original or posicao != (original["pasta"], original["numero"])
    with conectar().session as sessao:
        if mudou_posicao:
            ocupante = sessao.execute(
                text(
                    "SELECT nome FROM fichas_inativas "
                    "WHERE pasta = :pasta AND numero = :numero LIMIT 1"
                ),
                {"pasta": ficha["pasta"], "numero": ficha["numero"]},
            ).scalar()
            if ocupante:
                return f"Pasta {posicao[0]}, nº {posicao[1]} já está em uso por {ocupante}."

        if original:
            sessao.execute(
                text(
                    "UPDATE fichas_inativas SET nome = :nome, cpf = :cpf, "
                    "endereco = :endereco, cidade = :cidade, pasta = :pasta, "
                    "numero = :numero WHERE id = :id"
                ),
                ficha | {"id": original["id"]},
            )
        else:
            sessao.execute(
                text(
                    "INSERT INTO fichas_inativas "
                    "(nome, cpf, endereco, cidade, pasta, numero) "
                    "VALUES (:nome, :cpf, :endereco, :cidade, :pasta, :numero)"
                ),
                ficha,
            )
        sessao.commit()
    return ""


def formulario_ficha(chave: str, original: dict | None = None) -> None:
    atual = original or {}
    with st.form(f"form_{chave}", enter_to_submit=False):
        col_nome, col_cpf = st.columns([3, 1])
        col_endereco, col_cidade = st.columns(2)
        col_pasta, col_numero = st.columns(2)
        ficha = {
            "nome": col_nome.text_input("Nome", atual.get("nome", ""), key=f"nome_{chave}"),
            "cpf": col_cpf.text_input("CPF", atual.get("cpf", ""), key=f"cpf_{chave}"),
            "endereco": col_endereco.text_input(
                "Endereço", atual.get("endereco", ""), key=f"endereco_{chave}"
            ),
            "cidade": col_cidade.text_input(
                "Cidade", atual.get("cidade", ""), key=f"cidade_{chave}"
            ),
            "pasta": col_pasta.text_input(
                "Pasta", atual.get("pasta", ""), placeholder="A1", key=f"pasta_{chave}"
            ),
            "numero": int(
                col_numero.number_input(
                    "Nº", min_value=0, value=atual.get("numero", 1), step=1, key=f"numero_{chave}"
                )
            ),
        }
        salvar = st.form_submit_button("Salvar", type="primary")

    if salvar:
        erro = salvar_ficha(ficha, original)
        if erro:
            st.error(erro)
            return
        st.session_state["mensagem_fichas"] = "Ficha salva."
        # Muda a chave do formulario de cadastro para ele voltar vazio.
        st.session_state["versao_cadastro_ficha"] = (
            st.session_state.get("versao_cadastro_ficha", 0) + 1
        )
        st.rerun()


def gerar_html_fichas(fichas: list[dict]) -> str:
    """Monta a impressao com uma pagina A4 por ficha."""
    paginas = "".join(
        f"""
        <main class="pagina">
            <header>
                <h1>Ficha Inativa</h1>
                <div class="local">
                    <div><span>Pasta</span><strong>{escape(str(ficha["pasta"]))}</strong></div>
                    <div><span>Nº</span><strong>{escape(str(ficha["numero"]))}</strong></div>
                </div>
            </header>
            <table>
                <tr><th>Nome</th><td>{escape(ficha["nome"])}</td></tr>
                <tr><th>CPF</th><td>{escape(ficha["cpf"])}</td></tr>
                <tr><th>Endereço</th><td>{escape(ficha["endereco"])}</td></tr>
                <tr><th>Cidade</th><td>{escape(ficha["cidade"])}</td></tr>
            </table>
        </main>
        """
        for ficha in fichas
    )
    return f"""
    <!doctype html>
    <html lang="pt-BR">
    <head>
        <meta charset="utf-8">
        <title>Ficha Inativa</title>
        <style>
            * {{ box-sizing: border-box; }}
            body {{
                margin: 0;
                background: #f1f3f5;
                color: #111827;
                font-family: "Segoe UI", Arial, sans-serif;
            }}
            .acoes {{ padding: 12px 2px; }}
            .acoes button {{
                border: 1px solid #cbd5e1;
                border-radius: 6px;
                background: #ffffff;
                cursor: pointer;
                font: 600 14px "Segoe UI", Arial, sans-serif;
                padding: 8px 14px;
            }}
            .pagina {{
                background: #ffffff;
                border: 1px solid #d1d5db;
                margin: 0 auto 16px;
                max-width: 800px;
                padding: 32px;
            }}
            header {{
                align-items: center;
                border-bottom: 2px solid #111827;
                display: flex;
                justify-content: space-between;
                padding-bottom: 16px;
            }}
            h1 {{ font-size: 26px; margin: 0; }}
            .local {{ display: flex; gap: 12px; }}
            .local div {{
                border: 1px solid #111827;
                min-width: 80px;
                padding: 6px 12px;
                text-align: center;
            }}
            .local span {{ display: block; font-size: 12px; }}
            .local strong {{ font-size: 24px; }}
            table {{ border-collapse: collapse; font-size: 17px; margin-top: 24px; width: 100%; }}
            th, td {{
                border: 1px solid #9ca3af;
                overflow-wrap: anywhere;
                padding: 12px;
                text-align: left;
            }}
            th {{ width: 130px; }}
            @media print {{
                body {{ background: #ffffff; }}
                .acoes {{ display: none; }}
                .pagina {{ border: 0; margin: 0; max-width: none; padding: 20mm 15mm; }}
                .pagina + .pagina {{ break-before: page; }}
                /* A margem fica em .pagina: o navegador pode ignorar a de @page. */
                @page {{ margin: 0; size: A4 portrait; }}
            }}
        </style>
    </head>
    <body>
        <div class="acoes">
            <button type="button" onclick="window.print()">Imprimir</button>
        </div>
        {paginas}
    </body>
    </html>
    """


def limpar_filtros() -> None:
    for campo in COLUNAS:
        st.session_state[f"filtro_{campo}"] = None if campo == "numero" else ""


def mostrar_consulta() -> None:
    st.markdown("**Filtros**")
    col_nome, col_cpf, col_endereco = st.columns(3)
    col_cidade, col_pasta, col_numero = st.columns(3)
    filtros = {
        "nome": col_nome.text_input("Nome", key="filtro_nome"),
        "cpf": col_cpf.text_input("CPF", key="filtro_cpf"),
        "endereco": col_endereco.text_input("Endereço", key="filtro_endereco"),
        "cidade": col_cidade.text_input("Cidade", key="filtro_cidade"),
        "pasta": col_pasta.text_input("Pasta", placeholder="A ou A1", key="filtro_pasta"),
        "numero": col_numero.number_input(
            "Nº", min_value=0, max_value=999999, value=None, step=1, key="filtro_numero"
        ),
    }
    st.button("Limpar filtros", on_click=limpar_filtros, key="limpar_filtros_fichas")

    df = buscar_fichas(filtros)
    if df.empty:
        st.info("Nenhuma ficha encontrada.")
        return

    total = int(df["total"].iloc[0])
    legenda = f"{total} ficha(s) encontrada(s)."
    if total > len(df):
        legenda += f" Mostrando as primeiras {len(df)}; refine a busca."
    st.caption(legenda)
    st.caption("Marque a caixa à esquerda da linha para imprimir ou editar a ficha.")
    # A selecao e por posicao: a chave muda com o resultado para nunca
    # apontar para outra ficha depois de filtrar ou editar.
    ids = "_".join(str(id_) for id_ in df["id"])
    tabela = st.dataframe(
        df[list(COLUNAS)].rename(columns=COLUNAS),
        width="stretch",
        hide_index=True,
        on_select="rerun",
        selection_mode="multi-row",
        key=f"tabela_fichas_{hashlib.md5(ids.encode()).hexdigest()}",
    )

    selecionadas = df.iloc[tabela.selection.rows].to_dict("records")
    if not selecionadas:
        return

    if len(selecionadas) == 1:
        ficha = selecionadas[0]
        with st.expander("Editar ficha selecionada"):
            formulario_ficha(f"editar_{ficha['id']}", ficha)

    st.markdown(f"**Impressão: {len(selecionadas)} ficha(s)**")
    st.iframe(gerar_html_fichas(selecionadas), height=480)


def mostrar_fichas_inativas() -> None:
    st.subheader("Fichas inativas")
    if not acesso_liberado():
        return

    mensagem = st.session_state.pop("mensagem_fichas", "")
    if mensagem:
        st.success(mensagem)

    try:
        with st.expander("Cadastrar nova ficha"):
            formulario_ficha(f"nova_{st.session_state.get('versao_cadastro_ficha', 0)}")
        mostrar_consulta()
    except SQLAlchemyError:
        st.error("Não foi possível acessar o banco de dados. Tente novamente.")
