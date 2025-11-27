import streamlit as st
import pandas as pd
import os
import sys
import numpy as np
import pickle
from datetime import date, datetime

# Configuração de Path
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(current_dir)
if project_root not in sys.path:
    sys.path.append(project_root)

# Importações dos módulos (Agora importamos também a coleta e indicadores)
from src.backtest_engine import run_backtest
from src.metrics import calculate_metrics
import src.data_collection as dc
import src.indicators as ind

st.set_page_config(page_title="Markowitz Pro", layout="wide")
st.title("📊 Trade Automatizado: Markowitz Rolling Backtest")

# --- CAMINHOS DE ARQUIVOS ---
RAW_DIR = os.path.join(project_root, 'data', 'raw')
PROCESSED_DIR = os.path.join(project_root, 'data', 'processed')
file_close = os.path.join(RAW_DIR, 'close_prices_1d.csv')
file_ohlcv = os.path.join(RAW_DIR, 'ohlcv_data_1d.pkl')
file_analyzed = os.path.join(PROCESSED_DIR, 'analyzed_data_1d.pkl')

# Garante diretórios
os.makedirs(RAW_DIR, exist_ok=True)
os.makedirs(PROCESSED_DIR, exist_ok=True)

# --- CARREGAMENTO PRÉVIO (Apenas para configurar limites de data) ---
min_date_default, max_date_default = date(2020, 1, 1), date.today()

# Tenta ler datas existentes para ajustar os sliders, se o arquivo já existir
if os.path.exists(file_close):
    try:
        df_dates = pd.read_csv(file_close, usecols=[0], parse_dates=True, index_col=0)
        if not df_dates.empty:
            min_date_default = df_dates.index.min().date()
            max_date_default = df_dates.index.max().date()
    except:
        pass

# --- BARRA LATERAL ---
st.sidebar.header("⚙️ Configurações")

capital_inicial = st.sidebar.number_input("Capital Inicial ($):", value=100000.0)
janela_rolling = st.sidebar.slider("Janela Rolling (Dias):", 30, 252, 90)
k_max_ativos = st.sidebar.slider("Top-K Ativos:", 1, 20, 15)
penalidade_turnover = st.sidebar.number_input("Penalidade Turnover (Lambda):", 0.0, 50.0, 1.0, 0.5)

st.sidebar.markdown("---")
st.sidebar.subheader("📅 Período de Análise")

col_d1, col_d2 = st.sidebar.columns(2)
start_date = col_d1.date_input("Início", value=min_date_default, min_value=date(2015, 1, 1), max_value=date.today())
end_date = col_d2.date_input("Fim", value=max_date_default, min_value=date(2015, 1, 1), max_value=date.today())

# --- BOTÃO DE EXECUÇÃO ---
if st.sidebar.button("🚀 Executar Backtest Completo", type="primary"):
    
    if start_date >= end_date:
        st.error("A data de início deve ser anterior à data final.")
        st.stop()

    # --- PASSO 1: COLETA DE DADOS (Agora acontece aqui!) ---
    status_text = st.empty()
    progress_bar = st.progress(0)
    
    try:
        status_text.text("📥 1/4 Baixando dados do Yahoo Finance...")
        
        # Define intervalo de download amplo para garantir histórico para a janela rolling
        # Baixamos sempre desde 2020 (ou antes) até hoje para ter dados suficientes
        download_start = '2020-01-01' 
        download_end = datetime.now().strftime('%Y-%m-%d')
        
        raw_data = dc.fetch_data(dc.TODOS_TICKERS, download_start, download_end, '1d')
        
        if raw_data is None or raw_data.empty:
            st.error("Falha no download dos dados.")
            st.stop()
            
        progress_bar.progress(25)
        
        # --- PASSO 2: PROCESSAMENTO E SALVAMENTO ---
        status_text.text("💾 2/4 Organizando e salvando dados brutos...")
        
        close_prices, ohlcv_data = dc.process_data_and_organize(raw_data, dc.TODOS_TICKERS)
        
        # Salva arquivos brutos
        close_prices.to_csv(file_close)
        with open(file_ohlcv, 'wb') as f:
            pickle.dump(ohlcv_data, f)
            
        progress_bar.progress(50)

        # --- PASSO 3: CÁLCULO DE INDICADORES ---
        status_text.text("📈 3/4 Calculando +10 Indicadores Técnicos...")
        
        analyzed_data = ind.calculate_all_indicators(ohlcv_data)
        
        # Salva dados processados
        with open(file_analyzed, 'wb') as f:
            pickle.dump(analyzed_data, f)
            
        progress_bar.progress(75)

        # --- PASSO 4: SIMULAÇÃO (BACKTEST) ---
        status_text.text("🧠 4/4 Rodando Otimização Markowitz...")
        
        df_result = run_backtest(
            capital_inicial, 
            janela_rolling, 
            k_max_ativos, 
            penalidade_turnover,
            start_date=start_date,
            end_date=end_date
        )
        
        progress_bar.progress(100)
        status_text.empty()
        progress_bar.empty()
        
        if df_result is not None and not df_result.empty:
            st.session_state['results'] = df_result
            st.success("Simulação concluída com sucesso!")
            st.rerun()
        else:
            st.error("A simulação retornou vazia. Verifique se o intervalo de datas é válido.")

    except Exception as e:
        st.error(f"Ocorreu um erro durante a execução: {e}")
        # Mostra o traceback no expander para debug
        import traceback
        with st.expander("Detalhes do Erro"):
            st.code(traceback.format_exc())

# --- VISUALIZAÇÃO DE RESULTADOS (Mantida igual) ---
if 'results' in st.session_state:
    df = st.session_state['results']
    metrics = calculate_metrics(df, capital_inicial)
    
    st.markdown("### 📈 Indicadores de Desempenho")
    c1, c2, c3, c4 = st.columns(4)
    
    retorno = metrics.get('Retorno Acumulado (%)', 0.0)
    c1.metric("Patrimônio Final", f"${df['Patrimonio'].iloc[-1]:,.2f}")
    c2.metric("Retorno Acumulado", f"{retorno:.2f}%", delta=f"{retorno:.2f}%")
    c3.metric("Sharpe Ratio", f"{metrics.get('Sharpe Ratio Anualizado', 0.0):.2f}")
    
    turnover = metrics.get('Turnover Anualizado (%)', 0.0)
    c4.metric("Turnover Anual", f"{turnover:.0f}%", delta_color="inverse")

    st.markdown("### 💰 Evolução do Patrimônio")
    st.line_chart(df['Patrimonio'], color="#4CAF50")

    st.markdown("### 📊 Detalhes de Alocação")
    tab1, tab2 = st.tabs(["Turnover & Posições", "Ativos Selecionados"])
    
    with tab1:
        col_l, col_r = st.columns(2)
        with col_l:
            st.markdown("**Turnover Diário**")
            st.line_chart(df['Turnover'])
        with col_r:
            st.markdown("**Número de Ativos na Carteira**")
            st.line_chart(df['NumAtivos'])
            
    with tab2:
        st.info("Lista de ativos que compuseram a carteira (peso > 0) em cada dia.")
        st.dataframe(
            df[['Patrimonio', 'RetornoDiario', 'NumAtivos', 'Ativos']]
            .style.format({'Patrimonio': '${:,.2f}', 'RetornoDiario': '{:.2%}'})
        )