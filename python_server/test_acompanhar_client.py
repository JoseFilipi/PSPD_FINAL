import grpc
import requests # Precisaremos desta biblioteca: pip install requests
import threading
import time

import forca_pb2
import forca_pb2_grpc

def watch_game(stub, game_id):
    """Esta função escuta o stream de atualizações do jogo."""
    print(f"\n--- [Espectador] Conectado ao jogo {game_id}. Aguardando atualizações... ---\n")
    try:
        request = forca_pb2.PedidoJogo(id_jogo=game_id)
        stream = stub.AcompanharJogo(request)
        
        for update in stream:
            status = ["JOGANDO", "VITORIA", "DERROTA"][update.status]
            print(f"--- [UPDATE RECEBIDO] ---")
            print(f"  Palavra: {update.palavra_mascarada}")
            print(f"  Erradas: {update.letras_erradas}")
            print(f"  Status: {status}")
            print(f"-------------------------\n")

    except grpc.RpcError as e:
        print(f"[Espectador] Erro no stream: {e.details()}")
    finally:
        print("[Espectador] Stream encerrado.")

def play_game(game_id):
    """Esta função simula um jogador adivinhando letras."""
    time.sleep(2) # Espera o espectador conectar
    
    letras_para_adivinhar = ['A', 'E', 'I', 'X', 'O']
    for letra in letras_para_adivinhar:
        print(f"[Jogador] Adivinhando a letra: '{letra}'")
        requests.post(
            'http://localhost:8080/jogo/adivinhar',
            json={'id_jogo': game_id, 'letra': letra}
        )
        time.sleep(3) # Pausa entre os palpites

def main():
    # Passo 1: Iniciar um novo jogo via API REST para obter um ID válido
    print("[Setup] Criando um novo jogo...")
    response = requests.post('http://localhost:8080/jogo/novo')
    game_data = response.json()
    game_id = game_data['id_jogo']
    print(f"[Setup] Jogo criado com ID: {game_id}")

    # Conecta-se diretamente ao Servidor A (forca_server)
    channel = grpc.insecure_channel('localhost:50051')
    stub = forca_pb2_grpc.ForcaStub(channel)

    # Inicia a thread do espectador
    watcher_thread = threading.Thread(target=watch_game, args=(stub, game_id))
    watcher_thread.start()

    # Inicia a "simulação" do jogador no fluxo principal
    play_game(game_id)

    watcher_thread.join()
    print("Simulação terminada.")

if __name__ == '__main__':
    main()