import subprocess
import os
import sys

# --- CONFIGURAÇÃO ---
# Garante que o diretório raiz esteja correto
current_dir = os.path.dirname(os.path.abspath(__file__))

# --- EXECUTOR DO STREAMLIT ---
def main():
    print("\n--- 🚀 INICIANDO ROBOTRADER ---")
    print("O Dashboard agora controla todo o processo (Coleta -> Indicadores -> Backtest).")
    print("Abrindo interface...")

    # Comando para rodar o Streamlit apontando para src/app.py
    streamlit_cmd = [sys.executable, "-m", "streamlit", "run", "src/app.py"]
    
    try:
        # Executa o Streamlit e aguarda (o usuário interage no navegador)
        subprocess.run(streamlit_cmd, check=True, cwd=current_dir)
        
    except KeyboardInterrupt:
        print("\nEncerrando aplicação...")
        
    except subprocess.CalledProcessError as e:
        print(f"--- ❌ ERRO AO INICIAR STREAMLIT ---")
        print(f"Código de saída: {e.returncode}")
        print("Verifique se o 'streamlit' está instalado no seu ambiente.")
        
    except Exception as e:
        print(f"Erro inesperado: {e}")

if __name__ == "__main__":
    main()