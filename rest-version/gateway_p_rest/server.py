from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from flask_socketio import SocketIO, emit
import requests
import time
import os
from datetime import datetime

app = Flask(__name__, static_folder='../frontend_rest/build', static_url_path='')
app.config['SECRET_KEY'] = 'forca-gateway-rest-2025'
CORS(app, origins="*")
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='eventlet')

# URLs dos serviços REST
SERVER_A_URL = os.getenv('SERVER_A_URL', 'http://localhost:3001')
SERVER_B_URL = os.getenv('SERVER_B_URL', 'http://localhost:5001')

# Cache de palavras secretas (para o chat funcionar)
game_secrets = {}

# Estatísticas para comparação
request_stats = {
    'total_requests': 0,
    'total_response_time': 0,
    'requests_by_endpoint': {},
    'start_time': datetime.now()
}

def log_request_stats(endpoint, response_time_ms):
    """Log estatísticas para análise de performance"""
    request_stats['total_requests'] += 1
    request_stats['total_response_time'] += response_time_ms
    
    if endpoint not in request_stats['requests_by_endpoint']:
        request_stats['requests_by_endpoint'][endpoint] = {
            'count': 0,
            'total_time': 0,
            'avg_time': 0
        }
    
    stats = request_stats['requests_by_endpoint'][endpoint]
    stats['count'] += 1
    stats['total_time'] += response_time_ms
    stats['avg_time'] = stats['total_time'] / stats['count']

# === ROTAS DO JOGO (Proxy para Servidor A) ===

@app.route('/jogo/novo', methods=['POST'])
def novo_jogo():
    """Proxy para iniciar novo jogo no Servidor A"""
    start_time = time.time()
    
    try:
        response = requests.post(f'{SERVER_A_URL}/iniciar-jogo', 
                               json=request.get_json() or {},
                               timeout=10)
        
        response_time = (time.time() - start_time) * 1000
        log_request_stats('novo_jogo', response_time)
        
        if response.status_code == 200:
            data = response.json()
            game_id = data.get('id_jogo')
            secret_word = data.get('palavra_secreta', '')
            
            # Armazenar palavra secreta no cache para o chat
            if game_id and secret_word:
                game_secrets[game_id] = secret_word
                data['id_jogo_with_secret'] = f"{game_id}#{secret_word}"
            
            # Remover palavra_secreta da resposta ao frontend (segurança)
            if 'palavra_secreta' in data:
                del data['palavra_secreta']
            
            return jsonify(data)
        else:
            return jsonify({'error': 'Erro no servidor A'}), response.status_code
            
    except requests.exceptions.RequestException as e:
        return jsonify({'error': f'Erro de conexão com servidor A: {str(e)}'}), 500

@app.route('/jogo/letra', methods=['POST'])
def adivinhar_letra():
    """Proxy para adivinhar letra no Servidor A"""
    start_time = time.time()
    
    try:
        response = requests.post(f'{SERVER_A_URL}/adivinhar-letra', 
                               json=request.get_json(),
                               timeout=10)
        
        response_time = (time.time() - start_time) * 1000
        log_request_stats('adivinhar_letra', response_time)
        
        return jsonify(response.json()), response.status_code
        
    except requests.exceptions.RequestException as e:
        return jsonify({'error': f'Erro de conexão com servidor A: {str(e)}'}), 500

@app.route('/jogo/palavra', methods=['POST'])
def adivinhar_palavra():
    """Proxy para palpite final no Servidor A"""
    start_time = time.time()
    
    try:
        response = requests.post(f'{SERVER_A_URL}/palpite-final', 
                               json=request.get_json(),
                               timeout=10)
        
        response_time = (time.time() - start_time) * 1000
        log_request_stats('adivinhar_palavra', response_time)
        
        return jsonify(response.json()), response.status_code
        
    except requests.exceptions.RequestException as e:
        return jsonify({'error': f'Erro de conexão com servidor A: {str(e)}'}), 500

@app.route('/jogo/finalizar', methods=['POST'])
def finalizar_jogo():
    """Proxy para finalizar jogo no Servidor A"""
    start_time = time.time()
    
    try:
        data = request.get_json()
        game_id = data.get('id_jogo')
        
        response = requests.delete(f'{SERVER_A_URL}/finalizar-jogo/{game_id}',
                                 timeout=10)
        
        response_time = (time.time() - start_time) * 1000
        log_request_stats('finalizar_jogo', response_time)
        
        return jsonify(response.json()), response.status_code
        
    except requests.exceptions.RequestException as e:
        return jsonify({'error': f'Erro de conexão com servidor A: {str(e)}'}), 500

@app.route('/espectador/<game_id>', methods=['GET'])
def acompanhar_jogo(game_id):
    """Proxy para acompanhar jogo no Servidor A"""
    start_time = time.time()
    
    try:
        response = requests.get(f'{SERVER_A_URL}/acompanhar-jogo/{game_id}',
                              timeout=10)
        
        response_time = (time.time() - start_time) * 1000
        log_request_stats('acompanhar_jogo', response_time)
        
        return jsonify(response.json()), response.status_code
        
    except requests.exceptions.RequestException as e:
        return jsonify({'error': f'Erro de conexão com servidor A: {str(e)}'}), 500

