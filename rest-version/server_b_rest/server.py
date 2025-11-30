from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_socketio import SocketIO, emit, join_room, leave_room
import time
import requests
import threading
from datetime import datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = 'forca-dicas-rest-2025'
CORS(app, origins="*")
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='eventlet')

# Armazenar conversas ativas (simula bidirectional streaming)
active_chats = {}  # game_id -> list of messages
chat_connections = {}  # game_id -> list of socket_ids

# MESMA API OLLAMA DO C++
def get_ollama_hint(user_prompt, masked_word, secret_word):
    """Chama a mesma API Ollama que o servidor gRPC usa"""
    ollama_url = "https://ollama.ailab.unb.br/api/gpt-oss/generate"
    api_key = "e8b6d8e0f47f3e02c6a10d38c1d67415"
    
    # MESMO PROMPT DO C++
    full_prompt = f"Voce eh um assistente para um jogo da forca. A palavra secreta eh '{secret_word}' e o estado atual que o jogador ve eh '{masked_word}'. O jogador pediu: '{user_prompt}'. De uma dica curta e util sem revelar letras que ainda nao foram descobertas."
    
    request_body = {
        "model": "gpt-oss:120b",
        "prompt": full_prompt,
        "stream": False
    }
    
    headers = {
        "Content-Type": "application/json",
        "apikey": api_key
    }
    
    try:
        response = requests.post(ollama_url, json=request_body, headers=headers, timeout=30)
        
        if response.status_code == 200:
            response_json = response.json()
            if "response" in response_json:
                return response_json["response"]
            else:
                return "Não consegui extrair a resposta do JSON."
        else:
            print(f"Erro na API Ollama. Status: {response.status_code} Corpo: {response.text}")
            return "Desculpe, estou com problemas para gerar uma dica agora."
            
    except Exception as e:
        print(f"Exceção ao chamar a API: {e}")
        return "Erro de conexão ao tentar gerar a dica."

def gerar_dica_inteligente(palavra_mascarada, letras_erradas, tentativas_restantes):
    """Gera dicas baseadas no contexto do jogo"""
    
    # Tentar identificar a palavra baseada no padrão
    palavra_possivel = None
    for palavra, dicas in DICAS_CONTEXTUAIS.items():
        if len(palavra) == len(palavra_mascarada.replace(' ', '')):
            # Verificar se o padrão bate
            match = True
            j = 0
            for i, char in enumerate(palavra):
                if j < len(palavra_mascarada) and palavra_mascarada[j] != ' ':
                    if palavra_mascarada[j] != '_' and palavra_mascarada[j] != char:
                        match = False
                        break
                    j += 1
                elif j < len(palavra_mascarada) and palavra_mascarada[j] == ' ':
                    j += 1
                    if j < len(palavra_mascarada) and palavra_mascarada[j] != '_' and palavra_mascarada[j] != char:
                        match = False
                        break
                    j += 1
            
            if match:
                palavra_possivel = palavra
                break
    
    # Gerar dica baseada no contexto
    if palavra_possivel and palavra_possivel in DICAS_CONTEXTUAIS:
        dicas_disponiveis = DICAS_CONTEXTUAIS[palavra_possivel]
        dica = random.choice(dicas_disponiveis)
    else:
        # Dicas genéricas baseadas no estado do jogo
        if tentativas_restantes > 5:
            dicas_genericas = [
                "Pense em termos da área de tecnologia",
                "Esta palavra é comum na programação",
                "Tente as vogais primeiro: A, E, I, O, U"
            ]
        elif tentativas_restantes > 2:
            dicas_genericas = [
                "Concentre-se nas consoantes mais comuns: R, S, T, N",
                "A palavra tem relação com computação",
                "Pense em conceitos que você usa no dia a dia"
            ]
        else:
            dicas_genericas = [
                "Cuidado! Poucas tentativas restantes",
                "Analise bem o padrão das letras já descobertas",
                "Pense em palavras técnicas da área de TI"
            ]
        
        dica = random.choice(dicas_genericas)
    
    return dica

@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'healthy',
        'service': 'forca-server-b-rest',
        'active_chats': len(active_chats),
        'timestamp': datetime.now().isoformat()
    })

