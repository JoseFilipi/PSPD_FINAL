import grpc
import forca_pb2
import forca_pb2_grpc
import threading
import queue
import time

# Esta função será executada em uma thread separada para escutar
# as mensagens que vêm do servidor. (NENHUMA MUDANÇA AQUI)
def listen_for_messages(response_iterator):
    print("Listener iniciado. Aguardando mensagens do bot de dicas...")
    try:
        for response in response_iterator:
            # Limpa a linha atual e imprime a resposta do bot
            print(f"\r{' ' * 60}\r[Dica Bot]: {response.texto}")
            # Imprime o prompt para o usuário novamente
            print("Seu turno: ", end='', flush=True)
    except grpc.RpcError as e:
        # Ignora o erro CANCELLED que ocorre ao fechar o stream
        if e.code() != grpc.StatusCode.CANCELLED:
            print(f"Erro ao receber mensagem: {e.details()}")

# Gerador que lê de uma fila e envia para o gRPC
def request_generator(request_queue):
    while True:
        # Bloqueia até que um item esteja disponível na fila
        request = request_queue.get()
        if request is None:
            # 'None' é o nosso sinal para parar o gerador e fechar o stream
            print("Gerador de requisições encerrado.")
            break
        yield request

def run_chat():
    channel = grpc.insecure_channel('localhost:50052')
    stub = forca_pb2_grpc.DicasStub(channel)

    # Cria uma fila para colocar as mensagens do usuário
    request_queue = queue.Queue()

    game_id = "jogo-teste-dicas"
    masked_word = "C_M_P_T_D_R" # Exemplo de contexto para o LLM

    print("--- Cliente de Teste para o Chat de Dicas ---")
    print(f"ID do Jogo: {game_id}")
    print(f"Palavra (contexto): {masked_word}")
    print("Digite sua pergunta para o bot de dicas ou 'sair' para terminar.")

    # A chamada gRPC agora recebe o GERADOR como argumento
    response_iterator = stub.ChatDicas(request_generator(request_queue))

    # Inicia a thread que fica escutando as respostas do servidor
    listener_thread = threading.Thread(
        target=listen_for_messages,
        args=(response_iterator,)
    )
    listener_thread.daemon = True
    listener_thread.start()

    # Loop principal para ler o input do usuário e colocar na fila
    while True:
        try:
            prompt = input("Seu turno: ")
            if prompt.lower() == 'sair':
                # Envia o sinal 'None' para a fila para encerrar o gerador
                request_queue.put(None)
                break
            
            request = forca_pb2.MensagemChat(
                id_jogo=game_id,
                autor="jogador",
                texto=prompt,
                palavra_mascarada=masked_word
            )
            
            # Coloca a requisição na fila para ser enviada pelo gerador
            request_queue.put(request)

        except (KeyboardInterrupt, EOFError):
            request_queue.put(None) # Garante o encerramento limpo
            break
    
    # Pequena espera para as mensagens finais serem processadas
    time.sleep(1)
    channel.close()
    print("\nChat encerrado.")

if __name__ == '__main__':
    run_chat()