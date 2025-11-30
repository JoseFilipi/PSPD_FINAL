from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_socketio import SocketIO, emit
import grpc
import threading
import queue # Importa a biblioteca de filas
import socket # Adicione no topo

import forca_pb2
import forca_pb2_grpc

# --- Configuração Inicial ---
app = Flask(__name__)
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*")

# --- Canais gRPC e Stubs ---
channel_a = grpc.insecure_channel('10.96.100.10:50051')
stub_forca = forca_pb2_grpc.ForcaStub(channel_a)

channel_b = grpc.insecure_channel('10.96.100.11:50052')
stub_dicas = forca_pb2_grpc.DicasStub(channel_b)

active_chats = {}
STATUS_MAP = ["JOGO_INDEFINIDO", "JOGANDO", "VITORIA", "DERROTA"]
game_secrets = {}


@app.route('/jogo/novo', methods=['POST'])
def novo_jogo():
    print("Recebida requisicao para /jogo/novo")
    try:
        response = stub_forca.IniciarJogo(forca_pb2.PedidoNovoJogo())
        combined_id = response.id_jogo
        game_id, secret_word = combined_id.split('#', 1)

        # Armazena a palavra secreta no cache
        game_secrets[game_id] = secret_word
        return jsonify({
            "id_jogo": game_id, "palavra_mascarada": response.palavra_mascarada,
            "tentativas_restantes": response.tentativas_restantes, "status": STATUS_MAP[response.status],
            "letras_erradas": response.letras_erradas
        })
    except grpc.RpcError as e:
        return jsonify({"error": e.details()}), 500

@app.route('/jogo/adivinhar', methods=['POST'])
def adivinhar_letra():
    data = request.get_json()
    try:
        req = forca_pb2.LetraAdivinhada(id_jogo=data['id_jogo'], letra=data['letra'])
        response = stub_forca.AdivinharLetra(req)
        return jsonify({
            "id_jogo": response.id_jogo, "palavra_mascarada": response.palavra_mascarada,
            "tentativas_restantes": response.tentativas_restantes, "status": STATUS_MAP[response.status],
            "letras_erradas": response.letras_erradas
        })
    except grpc.RpcError as e:
        return jsonify({"error": e.details()}), 500

@app.route('/jogo/finalizar', methods=['POST'])
def finalizar_jogo():
    """Finaliza um jogo específico"""
    data = request.get_json()
    game_id = data.get('id_jogo')
    if game_id:
        print(f"Finalizando jogo: {game_id}")
        # Aqui poderíamos notificar o servidor A, mas por simplicidade
        # vamos apenas retornar sucesso
        return jsonify({"success": True, "message": f"Jogo {game_id} finalizado"})
    return jsonify({"error": "ID do jogo não fornecido"}), 400




# --- Lógica do Chat gRPC e Socket.IO ---

def grpc_request_generator(q):
    """Gerador que consome itens de uma fila para enviar ao gRPC."""
    while True:
        request_proto = q.get()
        if request_proto is None:
            break
        yield request_proto

def grpc_listener(response_iterator, sid):
    """Thread que escuta respostas do gRPC e as envia para o cliente via Socket.IO."""
    print(f"[{sid}] Thread listener gRPC iniciada.")
    try:
        for response in response_iterator:
            socketio.emit('chat_response', {'autor': response.autor, 'texto': response.texto}, room=sid)
    except grpc.RpcError as e:
        if e.code() != grpc.StatusCode.CANCELLED:
            print(f"[{sid}] Erro no stream gRPC: {e.details()}")
    finally:
        print(f"[{sid}] Thread listener gRPC encerrada.")

@socketio.on('connect')
def handle_connect():
    """Chamado quando um cliente (frontend) se conecta via WebSocket."""
    sid = request.sid
    print(f"Cliente conectado: {sid}")
    
    # Cria uma fila exclusiva para este novo cliente
    request_queue = queue.Queue()
    active_chats[sid] = request_queue

    # Inicia o stream gRPC, alimentado pelo nosso gerador que lê da fila
    response_iterator = stub_dicas.ChatDicas(grpc_request_generator(request_queue))

    # Inicia a thread de background para escutar as respostas do gRPC
    threading.Thread(target=grpc_listener, args=(response_iterator, sid), daemon=True).start()

@socketio.on('chat_message')
def handle_chat_message(data):
    sid = request.sid
    print(f"[{sid}] Mensagem recebida do cliente: {data}")
    
    request_queue = active_chats.get(sid)
    game_id = data['id_jogo']
    secret_word = game_secrets.get(game_id, '')

    if request_queue:
        # O TRUQUE: Combina o id e a palavra secreta para enviar ao Servidor B
        combined_id_for_server_b = f"{game_id}#{secret_word}"
        
        request_proto = forca_pb2.MensagemChat(
            id_jogo=combined_id_for_server_b, # Envia a string combinada
            autor='jogador',
            texto=data['texto'],
            palavra_mascarada=data['palavra_mascarada']
        )
        request_queue.put(request_proto)

@socketio.on('disconnect')
def handle_disconnect():
    """Chamado quando um cliente se desconecta."""
    sid = request.sid
    print(f"Cliente desconectado: {sid}")
    
    # Encerra o stream gRPC e remove do dicionário
    request_queue = active_chats.pop(sid, None)
    if request_queue:
        # Coloca 'None' na fila para sinalizar o fim do gerador e fechar o stream gRPC
        request_queue.put(None)

# --- Funcionalidade de Espectador ---

@socketio.on('espectador_conectar')
def handle_espectador_conectar(data):
    """Conecta um espectador a um jogo específico"""
    sid = request.sid
    game_id = data['id_jogo']
    print(f"Espectador {sid} conectou para assistir o jogo: {game_id}")
    
    # Inicia uma thread para acompanhar o jogo via gRPC streaming
    threading.Thread(target=acompanhar_jogo_thread, args=(sid, game_id), daemon=True).start()

def acompanhar_jogo_thread(sid, game_id):
    """Thread que acompanha um jogo via gRPC streaming e envia updates via WebSocket"""
    try:
        req = forca_pb2.PedidoJogo(id_jogo=game_id)
        response_stream = stub_forca.AcompanharJogo(req)
        
        for update in response_stream:
            # Envia o update do jogo para o espectador via WebSocket
            socketio.emit('jogo_update', {
                'id_jogo': update.id_jogo,
                'palavra_mascarada': update.palavra_mascarada,
                'tentativas_restantes': update.tentativas_restantes,
                'letras_erradas': update.letras_erradas,
                'status': STATUS_MAP[update.status]
            }, room=sid)
            
            # Se o jogo terminou, para o streaming
            if update.status != 1:  # 1 = JOGANDO
                break
                
    except grpc.RpcError as e:
        print(f"Erro no streaming do jogo {game_id}: {e.details()}")
        socketio.emit('espectador_erro', {'erro': 'Jogo não encontrado ou erro de conexão'}, room=sid)
    except Exception as e:
        print(f"Erro inesperado no espectador {sid}: {e}")
    finally:
        print(f"Espectador {sid} desconectou do jogo {game_id}")

# --- Execução do Servidor ---
if __name__ == '__main__':
    socketio.run(app, host='0.0.0.0', port=8080, debug=True, allow_unsafe_werkzeug=True)