@app.route('/chat/iniciar', methods=['POST'])
def iniciar_chat():
    """Inicia uma nova sessão de chat para um jogo"""
    data = request.get_json()
    game_id = data.get('id_jogo')
    
    if not game_id:
        return jsonify({'error': 'id_jogo é obrigatório'}), 400
    
    if game_id not in active_chats:
        active_chats[game_id] = []
        chat_connections[game_id] = []
    
    # Mensagem de boas-vindas
    welcome_message = {
        'id_jogo': game_id,
        'autor': 'dica_bot',
        'texto': 'Olá! Estou aqui para te ajudar com dicas. Pergunte qualquer coisa sobre a palavra!',
        'timestamp': datetime.now().isoformat(),
        'palavra_mascarada': data.get('palavra_mascarada', '')
    }
    
    active_chats[game_id].append(welcome_message)
    
    return jsonify({
        'message': 'Chat iniciado com sucesso',
        'game_id': game_id,
        'websocket_url': f'ws://localhost:5001',
        'initial_message': welcome_message
    })

@app.route('/chat/enviar', methods=['POST'])
def enviar_mensagem():
    """Envia uma mensagem e recebe resposta do bot (REST equivalent of bidirectional streaming)"""
    start_time = time.time()
    
    data = request.get_json()
    game_id = data.get('id_jogo')
    autor = data.get('autor', 'jogador')
    texto = data.get('texto')
    palavra_mascarada = data.get('palavra_mascarada', '')
    
    if not all([game_id, texto]):
        return jsonify({'error': 'id_jogo e texto são obrigatórios'}), 400
    
    # Extrair palavra secreta do game_id (MESMA LÓGICA DO gRPC)
    secret_word = ""
    if '#' in game_id:
        actual_game_id, secret_word = game_id.split('#', 1)
    else:
        actual_game_id = game_id
    
    # Inicializar chat se não existir
    if actual_game_id not in active_chats:
        active_chats[actual_game_id] = []
    
    # Adicionar mensagem do usuário
    user_message = {
        'id_jogo': actual_game_id,
        'autor': autor,
        'texto': texto,
        'timestamp': datetime.now().isoformat(),
        'palavra_mascarada': palavra_mascarada
    }
    active_chats[actual_game_id].append(user_message)
    
    print(f"Jogador ({actual_game_id}): {texto}")
    
    # Gerar resposta usando MESMA API OLLAMA do C++
    if secret_word:
        dica_texto = get_ollama_hint(texto, palavra_mascarada, secret_word)
    else:
        dica_texto = "Erro: palavra secreta não encontrada no ID do jogo."
    
    bot_message = {
        'id_jogo': actual_game_id,
        'autor': 'dica_bot',
        'texto': dica_texto,
        'timestamp': datetime.now().isoformat(),
        'palavra_mascarada': palavra_mascarada
    }
    active_chats[actual_game_id].append(bot_message)
    
    # Emitir via WebSocket para clientes conectados
    socketio.emit('nova_mensagem', bot_message, room=actual_game_id)
    
    response_time = (time.time() - start_time) * 1000
    
    return jsonify({
        'user_message': user_message,
        'bot_response': bot_message,
        'chat_history': active_chats[actual_game_id][-10:],  # Últimas 10 mensagens
        '_metadata': {
            'response_time_ms': response_time,
            'method': 'REST'
        }
    })

@app.route('/chat/historico/<game_id>', methods=['GET'])
def obter_historico(game_id):
    """Obtém o histórico de mensagens de um chat"""
    if game_id not in active_chats:
        return jsonify({'error': 'Chat não encontrado'}), 404
    
    limit = request.args.get('limit', 50, type=int)
    messages = active_chats[game_id][-limit:]
    
    return jsonify({
        'game_id': game_id,
        'messages': messages,
        'total_messages': len(active_chats[game_id])
    })

@app.route('/chat/finalizar/<game_id>', methods=['DELETE'])
def finalizar_chat(game_id):
    """Finaliza uma sessão de chat"""
    if game_id in active_chats:
        del active_chats[game_id]
    
    if game_id in chat_connections:
        # Notificar clientes conectados
        socketio.emit('chat_finalizado', {'game_id': game_id}, room=game_id)
        del chat_connections[game_id]
    
    return jsonify({'message': 'Chat finalizado com sucesso'})

