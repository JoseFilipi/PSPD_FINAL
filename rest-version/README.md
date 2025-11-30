# Jogo da Forca - Versão REST

Esta é a implementação REST do Jogo da Forca para comparação de performance com a versão gRPC.

## 📋 Arquitetura

```
┌─────────────┐      HTTP/REST      ┌──────────────┐
│  Frontend   │ ◄─────────────────► │  Gateway P   │
│  (React)    │                     │  (Python)    │
│  :3001      │                     │  :8080       │
└─────────────┘                     └──────────────┘
                                           │
                        ┌──────────────────┴──────────────────┐
                        │                                     │
                   HTTP/REST                             HTTP/REST
                        │                                     │
                        ▼                                     ▼
                ┌──────────────┐                     ┌──────────────┐
                │  Servidor A  │                     │  Servidor B  │
                │  (C++)       │                     │  (Python)    │
                │  :3001       │                     │  :5001       │
                │  Jogo        │                     │  Chat/Dicas  │
                └──────────────┘                     └──────────────┘
```

## 🔧 Dependências

### Sistema
```bash
sudo apt-get update
sudo apt-get install -y \
    cmake \
    pkg-config \
    libjsoncpp-dev \
    python3 \
    python3-pip \
    nodejs \
    npm
```

### Python
```bash
# Servidor B
cd server_b_rest
pip install -r requirements.txt

# Gateway P
cd ../gateway_p_rest
pip install -r requirements.txt
```

### Node.js
```bash
# Frontend
cd frontend_rest
npm install
```

## 🚀 Compilação

### Servidor A (C++)
```bash
cd server_a_rest
./build.sh
```

## ▶️ Execução

### Opção 1: Kubernetes (Recomendado para comparação)
```bash
# Iniciar minikube (se não estiver rodando)
minikube start

# Deploy da aplicação REST
cd rest-version
./deploy_k8s.sh

# Acessar aplicação
minikube ip  # Ver IP do minikube
# Acesse: http://<MINIKUBE_IP>:30081
```

### Opção 2: Executar tudo de uma vez localmente
```bash
cd ..  # Voltar para raiz do projeto
./start_both_apps.sh
```

### Opção 3: Executar manualmente

#### 1. Servidor A (C++)
```bash
cd server_a_rest
./forca_server_a_rest
```

#### 2. Servidor B (Python)
```bash
cd server_b_rest
python server.py
```

#### 3. Gateway P (Python)
```bash
cd gateway_p_rest
python server.py
```

#### 4. Frontend (React)
```bash
cd frontend_rest
PORT=3001 npm start
```

## 🌐 Endpoints

### Gateway P (Porta 8080)

#### Jogo
- `POST /jogo/novo` - Iniciar novo jogo
- `POST /jogo/letra` - Adivinhar letra
- `POST /jogo/palavra` - Palpite final
- `POST /jogo/finalizar` - Finalizar jogo
- `GET /espectador/:id` - Acompanhar jogo

#### Chat
- `POST /chat/message` - Enviar mensagem
- `GET /chat/historico/:id` - Histórico do chat

#### Monitoramento
- `GET /health` - Health check
- `GET /stats` - Estatísticas de performance
- `POST /stats/reset` - Resetar estatísticas

### Servidor A (Porta 3001)
- `POST /iniciar-jogo`
- `POST /adivinhar-letra`
- `POST /palpite-final`
- `GET /acompanhar-jogo/:id`
- `GET /jogos-ativos`
- `DELETE /finalizar-jogo/:id`
- `GET /health`

### Servidor B (Porta 5001)
- `POST /chat/enviar`
- `GET /chat/historico/:id`
- `DELETE /chat/finalizar/:id`
- `GET /chats-ativos`
- `GET /health`

## ☸️ Kubernetes

### Arquitetura no Kubernetes

```
┌─────────────────────────────────────────┐
│           Minikube Cluster              │
│                                         │
│  ┌────────────────────────────────┐    │
│  │  forca-gateway-rest-service    │    │
│  │  NodePort: 30081               │    │
│  └──────────┬─────────────────────┘    │
│             │                           │
│    ┌────────┴────────┐                 │
│    │                 │                 │
│    ▼                 ▼                 │
│  ┌─────────┐    ┌─────────┐           │
│  │Server A │    │Server B │           │
│  │ClusterIP│    │ClusterIP│           │
│  │:3001    │    │:5001    │           │
│  └─────────┘    └─────────┘           │
└─────────────────────────────────────────┘
```

### Deployments

- **forca-server-a-rest-deployment**: Servidor do jogo (C++)
- **forca-server-b-rest-deployment**: Servidor de dicas (Python)
- **forca-gateway-rest-deployment**: Gateway HTTP (Python)

### Services

- **forca-server-a-rest-service**: ClusterIP interno (porta 3001)
- **forca-server-b-rest-service**: ClusterIP interno (porta 5001)
- **forca-gateway-rest-service**: NodePort externo (porta 30081)

### Comandos Kubernetes

```bash
# Ver status dos pods
kubectl get pods

# Ver logs de um pod
kubectl logs -l app=forca-server-a-rest -f

# Acessar shell de um pod
kubectl exec -it <pod-name> -- /bin/bash

# Ver services
kubectl get services

# Deletar tudo
kubectl delete -f rest-version/k8s/

# Recriar tudo
./deploy_k8s.sh
```

## 📊 Testes de Performance

### Testes Locais
Para comparar com a versão gRPC localmente:

```bash
# Do diretório raiz do projeto
./performance_test.py
```

Isso irá:
1. Executar testes sequenciais
2. Executar testes concorrentes
3. Gerar relatório comparativo
4. Salvar resultados em JSON

## 🔍 Diferenças vs gRPC

| Aspecto | gRPC | REST |
|---------|------|------|
| **Protocolo** | HTTP/2 | HTTP/1.1 |
| **Formato** | Protocol Buffers | JSON |
| **Streaming** | Nativo (4 tipos) | WebSocket |
| **Servidor A** | C++ | C++ |
| **Servidor B** | C++ | Python |
| **Gateway P** | Python | Python |
| **Portas** | 50051, 50052 | 3001, 5001 |

## 📝 Notas

- **Mesma lógica**: Ambas implementações têm a mesma lógica de jogo
- **Mesma API LLM**: Usam a mesma API Ollama para dicas
- **Comparação justa**: Isolamento completo para testes precisos
- **Métricas**: Ambas coletam métricas de performance

## 🐛 Troubleshooting

### Porta já em uso
```bash
# Verificar portas em uso
lsof -i :3001
lsof -i :5001
lsof -i :8080

# Matar processo
kill -9 <PID>
```

### Erro de compilação C++
```bash
# Reinstalar dependências
sudo apt-get install --reinstall cmake libjsoncpp-dev

# Limpar e recompilar
cd server_a_rest
rm -rf build
./build.sh
```

### Erro no Python
```bash
# Reinstalar dependências
pip install --force-reinstall -r requirements.txt
```

## 📈 Resultados Esperados

Os testes de performance devem mostrar:
- **gRPC**: Menor latência, melhor throughput
- **REST**: Mais fácil debug, mais compatível
- **Ambos**: Funcionalidade idêntica

Use os dados gerados para o relatório do trabalho!
