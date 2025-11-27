# src/backtest_engine.py

import pandas as pd
import numpy as np
import pickle
import sys
from pathlib import Path
from tqdm import tqdm

# --- Configuração de Path ---
project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.append(str(project_root))

from src.selection import select_eligible_assets
from src.markowitz_optimizer import optimize_markowitz 
from src.portfolio_manager import perform_daily_rebalance

def run_backtest(capital_inicial, janela_rolling, k_max_ativos, penalidade_turnover, start_date=None, end_date=None):
    """
    Executa a simulação Markowitz com filtro de datas e registro de ativos.
    """
    CUSTO_TRANSACAO_CONTABIL = 0.001 
    
    print(f"--- 🧠 INICIANDO BACKTEST (Lambda={penalidade_turnover}) ---")
    
    try:
        data_path = project_root / 'data'
        close_prices = pd.read_csv(data_path / 'raw' / 'close_prices_1d.csv', index_col=0, parse_dates=True)
        with open(data_path / 'processed' / 'analyzed_data_1d.pkl', 'rb') as f:
            analyzed_data_1d = pickle.load(f)
    except FileNotFoundError as e:
        print(f"🚨 Erro: Arquivos não encontrados ({e}).")
        return None

    all_dates = close_prices.index
    
    # --- Lógica de Filtro de Datas ---
    min_start_index = janela_rolling
    
    # Determina índice de início
    if start_date:
        start_loc = all_dates.searchsorted(pd.Timestamp(start_date))
        loop_start_index = max(min_start_index, start_loc)
    else:
        loop_start_index = min_start_index

    # Determina índice de fim
    if end_date:
        end_loc = all_dates.searchsorted(pd.Timestamp(end_date), side='right')
        loop_end_index = min(len(all_dates), end_loc)
    else:
        loop_end_index = len(all_dates)

    if loop_start_index >= loop_end_index:
        return None

    # Inicialização
    results = pd.DataFrame(index=all_dates[loop_start_index:loop_end_index], 
                           columns=['Patrimonio', 'RetornoDiario', 'Turnover', 'NumAtivos', 'Ativos'])
    
    patrimonio_atual = capital_inicial
    posicoes_quantidades = {ticker: 0.0 for ticker in close_prices.columns}
    w_prev = pd.Series(0.0, index=close_prices.columns)
    
    # Loop Rolling
    loop_range = range(loop_start_index, loop_end_index)
    
    for i in tqdm(loop_range, desc="Dias"):
        current_date = all_dates[i]
        start_est = all_dates[i - janela_rolling]
        end_est = all_dates[i - 1]
        
        # A. Seleção
        try:
            elegiveis = select_eligible_assets(analyzed_data_1d, str(current_date.date()), k_max_ativos)
        except Exception:
            elegiveis = []

        # Preços de hoje
        try:
            prices_today = close_prices.loc[current_date]
        except KeyError:
            continue 

        # B. Valorização
        valor_ativos_hoje = sum(posicoes_quantidades[t] * prices_today.get(t, 0) for t in posicoes_quantidades)
        is_invested = any(q > 0 for q in posicoes_quantidades.values())
        novo_patrimonio_bruto = valor_ativos_hoje if is_invested else patrimonio_atual

        if patrimonio_atual > 0:
            retorno_diario = (novo_patrimonio_bruto / patrimonio_atual) - 1
        else:
            retorno_diario = 0.0
            
        patrimonio_atual = novo_patrimonio_bruto

        # C. Otimização
        if not elegiveis:
            w_optimal_dict = {t: 0.0 for t in close_prices.columns}
            w_prev = pd.Series(0.0, index=close_prices.columns)
        else:
            close_window = close_prices.loc[start_est:end_est, elegiveis]
            daily_returns_window = np.log(close_window / close_window.shift(1)).dropna()
            
            if daily_returns_window.empty:
                continue

            w_prev_aligned = w_prev.reindex(elegiveis, fill_value=0.0).values
            
            w_optimal_series = optimize_markowitz(
                daily_returns=daily_returns_window,
                selected_assets=elegiveis,
                w_prev_vector=w_prev_aligned,
                penalidade_turnover=penalidade_turnover
            )
            w_optimal_dict = w_optimal_series.to_dict()
            
            w_prev = pd.Series(0.0, index=close_prices.columns)
            for t, w in w_optimal_dict.items():
                w_prev[t] = w

        # D. Rebalanceamento
        new_quantities, cost_incurred, turnover = perform_daily_rebalance(
            posicoes_quantidades, prices_today, w_optimal_dict, CUSTO_TRANSACAO_CONTABIL, patrimonio_atual
        )
        
        posicoes_quantidades = new_quantities 
        patrimonio_atual -= cost_incurred 
        
        # Registro Detalhado
        if current_date in results.index:
            results.loc[current_date, 'Turnover'] = turnover
            
            # Salva quais ativos estão na carteira (peso > 0.01%)
            ativos_ativos = [t for t, w in w_optimal_dict.items() if w > 0.0001]
            results.loc[current_date, 'NumAtivos'] = len(ativos_ativos)
            results.loc[current_date, 'Ativos'] = ", ".join(ativos_ativos) # Salva os nomes
            
            results.loc[current_date, 'Patrimonio'] = patrimonio_atual
            results.loc[current_date, 'RetornoDiario'] = retorno_diario

    results = results.dropna(subset=['Patrimonio']).copy()
    
    try:
        RESULTS_DIR = project_root / 'data' / 'results'
        RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        results.to_csv(RESULTS_DIR / 'final_backtest_results.csv')
    except Exception:
        pass

    return results