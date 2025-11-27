# src/selection.py

import pandas as pd
import numpy as np

def calculate_asset_score(df_indicators):
    """
    Calcula um score técnico de 0 a 100 para o último candle disponível.
    Usa múltiplos indicadores para determinar a qualidade do ativo.
    """
    score = 0
    
    # Pega a última linha de dados (o momento da decisão)
    try:
        last = df_indicators.iloc[-1]
        # Tenta pegar a penúltima linha para comparações de inclinação (ex: OBV subindo)
        prev = df_indicators.iloc[-2] if len(df_indicators) > 1 else last
    except IndexError:
        return 0

    try:
        # --- 1. TENDÊNCIA (Peso: 40) ---
        # Preço acima da Média Exponencial de 50 (Curto Prazo)
        # Usa .get() para evitar erros se a coluna não existir
        if last['Close'] > last.get('EMA_50', float('inf')):
            score += 20
            
        # Média Curta (SMA 20) acima da Média Média (EMA 50)
        # Indica alinhamento de tendência de alta ("Golden Cross" tática)
        if last.get('SMA_20', 0) > last.get('EMA_50', float('inf')):
            score += 20

        # --- 2. MOMENTUM (Peso: 30) ---
        # RSI em zona de força (acima de 50) mas não estourado (abaixo de 75)
        rsi = last.get('RSI_14', 50)
        if 50 < rsi < 75:
            score += 15
        
        # MACD acima do Sinal (Histograma positivo)
        # pandas_ta geralmente nomeia como MACDh_12_26_9 (Histograma)
        if last.get('MACDh_12_26_9', 0) > 0:
            score += 15

        # --- 3. ESTRUTURA E VOLUME (Peso: 30) ---
        # Preço acima da banda central de Bollinger (BBM)
        # pandas_ta default costuma ser BBM_5_2.0
        if last['Close'] > last.get('BBM_5_2.0', 0): 
            score += 10
            
        # ADX indicando tendência forte (> 25)
        if last.get('ADX_14', 0) > 25:
            score += 10
            
        # OBV subindo em relação ao candle anterior (Acumulação)
        if last.get('OBV', 0) > prev.get('OBV', 0):
            score += 10

    except Exception:
        # Se algum indicador crítico faltar, não pontua naquele critério
        pass

    return score

def select_eligible_assets(analyzed_data, current_date, K_max=15):
    """
    Seleciona ativos baseados em um Ranking de Score Técnico.
    Retorna os Top-K ativos com melhor pontuação.
    """
    scored_assets = []
    
    for ticker, df in analyzed_data.items():
        try:
            # Filtra dados até a data atual (simulação rolling)
            # Importante: .loc[mask] cria uma cópia segura dos dados históricos
            mask = df.index <= current_date
            
            # Se não houver dados anteriores a esta data, pula
            if mask.sum() == 0:
                continue
                
            df_past = df.loc[mask]
            
            # Calcula o Score do ativo neste dia
            score = calculate_asset_score(df_past)
            
            # Filtro Mínimo de Qualidade e Liquidez
            # ATR > 0 garante que o ativo não está "morto" ou sem dados de volatilidade
            # Tenta pegar ATR_14 ou ATRr_14 (correção aplicada anteriormente)
            last_row = df_past.iloc[-1]
            atr = last_row.get('ATR_14', last_row.get('ATRr_14', 0))
            
            # Só aceita se tiver score mínimo de 50 (aprovado em pelo menos metade dos critérios)
            if score >= 50 and atr > 0:
                scored_assets.append((ticker, score))
                
        except Exception:
            continue

    # Ordena os ativos pelo Score (do maior para o menor)
    # Garante que Markowitz receba a "elite" dos ativos (os com maior pontuação)
    scored_assets.sort(key=lambda x: x[1], reverse=True)
    
    # Seleciona apenas os Top-K tickers
    top_assets = [item[0] for item in scored_assets[:K_max]]
    
    return top_assets

if __name__ == '__main__':
    print("Módulo de Seleção Avançada (Score System) pronto.")