@app.route('/chats-ativos', methods=['GET'])
def listar_chats_ativos():
    """Lista todos os chats ativos"""
    chats_info = []
    for game_id, messages in active_chats.items():
        chats_info.append({
            'game_id': game_id,
            'total_messages': len(messages),
            'last_activity': messages[-1]['timestamp'] if messages else None,
            'connected_clients': len(chat_connections.get(game_id, []))
        })
    
    return jsonify({
        'active_chats': chats_info,
        'total': len(chats_info)
    })

# === WebSocket Events (para simular bidirectional streaming) ===

@socketio.on('connect')
def handle_connect():
    print(f'Cliente conectado: {request.sid}')
    emit('connected', {'message': 'Conectado ao servidor de dicas'})

@socketio.on('disconnect')
def handle_disconnect():
    print(f'Cliente desconectado: {request.sid}')
    # Remover das salas
    for game_id, connections in chat_connections.items():
        if request.sid in connections:
            connections.remove(request.sid)

@socketio.on('join_chat')
def handle_join_chat(data):
    game_id = data.get('game_id')
    if game_id:
        join_room(game_id)
        
        if game_id not in chat_connections:
            chat_connections[game_id] = []
        
        if request.sid not in chat_connections[game_id]:
            chat_connections[game_id].append(request.sid)
        
        emit('joined_chat', {'game_id': game_id, 'status': 'success'})
        print(f'Cliente {request.sid} entrou no chat {game_id}')

@socketio.on('leave_chat')
def handle_leave_chat(data):
    game_id = data.get('game_id')
    if game_id:
        leave_room(game_id)
        
        if game_id in chat_connections and request.sid in chat_connections[game_id]:
            chat_connections[game_id].remove(request.sid)
        
        emit('left_chat', {'game_id': game_id, 'status': 'success'})
        print(f'Cliente {request.sid} saiu do chat {game_id}')

@socketio.on('send_message')
def handle_send_message(data):
    """Recebe mensagem via WebSocket e processa (bidirectional streaming)"""
    game_id = data.get('id_jogo')
    texto = data.get('texto')
    palavra_mascarada = data.get('palavra_mascarada', '')
    
    if not all([game_id, texto]):
        emit('error', {'message': 'Dados incompletos'})
        return
    
    # Processar mensagem (mesmo código do REST)
    if game_id not in active_chats:
        active_chats[game_id] = []
    
    user_message = {
        'id_jogo': game_id,
        'autor': 'jogador',
        'texto': texto,
        'timestamp': datetime.now().isoformat(),
        'palavra_mascarada': palavra_mascarada
    }
    active_chats[game_id].append(user_message)
    
    # Emitir mensagem do usuário para todos na sala
    emit('nova_mensagem', user_message, room=game_id)
    
    # Gerar resposta do bot
    letras_erradas = data.get('letras_erradas', '')
    tentativas_restantes = data.get('tentativas_restantes', 7)
    
    if 'dica' in texto.lower() or 'ajuda' in texto.lower():
        dica_texto = gerar_dica_inteligente(palavra_mascarada, letras_erradas, tentativas_restantes)
    else:
        respostas = [
            "Interessante! Precisa de uma dica?",
            "Posso te ajudar! Quer uma dica?",
            "Que tal uma dica para te ajudar?"
        ]
        dica_texto = random.choice(respostas)
    
    # Simular delay do processamento
    def send_bot_response():
        time.sleep(1)
        bot_message = {
            'id_jogo': game_id,
            'autor': 'dica_bot',
            'texto': dica_texto,
            'timestamp': datetime.now().isoformat(),
            'palavra_mascarada': palavra_mascarada
        }
        active_chats[game_id].append(bot_message)
        socketio.emit('nova_mensagem', bot_message, room=game_id)
    
    # Executar em thread separada para não bloquear
    threading.Thread(target=send_bot_response).start()

if __name__ == '__main__':
    print("🤖 Servidor B (REST + WebSocket) - Chat de Dicas")
    print("📡 HTTP API: http://localhost:5001")
    print("🔌 WebSocket: ws://localhost:5001")
    
    socketio.run(app, host='0.0.0.0', port=5001, debug=True)
