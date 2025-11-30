#!/bin/bash

echo "🚀 Deploy da Aplicação REST no Kubernetes"
echo "=========================================="

# Verificar se minikube está rodando
if ! minikube status &> /dev/null; then
    echo "❌ Minikube não está rodando"
    echo "💡 Execute: minikube start"
    exit 1
fi

echo "✅ Minikube está rodando"

# Configurar Docker para usar o daemon do Minikube
echo "🔧 Configurando Docker para Minikube..."
eval $(minikube docker-env)

# Voltar para o diretório raiz do projeto
cd "$(dirname "$0")/.."

echo ""
echo "🏗️  Construindo imagens Docker..."
echo "=================================="

# Build Servidor A (REST)
echo "📦 Construindo Servidor A (REST)..."
docker build -t forca-server-a-rest:v1 -f rest-version/Dockerfile.server-a-rest . || {
    echo "❌ Erro ao construir Servidor A"
    exit 1
}
echo "✅ Servidor A construído"

# Build Servidor B (REST)
echo "📦 Construindo Servidor B (REST)..."
docker build -t forca-server-b-rest:v1 -f rest-version/Dockerfile.server-b-rest . || {
    echo "❌ Erro ao construir Servidor B"
    exit 1
}
echo "✅ Servidor B construído"

# Build Frontend (se necessário)
echo "📦 Construindo Frontend REST..."
if [ ! -d "rest-version/frontend_rest/build" ]; then
    echo "⚠️  Frontend não foi buildado ainda. Buildando..."
    cd rest-version/frontend_rest
    npm install
    npm run build
    cd ../..
fi

# Build Gateway (REST)
echo "📦 Construindo Gateway (REST)..."
docker build -t forca-gateway-rest:v1 -f rest-version/Dockerfile.gateway-rest . || {
    echo "❌ Erro ao construir Gateway"
    exit 1
}
echo "✅ Gateway construído"

echo ""
echo "🎯 Aplicando configurações do Kubernetes..."
echo "==========================================="

# Aplicar deployments
echo "📋 Criando Deployments..."
kubectl apply -f rest-version/k8s/deployments.yaml || {
    echo "❌ Erro ao criar deployments"
    exit 1
}

# Aplicar services
echo "📋 Criando Services..."
kubectl apply -f rest-version/k8s/services.yaml || {
    echo "❌ Erro ao criar services"
    exit 1
}

echo ""
echo "⏳ Aguardando pods ficarem prontos..."
kubectl wait --for=condition=ready pod -l app=forca-server-a-rest --timeout=120s
kubectl wait --for=condition=ready pod -l app=forca-server-b-rest --timeout=120s
kubectl wait --for=condition=ready pod -l app=forca-gateway-rest --timeout=120s

echo ""
echo "✅ DEPLOY CONCLUÍDO COM SUCESSO!"
echo "================================"
echo ""
echo "📊 Status dos Pods:"
kubectl get pods -l 'app in (forca-server-a-rest,forca-server-b-rest,forca-gateway-rest)'

echo ""
echo "🌐 Services:"
kubectl get services -l 'app in (forca-server-a-rest,forca-server-b-rest,forca-gateway-rest)' 

echo ""
echo "🔗 URLs de Acesso:"
MINIKUBE_IP=$(minikube ip)
echo "   Frontend REST: http://${MINIKUBE_IP}:30081"
echo "   Gateway REST:  http://${MINIKUBE_IP}:30081"

echo ""
echo "📝 Comandos Úteis:"
echo "   Ver logs Servidor A: kubectl logs -l app=forca-server-a-rest -f"
echo "   Ver logs Servidor B: kubectl logs -l app=forca-server-b-rest -f"
echo "   Ver logs Gateway:    kubectl logs -l app=forca-gateway-rest -f"
echo "   Ver todos os pods:   kubectl get pods"
echo "   Deletar tudo:        kubectl delete -f rest-version/k8s/"
echo ""
