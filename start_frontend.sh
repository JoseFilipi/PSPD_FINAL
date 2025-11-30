#!/bin/bash

# Define a porta fixa que configuramos no Kubernetes
FIXED_PORT="30007"

echo "Descobrindo o IP do Minikube..."
MINIKUBE_IP=$(minikube ip)

# Verifica se o comando para pegar o IP funcionou
if [ -z "$MINIKUBE_IP" ]; then
    echo "Erro: Não foi possível obter o IP do Minikube. Verifique se o Minikube está em execução."
    exit 1
fi

# Monta a URL completa do backend
BACKEND_URL="http://${MINIKUBE_IP}:${FIXED_PORT}"

echo "Configurando o proxy do frontend para: ${BACKEND_URL}"

# Usa o 'jq' para adicionar ou atualizar a chave "proxy" no package.json do frontend
# CORREÇÃO: Usando a variável correta $BACKEND_URL
jq --arg url "$BACKEND_URL" '.proxy = $url' frontend/package.json > frontend/package.json.tmp && mv frontend/package.json.tmp frontend/package.json

echo "Proxy configurado com sucesso. Iniciando o servidor de desenvolvimento do React..."
echo "(Pode ignorar eventuais avisos sobre 'Invalid proxy configuration')"

# Entra na pasta do frontend e inicia o servidor
cd frontend
npm start