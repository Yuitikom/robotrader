# Projeto Final: Sistema de Backtest Automatizado Markowitz

Este projeto implementa um motor de backtest para uma estratégia de otimização de portfólio Mean-Variance Optimization (Markowitz), combinado com filtros de seleção de ativos baseados em indicadores técnicos do pandas-ta. O sistema avalia a performance em um universo de 20 ativos (Ações + Criptomoedas).

##  Estrutura de Diretórios

O projeto segue a estrutura padrão modular:

* **`src/`**: Contém todo o código-fonte (`.py`) dos módulos (Coleta, Indicadores, Otimização, Motor, Métricas, Dashboard).
* **`data/`**: Contém os dados brutos e os resultados (`.csv` e `.pkl`) gerados durante a execução.
* **`requirements.txt`**: Lista todas as dependências necessárias para replicar o ambiente.
* **`run_all.py`**: Script mestre para executar toda a pipeline em sequência.

## Guia de Execução

Siga os passos abaixo para instalar as dependências e executar o projeto:

### 1. Instalação de Dependências

Certifique-se de estar na pasta raiz do projeto e use o `pip` para instalar todas as bibliotecas necessárias:

```bash
pip install -r requirements.txt

### 2. Execução da Pipeline Completa
O script run_all.py irá automaticamente: coletar dados, calcular indicadores, rodar o backtest e iniciar o dashboard Streamlit.

Bash

python run_all.py

###3. Visualização (Manual)
Caso o Streamlit não abra automaticamente, você pode iniciá-lo manualmente:

Bash

streamlit run src/app.py