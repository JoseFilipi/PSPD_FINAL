#!/bin/bash

echo "🚀 Iniciando ambas as aplicações para comparação gRPC vs REST"
echo "=================================================="

# Função para verificar se uma porta está em uso
check_port() {
    if lsof -Pi :$1 -sTCP:LISTEN -t >/dev/null ; then
        echo "⚠️  Porta $1 já está em uso"
        return 1
    else
        return 0
    fi
}

# Verificar portas necessárias
echo "🔍 Verificando portas disponíveis..."
PORTS=(3000 3001 5001 8080 8081 50051 50052)
for port in "${PORTS[@]}"; do
    if ! check_port $port; then
        echo "❌ Porta $port está ocupada. Por favor, libere a porta antes de continuar."
        exit 1
    fi
done

echo "✅ Todas as portas estão disponíveis"
echo ""

# Criar diretórios de logs
mkdir -p logs

echo "🎮 Iniciando aplicação gRPC..."
echo "================================"

# Iniciar servidores gRPC em background
echo "📡 Iniciando Servidor A (gRPC) na porta 50051..."
cd server_a && ./forca_server > ../logs/grpc_server_a.log 2>&1 &
GRPC_A_PID=$!

echo "🤖 Iniciando Servidor B (gRPC) na porta 50052..."
cd ../server_b && ./dicas_server > ../logs/grpc_server_b.log 2>&1 &
GRPC_B_PID=$!

echo "🌐 Iniciando Gateway P (gRPC) na porta 8080..."
cd ../python_server && python server.py > ../logs/grpc_gateway.log 2>&1 &
GRPC_P_PID=$!

echo "🖥️  Iniciando Frontend gRPC na porta 3000..."
cd ../frontend && npm start > ../logs/grpc_frontend.log 2>&1 &
GRPC_FRONTEND_PID=$!

echo ""
echo "🌐 Iniciando aplicação REST..."
echo "=============================="

# Iniciar servidores REST em background
echo "📡 Iniciando Servidor A (REST) na porta 3001..."
cd ../rest-version/server_a_rest && ./forca_server_rest > ../../logs/rest_server_a.log 2>&1 &
REST_A_PID=$!

echo "🤖 Iniciando Servidor B (REST) na porta 5001..."
cd ../server_b_rest && python server.py > ../../logs/rest_server_b.log 2>&1 &
REST_B_PID=$!

echo "🌐 Iniciando Gateway P (REST) na porta 8080..."
cd ../gateway_p_rest && python server.py > ../../logs/rest_gateway.log 2>&1 &
REST_P_PID=$!

echo "🖥️  Iniciando Frontend REST na porta 3001..."
cd ../frontend_rest && BROWSER=none PORT=3001 npm start > ../../logs/rest_frontend.log 2>&1 &
REST_FRONTEND_PID=$!

echo ""
echo "⏳ Aguardando serviços iniciarem..."
sleep 10

echo ""
echo "🎉 APLICAÇÕES INICIADAS COM SUCESSO!"
echo "===================================="
echo ""
echo "📊 APLICAÇÃO gRPC:"
echo "   🌐 Frontend: http://localhost:3000"
echo "   📡 Gateway:  http://localhost:8080"
echo "   🎮 Servidor A: localhost:50051"
echo "   🤖 Servidor B: localhost:50052"
echo ""
echo "📊 APLICAÇÃO REST:"
echo "   🌐 Frontend: http://localhost:3001"
echo "   📡 Gateway:  http://localhost:8080"
echo "   🎮 Servidor A: http://localhost:3001"
echo "   🤖 Servidor B: http://localhost:5001"
echo ""
echo "📈 MONITORAMENTO:"
echo "   📊 Stats gRPC: http://localhost:8080/stats"
echo "   📊 Stats REST: http://localhost:8080/stats"
echo "   🏥 Health gRPC: http://localhost:8080/health"
echo "   🏥 Health REST: http://localhost:8080/health"
echo ""
echo "📝 LOGS:"
echo "   📁 Diretório: ./logs/"
echo "   🔍 Monitorar: tail -f logs/*.log"
echo ""

# Função para cleanup ao sair
cleanup() {
    echo ""
    echo "🛑 Parando todas as aplicações..."
    
    # Matar todos os processos
    kill $GRPC_A_PID $GRPC_B_PID $GRPC_P_PID $GRPC_FRONTEND_PID 2>/dev/null
    kill $REST_A_PID $REST_B_PID $REST_P_PID $REST_FRONTEND_PID 2>/dev/null
    
    # Matar processos por porta (backup)
    for port in "${PORTS[@]}"; do
        lsof -ti:$port | xargs kill -9 2>/dev/null
    done
    
    echo "✅ Todas as aplicações foram paradas"
    exit 0
}

# Capturar Ctrl+C
trap cleanup SIGINT SIGTERM

echo "⌨️  Pressione Ctrl+C para parar todas as aplicações"
echo "🔄 Aguardando..."

# Manter o script rodando
while true; do
    sleep 1
done
