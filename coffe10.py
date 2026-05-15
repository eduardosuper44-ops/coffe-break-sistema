import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime

# 1. CONFIGURAÇÃO DA PÁGINA E DESIGN (Rosa claro e Marrom)
st.set_page_config(page_title="Coffee Break", page_icon="☕", layout="wide")

# Aplicando as cores personalizadas que você pediu via CSS
st.markdown("""
    <style>
    /* Fundo rosa bem claro */
    .stApp {
        background-color: #FFE4E1;
    }
    /* Estilo dos títulos */
    h1, h2, h3 {
        color: #5C4033 !important;
        font-family: 'Helvetica', sans-serif;
    }
    /* Botões Marrons */
    div.stButton > button {
        background-color: #5C4033 !important;
        color: white !important;
        border-radius: 8px !important;
        border: none !important;
        font-weight: bold !important;
        padding: 10px 24px !important;
    }
    div.stButton > button:hover {
        background-color: #4A3329 !important;
        color: white !important;
    }
    /* Cards brancos para os painéis */
    .stDataFrame, .stSelectbox, .stTextInput, .stNumberInput {
        background-color: #FFFFFF !important;
        border-radius: 8px;
    }
    </style>
""", unsafe_allow_html=True)

# 2. BANCO DE DADOS AUTOMÁTICO (SQLite3)
def conectar_banco():
    conn = sqlite3.connect("coffeebreak_web.db")
    cursor = conn.cursor()
    
    # Tabela de Estoque
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS estoque (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT UNIQUE,
            qtd INTEGER,
            preco REAL
        )
    """)
    
    # Tabela de Vendas
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS vendas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            produto TEXT,
            qtd INTEGER,
            total REAL,
            pagamento TEXT,
            data TEXT
        )
    """)
    
    # Tabela de Saídas / Gastos
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS saidas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            descricao TEXT,
            valor REAL,
            data TEXT
        )
    """)
    conn.commit()
    
    # Produtos iniciais padrão se estiver vazio
    cursor.execute("SELECT COUNT(*) FROM estoque")
    if cursor.fetchone() == 0:
        produtos = [
            ("Café Expresso", 50, 5.00),
            ("Pão de Queijo", 30, 4.50),
            ("Capuccino", 20, 7.00),
            ("Croissant", 15, 8.50)
        ]
        cursor.executemany("INSERT INTO estoque (nome, qtd, preco) VALUES (?, ?, ?)", produtos)
        conn.commit()
    return conn

conn = conectar_banco()
cursor = conn.cursor()

# Cabeçalho Principal do Sistema
st.markdown("<h1 style='text-align: center;'>☕ Coffee Break</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center; color: #7F8C8D; font-style: italic;'>Estoque, Vendas, Financeiro e Livro de Caixa</p>", unsafe_allow_html=True)

# 3. CRIAÇÃO DAS ABAS WEB
aba_vendas, aba_estoque, aba_financeiro = st.tabs(["🛒 Registrar Venda", "📦 Controle de Estoque", "💰 Financeiro & Saídas"])

# --- ABA 1: VENDAS ---
with aba_vendas:
    st.header("Nova Venda")
    col1, col2 = st.columns(2)
    
    with col1:
        # Puxa produtos do banco para o menu
        df_est = pd.read_sql_query("SELECT nome, qtd, preco FROM estoque WHERE qtd > 0", conn)
        
        if not df_est.empty:
            prod_selecionado = st.selectbox("Selecione o Produto:", df_est['nome'].tolist())
            qtd_venda = st.number_input("Quantidade:", min_value=1, value=1, step=1)
            forma_pag = st.selectbox("Forma de Pagamento:", ["Dinheiro", "Cartão de Crédito", "Cartão de Débito", "Pix"])
            
            if st.button("✔ Confirmar Venda"):
                info_prod = df_est[df_est['nome'] == prod_selecionado].iloc[0]
                if info_prod['qtd'] >= qtd_venda:
                    nova_qtd = int(info_prod['qtd'] - qtd_venda)
                    total_venda = qtd_venda * info_prod['preco']
                    data_hoje = datetime.now().strftime("%Y-%m-%d")
                    
                    cursor.execute("UPDATE estoque SET qtd = ? WHERE nome = ?", (nova_qtd, prod_selecionado))
                    cursor.execute("INSERT INTO vendas (produto, qtd, total, pagamento, data) VALUES (?, ?, ?, ?, ?)",
                                   (prod_selecionado, qtd_venda, total_venda, forma_pag, data_hoje))
                    conn.commit()
                    st.success(f"Venda registrada com sucesso!")
                    st.rerun()
                else:
                    st.error(f"Estoque insuficiente! Apenas {info_prod['qtd']} disponíveis.")
        else:
            st.warning("Cadastre produtos com estoque na aba ao lado primeiro.")

    with col2:
        st.subheader("Últimas Vendas Realizadas")
        df_vendas_rec = pd.read_sql_query("SELECT produto AS Produto, qtd AS Qtd, total AS 'Total (R$)', pagamento AS Pagamento, data AS Data FROM vendas ORDER BY id DESC LIMIT 15", conn)
        if not df_vendas_rec.empty:
            st.dataframe(df_vendas_rec, use_container_width=True)
        else:
            st.text("Nenhuma venda realizada ainda.")

# --- ABA 2: ESTOQUE ---
with aba_estoque:
    st.header("Gerenciamento de Produtos")
    col_cad, col_list = st.columns(2)
    
    with col_cad:
        st.subheader("Adicionar / Atualizar")
        nome_novo = st.text_input("Nome do Produto:")
        qtd_nova = st.number_input("Quantidade Inicial:", min_value=0, value=10)
        preco_novo = st.number_input("Preço Unitário (R$):", min_value=0.0, value=5.0, step=0.50)
        
        if st.button("💾 Salvar Produto"):
            if nome_novo:
                cursor.execute("SELECT qtd FROM estoque WHERE LOWER(nome) = ?", (nome_novo.lower(),))
                existe = cursor.fetchone()
                if existe:
                    soma_qtd = existe[0] + qtd_nova
                    cursor.execute("UPDATE estoque SET qtd = ?, preco = ? WHERE LOWER(nome) = ?", (soma_qtd, preco_novo, nome_novo.lower()))
                else:
                    cursor.execute("INSERT INTO estoque (nome, qtd, preco) VALUES (?, ?, ?)", (nome_novo, qtd_nova, preco_novo))
                conn.commit()
                st.success("Estoque atualizado!")
                st.rerun()
            else:
                st.error("Digite o nome do produto.")

    with col_list:
        st.subheader("Produtos Cadastrados")
        df_estoque_geral = pd.read_sql_query("SELECT id AS ID, nome AS Produto, qtd AS 'Em Estoque', preco AS 'Preço (R$)' FROM estoque", conn)
        st.dataframe(df_estoque_geral, use_container_width=True)
        
        prod_remover = st.selectbox("Escolha um produto para apagar:", df_estoque_geral['Produto'].tolist() if not df_estoque_geral.empty else [])
        if st.button("❌ Remover Produto Selecionado"):
            if prod_remover:
                cursor.execute("DELETE FROM estoque WHERE nome = ?", (prod_remover,))
                conn.commit()
                st.warning(f"'{prod_remover}' foi excluído.")
                st.rerun()

# --- ABA 3: FINANCEIRO E SAÍDAS ---
with aba_financeiro:
    st.header("Fluxo de Caixa e Relatórios")
    
    # Filtro de Tempo
    tipo_filtro = st.radio("Período do Relatório:", ["Hoje", "Este Mês"], horizontal=True)
    data_hoje = datetime.now().strftime("%Y-%m-%d")
    mes_atual = datetime.now().strftime("%Y-%m")
    
    # Carrega dados com base no filtro
    if tipo_filtro == "Hoje":
        df_v = pd.read_sql_query(f"SELECT total, pagamento FROM vendas WHERE data = '{data_hoje}'", conn)
        df_s = pd.read_sql_query(f"SELECT valor FROM saidas WHERE data = '{data_hoje}'", conn)
    else:
        df_v = pd.read_sql_query(f"SELECT total, pagamento FROM vendas WHERE data LIKE '{mes_atual}%'", conn)
        df_s = pd.read_sql_query(f"SELECT valor FROM saidas WHERE data LIKE '{mes_atual}%'", conn)
        
    total_entradas = df_v['total'].sum() if not df_v.empty else 0.0
    total_saidas = df_s['valor'].sum() if not df_s.empty else 0.0
    
    # Cálculo das formas de pagamento para Dinheiro em Caixa
    total_dinheiro_vendas = df_v[df_v['pagamento'] == 'Dinheiro']['total'].sum() if not df_v.empty else 0.0
    # O Dinheiro Atual em Caixa é: Entradas em Dinheiro menos os gastos (Saídas)
    dinheiro_em_caixa_real = total_dinheiro_vendas - total_saidas

    # Exibição dos Indicadores Visuais (Cards de Faturamento)
    c1, c2, c3 = st.columns(3)
    c1.metric(label="📊 FATURAMENTO TOTAL (ENTRADAS)", value=f"R$ {total_entradas:.2f}")
    c2.metric(label="❌ TOTAL DE SAÍDAS (GASTOS)", value=f"R$ {total_saidas:.2f}")
    c3.metric(label="💵 DINHEIRO REAL NO CAIXA", value=f"R$ {dinheiro_em_caixa_real:.2f}", help="Calculado apenas sobre vendas em Dinheiro menos as despesas pagas")

    st.markdown("---")
    
    col_saida, col_rel_saida = st.columns(2)
    
    with col_saida:
        st.subheader("Registrar Saída de Caixa")
        desc_saida = st.text_input("Descrição do Gasto (Ex: Sacolas Plásticas):")
        valor_saida = st.number_input("Valor da Saída (R$):", min_value=0.0, value=5.0, step=1.0)
        
        if st.button("💸 Confirmar Retirada"):
            if desc_saida and valor_saida > 0:
                cursor.execute("INSERT INTO saidas (descricao, valor, data) VALUES (?, ?, ?)", (desc_saida, valor_saida, data_hoje))
                conn.commit()
                st.success(f"Saída de R$ {valor_saida:.2f} registrada e descontada do Caixa!")
                st.rerun()
            else:
                st.error("Insira a descrição e o valor da saída.")

    with col_rel_saida:
        st.subheader("Histórico de Gastos / Saídas")
        df_todas_saidas = pd.read_sql_query("SELECT id AS ID, descricao AS Descrição, valor AS 'Valor (R$)', data AS Data FROM saidas ORDER BY id DESC", conn)
        if not df_todas_saidas.empty:
            st.dataframe(df_todas_saidas, use_container_width=True)
            
            # Opção de remover saída caso lance errado
            id_saida_remover = st.selectbox("Estornar Gasto (ID):", df_todas_saidas['ID'].tolist())
            if st.button("↩ Remover Gasto Selecionado"):
                cursor.execute("DELETE FROM永久 WHERE id = ?", (id_saida_remover,))
                cursor.execute("DELETE FROM saidas WHERE id = ?", (id_saida_remover,))
                conn.commit()
                st.warning("Gasto estornado com sucesso.")
                st.rerun()
        else:
            st.text("Nenhum gasto registrado.")
            
    st.markdown("---")
    st.subheader("Divisão de Entradas por Tipo de Pagamento")
    if not df_v.empty:
        df_resumo_pag = df_v.groupby('pagamento').sum().reset_index()
        df_resumo_pag.columns = ['Forma de Pagamento', 'Total Arrecadado (R$)']
        st.dataframe(df_resumo_pag, use_container_width=True)