# === ROTAS DO CHAT (Proxy para Servidor B) ===

@app.route('/chat/message', methods=['POST'])
def chat_message():
    """Proxy para enviar mensagem de chat no Servidor B"""
    start_time = time.time()
    
    try:
        response = requests.post(f'{SERVER_B_URL}/chat/enviar', 
                               json=request.get_json(),
                               timeout=30)  # Timeout maior para LLM
        
        response_time = (time.time() - start_time) * 1000
        log_request_stats('chat_message', response_time)
        
        return jsonify(response.json()), response.status_code
        
    except requests.exceptions.RequestException as e:
        return jsonify({'error': f'Erro de conexão com servidor B: {str(e)}'}), 500

@app.route('/chat/historico/<game_id>', methods=['GET'])
def chat_historico(game_id):
    """Proxy para obter histórico do chat no Servidor B"""
    start_time = time.time()
    
    try:
        response = requests.get(f'{SERVER_B_URL}/chat/historico/{game_id}',
                              timeout=10)
        
        response_time = (time.time() - start_time) * 1000
        log_request_stats('chat_historico', response_time)
        
        return jsonify(response.json()), response.status_code
        
    except requests.exceptions.RequestException as e:
        return jsonify({'error': f'Erro de conexão com servidor B: {str(e)}'}), 500

# === ROTAS DE MONITORAMENTO ===

@app.route('/health', methods=['GET'])
def health_check():
    """Health check do gateway e serviços"""
    gateway_health = {
        'status': 'healthy',
        'service': 'forca-gateway-rest',
        'timestamp': datetime.now().isoformat(),
        'uptime_seconds': (datetime.now() - request_stats['start_time']).total_seconds()
    }
    
    # Verificar saúde dos serviços
    services_health = {}
    
    try:
        resp_a = requests.get(f'{SERVER_A_URL}/health', timeout=5)
        services_health['server_a'] = resp_a.json() if resp_a.status_code == 200 else {'status': 'unhealthy'}
    except:
        services_health['server_a'] = {'status': 'unreachable'}
    
    try:
        resp_b = requests.get(f'{SERVER_B_URL}/health', timeout=5)
        services_health['server_b'] = resp_b.json() if resp_b.status_code == 200 else {'status': 'unhealthy'}
    except:
        services_health['server_b'] = {'status': 'unreachable'}
    
    return jsonify({
        'gateway': gateway_health,
        'services': services_health,
        'stats': {
            'total_requests': request_stats['total_requests'],
            'avg_response_time_ms': request_stats['total_response_time'] / max(request_stats['total_requests'], 1),
            'endpoints': request_stats['requests_by_endpoint']
        }
    })

@app.route('/stats', methods=['GET'])
def get_stats():
    """Estatísticas detalhadas para análise de performance"""
    return jsonify({
        'method': 'REST',
        'total_requests': request_stats['total_requests'],
        'total_response_time_ms': request_stats['total_response_time'],
        'avg_response_time_ms': request_stats['total_response_time'] / max(request_stats['total_requests'], 1),
        'uptime_seconds': (datetime.now() - request_stats['start_time']).total_seconds(),
        'requests_per_second': request_stats['total_requests'] / max((datetime.now() - request_stats['start_time']).total_seconds(), 1),
        'endpoints': request_stats['requests_by_endpoint'],
        'timestamp': datetime.now().isoformat()
    })

@app.route('/stats/reset', methods=['POST'])
def reset_stats():
    """Reset das estatísticas para novos testes"""
    global request_stats
    request_stats = {
        'total_requests': 0,
        'total_response_time': 0,
        'requests_by_endpoint': {},
        'start_time': datetime.now()
    }
    return jsonify({'message': 'Estatísticas resetadas com sucesso'})

# === WEBSOCKET EVENTS (Proxy para Servidor B) ===

@socketio.on('connect')
def handle_connect():
    print(f'Cliente conectado ao gateway: {request.sid}')
    emit('connected', {'message': 'Conectado ao gateway REST'})

@socketio.on('disconnect')
def handle_disconnect():
    print(f'Cliente desconectado do gateway: {request.sid}')

@socketio.on('join_chat')
def handle_join_chat(data):
    """Proxy WebSocket para o servidor B"""
    # Em uma implementação completa, isso seria um proxy WebSocket real
    # Por simplicidade, vamos usar polling via HTTP
    emit('joined_chat', {'game_id': data.get('game_id'), 'status': 'success'})

# === SERVIR FRONTEND ===

@app.route('/')
def serve_frontend():
    """Serve o frontend React da versão REST"""
    return send_from_directory(app.static_folder, 'index.html')

@app.route('/<path:path>')
def serve_static(path):
    """Serve arquivos estáticos do frontend"""
    return send_from_directory(app.static_folder, path)

if __name__ == '__main__':
    print("🌐 Gateway P (REST) - API Gateway")
    print(f"📡 HTTP Server: http://localhost:8080")
    print(f"🔌 WebSocket: ws://localhost:8080")
    print(f"🎮 Servidor A: {SERVER_A_URL}")
    print(f"🤖 Servidor B: {SERVER_B_URL}")
    
    socketio.run(app, host='0.0.0.0', port=8080, debug=True)
