import numpy as np
import pandas as pd

DIAS_UTEIS_ANO = 252

def calculate_max_drawdown(patrimonio_series):
    """Calcula o Drawdown Máximo."""
    if patrimonio_series.empty:
        return 0.0

    # Picos acumulados até o momento
    roll_max = patrimonio_series.cummax()
    
    # Cálculo do Drawdown
    drawdown = patrimonio_series / roll_max - 1.0
    
    # Drawdown Máximo (valor mais negativo)
    max_drawdown = drawdown.min()
    return max_drawdown

def calculate_sharpe_ratio(df_results, risk_free_rate_anual=0.04):
    """
    Calcula o Sharpe Ratio Anualizado.
    
    :param df_results: DataFrame contendo a coluna 'RetornoDiario'.
    :param risk_free_rate_anual: Taxa de retorno livre de risco (ex: Selic).
    """
    if df_results.empty:
        return 0.0
        
    # 1. Retornos diários
    daily_returns = df_results['RetornoDiario'].dropna()
    
    # Se os retornos forem constantes ou zero (raro, mas evita divisão por zero)
    if daily_returns.std() == 0:
        return 0.0

    # 2. Ajuste da taxa livre de risco para diário
    # Rf_diario = (1 + Rf_anual)^(1/252) - 1
    risk_free_daily = (1 + risk_free_rate_anual) ** (1 / DIAS_UTEIS_ANO) - 1
    
    # 3. Retorno excedente (diário)
    excess_return_daily = daily_returns.mean() - risk_free_daily
    
    # 4. Cálculo do Sharpe Diário e Anualização
    sharpe_daily = excess_return_daily / daily_returns.std()
    sharpe_annualized = sharpe_daily * np.sqrt(DIAS_UTEIS_ANO)
    
    return sharpe_annualized

def calculate_metrics(df_results, capital_inicial):
    """Função principal para calcular todas as métricas."""
    
    patrimonio = df_results['Patrimonio']
    
    # 1. Retorno Acumulado
    retorno_acumulado = (patrimonio.iloc[-1] / capital_inicial) - 1
    
    # 2. Sharpe Ratio Anualizado (Usando uma taxa livre de risco de 4% ao ano como exemplo)
    sharpe = calculate_sharpe_ratio(df_results)
    
    # 3. Max Drawdown
    max_drawdown = calculate_max_drawdown(patrimonio)
    
    # 4. Turnover Médio Anualizado
    turnover_diario_medio = df_results['Turnover'].dropna().mean()
    turnover_anualizado = turnover_diario_medio * DIAS_UTEIS_ANO
    
    return {
        'Retorno Acumulado (%)': retorno_acumulado * 100,
        'Sharpe Ratio Anualizado': sharpe,
        'Max Drawdown (%)': max_drawdown * 100,
        'Turnover Anualizado (%)': turnover_anualizado * 100
    }