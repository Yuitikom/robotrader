# src/data_collection.py

import yfinance as yf
import pandas as pd
from datetime import datetime
import pickle
import os

# --- CONFIGURAÇÕES (CONSTANTES) ---
# Definimos apenas as listas e variáveis, isso não executa ação nenhuma.
TICKERS_ACOES = ['AAPL', 'MSFT', 'GOOGL', 'NVDA', 'TSLA', 'JPM', 'V', 'PG', 'BRK-B', 'UNH']
TICKERS_CRIPTOS = ['BTC-USD', 'ETH-USD', 'BNB-USD', 'SOL-USD', 'XRP-USD', 'ADA-USD', 'DOGE-USD', 'DOT-USD', 'AVAX-USD', 'LINK-USD']
TODOS_TICKERS = TICKERS_ACOES + TICKERS_CRIPTOS

# --- FUNÇÕES (Ferramentas que o App vai chamar) ---

def fetch_data(tickers, start, end, interval):
    """
    Baixa dados do Yahoo Finance.
    Esta função só roda quando chamada explicitamente.
    """
    print(f"📥 Baixando dados para {len(tickers)} ativos ({start} a {end})...")
    
    try:
        data = yf.download(
            tickers, 
            start=start, 
            end=end, 
            interval=interval, 
            auto_adjust=True,
            progress=False # Desativa barra de progresso do yfinance para não poluir o log
        )
        if isinstance(data, tuple): 
            data = data[0]
        return data
    except Exception as e:
        print(f"Erro no download: {e}")
        return pd.DataFrame()

def process_data_and_organize(raw_data, original_tickers):
    """
    Limpa e organiza os dados baixados.
    """
    if raw_data.empty: 
        return pd.DataFrame(), {}
        
    # Ajuste de MultiIndex (Ticker, Métrica)
    if isinstance(raw_data.columns, pd.MultiIndex):
        # Garante ordem dos níveis
        if raw_data.columns.names[0] != 'Ticker':
             raw_data = raw_data.swaplevel(axis=1)
             raw_data.columns.names = ['Ticker', 'Metric']
        
        # Tenta extrair Close Prices
        try:
            close_df = raw_data.xs('Close', axis=1, level='Metric', drop_level=True)
        except KeyError:
            # Fallback se a estrutura estiver diferente
            if 'Close' in raw_data.columns:
                 close_df = raw_data['Close']
            else:
                 return pd.DataFrame(), {}
    else:
        # Caso simples (sem MultiIndex)
        close_df = raw_data.filter(like='Close', axis=1)
        if close_df.empty: return pd.DataFrame(), {}
        
    close_df = close_df.dropna(how='any')

    # Extrai OHLCV Diário para cada ativo individualmente
    ohlcv_dict = {}
    if isinstance(raw_data.columns, pd.MultiIndex):
        # Itera sobre os tickers únicos presentes nas colunas
        present_tickers = raw_data.columns.get_level_values('Ticker').unique()
        
        for ticker in present_tickers:
            try:
                df_ticker = raw_data[ticker].copy()
                # Renomeia para padrão pandas-ta
                df_ticker.columns = ['Open', 'High', 'Low', 'Close', 'Volume'] 
                ohlcv_dict[ticker] = df_ticker.dropna(how='all')
            except KeyError:
                continue
            
    return close_df, ohlcv_dict

# --- BLOCO DE EXECUÇÃO DIRETA (IMPORTANTE) ---
# Este código SÓ roda se você executar "python src/data_collection.py" manualmente no terminal.
# Quando o "app.py" faz o import, este bloco é IGNORADO.
if __name__ == '__main__':
    print("--- Execução Manual de Coleta ---")
    
    # Definições de teste
    start_test = '2020-01-01'
    end_test = datetime.now().strftime('%Y-%m-%d')
    output_raw = 'data/raw'
    
    # 1. Baixa
    raw_1d = fetch_data(TODOS_TICKERS, start_test, end_test, '1d')
    
    if raw_1d is not None and not raw_1d.empty:
        # 2. Processa
        closes, ohlcv = process_data_and_organize(raw_1d, TODOS_TICKERS)
        
        # 3. Salva
        os.makedirs(output_raw, exist_ok=True)
        closes.to_csv(os.path.join(output_raw, 'close_prices_1d.csv'))
        with open(os.path.join(output_raw, 'ohlcv_data_1d.pkl'), 'wb') as f:
            pickle.dump(ohlcv, f)
            
        print("✅ Dados salvos com sucesso (Modo Manual).")
    else:
        print("❌ Falha no download.")