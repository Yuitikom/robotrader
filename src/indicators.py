# src/indicators.py

import pandas as pd
import pandas_ta as ta
import pickle
import os

OUTPUT_DIR_PROCESSED = 'data/processed'

def calculate_all_indicators(ohlcv_dict):
    """Calcula indicadores técnicos em dados DIÁRIOS."""
    analyzed_data = {}
    for ticker, df in ohlcv_dict.items():
        if df.empty: continue
        df_ta = df.copy()
        
        try:
            # Indicadores de Tendência e Momentum (Diários)
            df_ta.ta.sma(length=20, append=True)  # Curto Prazo
            df_ta.ta.sma(length=200, append=True) # Longo Prazo
            df_ta.ta.ema(length=50, append=True)  # Tendência Média
            
            df_ta.ta.rsi(length=14, append=True)
            df_ta.ta.macd(append=True)
            df_ta.ta.atr(length=14, append=True)
            df_ta.ta.bbands(length=20, append=True)
            df_ta.ta.adx(length=14, append=True)
            df_ta.ta.obv(append=True)
            
            analyzed_data[ticker] = df_ta.dropna()
        except Exception as e:
            print(f"Erro ao calcular indicadores para {ticker}: {e}")
            continue

    return analyzed_data

if __name__ == '__main__':
    # 1. Carrega os dados DIÁRIOS (Mudança aqui)
    try:
        with open('data/raw/ohlcv_data_1d.pkl', 'rb') as f:
            ohlcv_data = pickle.load(f)
    except FileNotFoundError:
        print("❌ Erro: 'ohlcv_data_1d.pkl' não encontrado. Execute data_collection.py.")
        exit()
        
    os.makedirs(OUTPUT_DIR_PROCESSED, exist_ok=True)
    
    # 2. Calcula
    analyzed_data = calculate_all_indicators(ohlcv_data)
    
    # 3. Salva dados analisados DIÁRIOS
    output_path = os.path.join(OUTPUT_DIR_PROCESSED, 'analyzed_data_1d.pkl')
    with open(output_path, 'wb') as f:
        pickle.dump(analyzed_data, f)
        
    print(f"\n✅ Indicadores DIÁRIOS calculados e salvos em '{output_path}'.")