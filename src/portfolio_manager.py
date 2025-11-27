# src/portfolio_manager.py (CORRIGIDO)

import numpy as np

def perform_daily_rebalance(current_quantities, prices_t, target_weights_dict, transaction_cost, current_patrimony):
    """
    Executa o rebalanceamento diário da carteira, calcula o turnover e os custos.
    
    FIX: Usa 'current_patrimony' como base de alocação para garantir que o 
    capital inicial (100% cash) seja investido no Dia 1.
    """
    
    # Lista de todos os ativos no universo
    all_tickers = list(current_quantities.keys())
    
    # Valores atuais das posições em moeda (R$)
    position_values = {
        ticker: current_quantities[ticker] * prices_t.get(ticker, 0)
        for ticker in all_tickers
    }
    
    # O valor das posições (total_market_value_positions) será 0 no Dia 1
    total_market_value_positions = sum(position_values.values())
    
    # 1. Definir o CAPITAL BASE para Alocação
    # Usamos o 'current_patrimony' passado pelo backtest, que é o capital total 
    # disponível (incluindo o cash a ser alocado no Dia 1).
    allocation_base = current_patrimony 
    
    if allocation_base <= 0:
        return current_quantities, 0.0, 0.0

    # 2. Calcular Turnover e Custos
    
    cash_flow_needed = 0.0 # Valor absoluto de compras e vendas necessárias
    
    # Calcular os valores alvo em moeda (R$) usando o CAPITAL BASE
    target_values = {
        ticker: target_weights_dict.get(ticker, 0.0) * allocation_base
        for ticker in all_tickers
    }

    for ticker in all_tickers:
        # No Dia 1, valor_atual é 0, então valor_necessario = valor_alvo (compra total)
        valor_atual = position_values[ticker]
        valor_alvo = target_values.get(ticker, 0.0) 
        
        valor_necessario = valor_alvo - valor_atual
        cash_flow_needed += abs(valor_necessario)
        
    # Turnover Ratio: Volume total de movimento dividido pelo CAPITAL BASE.
    turnover_ratio = cash_flow_needed / allocation_base
    
    # Custo Total em Moeda: Turnover * Custo por Transação (ida e volta)
    total_cost_incurred = turnover_ratio * allocation_base * transaction_cost
    
    # 3. Executar o Rebalanceamento (Calcular Novas Quantidades)
    
    new_quantities = {}
    
    # Distribuir o patrimônio alvo, subtraindo o custo proporcionalmente
    patrimony_after_cost = allocation_base - total_cost_incurred
    
    for ticker in all_tickers:
        target_weight = target_weights_dict.get(ticker, 0.0)
        
        if target_weight > 0 and prices_t.get(ticker, 0) > 0:
            # Novo valor em moeda (ajustado pelo custo)
            new_value = target_weight * patrimony_after_cost
            
            # Nova quantidade (Quantidade = Valor / Preço)
            new_quantities[ticker] = new_value / prices_t[ticker]
        else:
            # Vender tudo, quantidade alvo é zero (ou ativo não selecionado)
            new_quantities[ticker] = 0.0
            
    return new_quantities, total_cost_incurred, turnover_ratio