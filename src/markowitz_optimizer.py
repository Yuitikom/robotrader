# src/markowitz_optimizer.py

import numpy as np
import pandas as pd
from scipy.optimize import minimize

# Taxa livre de risco anual (Rf)
RISK_FREE_RATE = 0.04

# --- FUNÇÕES AUXILIARES ---

def calculate_portfolio_performance(weights, mean_returns, cov_matrix):
    """Calcula Retorno e Volatilidade Anualizados."""
    annualized_return = np.sum(mean_returns * weights) * 252
    portfolio_volatility = np.sqrt(np.dot(weights.T, np.dot(cov_matrix, weights))) * np.sqrt(252)
    return annualized_return, portfolio_volatility

def calculate_sharpe_ratio(weights, mean_returns, cov_matrix, risk_free_rate):
    """Calcula o Sharpe Ratio anualizado."""
    annualized_return, portfolio_volatility = calculate_portfolio_performance(weights, mean_returns, cov_matrix)
    
    if portfolio_volatility == 0:
        return -1e6 
        
    return (annualized_return - risk_free_rate) / portfolio_volatility

# --- FUNÇÃO OBJETIVO REGULARIZADA ---

def regularized_objective_function(weights, mean_returns, cov_matrix, w_prev_vector, penalidade_turnover):
    """
    Minimiza: (-Sharpe) + (Lambda * Mudança_Pesos^2)
    """
    # 1. Negativo do Sharpe (queremos maximizar o Sharpe, logo minimizamos o negativo)
    neg_sharpe = -calculate_sharpe_ratio(weights, mean_returns, cov_matrix, RISK_FREE_RATE)
    
    # 2. Penalidade de Turnover (Custo de Troca)
    # Quanto mais os pesos mudam em relação a ontem (w_prev), maior a penalidade.
    weight_difference = weights - w_prev_vector
    turnover_penalty_term = penalidade_turnover * np.sum(weight_difference**2)
    
    return neg_sharpe + turnover_penalty_term

# --- FUNÇÃO PRINCIPAL ---

def optimize_markowitz(daily_returns: pd.DataFrame, selected_assets: list, w_prev_vector: np.ndarray, penalidade_turnover: float):
    """
    Otimização com restrição de Turnover.
    """
    # Preparação
    returns = daily_returns[selected_assets]
    mean_returns = returns.mean()
    cov_matrix = returns.cov()
    num_assets = len(selected_assets)
    
    # Configuração do Otimizador
    constraints = ({'type': 'eq', 'fun': lambda weights: np.sum(weights) - 1})
    bounds = tuple((0, 1) for _ in range(num_assets)) 
    initial_weights = np.array([1/num_assets] * num_assets)
    
    # Execução (Passando os argumentos extras para a função objetivo)
    result = minimize(
        fun=regularized_objective_function,
        x0=initial_weights,
        args=(mean_returns, cov_matrix, w_prev_vector, penalidade_turnover),
        method='SLSQP',
        bounds=bounds,
        constraints=constraints,
        tol=1e-6
    )

    if result.success:
        weights = pd.Series(result.x, index=selected_assets)
        return weights / weights.sum() # Normalização final
    else:
        # Fallback para pesos iguais se falhar
        return pd.Series(1/num_assets, index=selected_assets)