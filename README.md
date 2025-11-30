# 🎮 Jogo da Forca - Comparação gRPC vs REST

Projeto desenvolvido para a disciplina de **Programação para Sistemas Paralelos e Distribuídos (PSPD)** da UnB.

Este projeto implementa o mesmo Jogo da Forca em **duas versões diferentes** para comparação de performance:
- **Versão gRPC** (Protocol Buffers + HTTP/2)
- **Versão REST** (JSON + HTTP/1.1)

Ambas as versões rodam no **Kubernetes** e têm a **mesma funcionalidade**, permitindo uma comparação justa.

---

## 📋 Índice

1. [Arquitetura](#-arquitetura)
2. [Pré-requisitos](#-pré-requisitos)
3. [Instalação](#-instalação)
4. [Como Rodar](#-como-rodar)
5. [Como Comparar](#-como-comparar)
6. [Testes de Performance](#-testes-de-performance)
7. [Estrutura do Projeto](#-estrutura-do-projeto)

---

## 🏗️ Arquitetura

### Aplicação gRPC
```
┌─────────────┐      gRPC       ┌──────────────┐
│  Frontend   │ ◄─────────────► │  Gateway P   │
│  (React)    │                 │  (Python)    │
│  :3000      │                 │  :8080       │
└─────────────┘                 └──────────────┘
                                       │
                        ┌──────────────┴──────────────┐
                        │                             │
                      gRPC                          gRPC
                        │                             │
                        ▼                             ▼
                ┌──────────────┐            ┌──────────────┐
                │  Servidor A  │            │  Servidor B  │
                │  (C++)       │            │  (C++)       │
                │  :50051      │            │  :50052      │
                │  Jogo        │            │  Chat/Dicas  │
                └──────────────┘            └──────────────┘
```

### Aplicação REST
```
┌─────────────┐    HTTP/REST    ┌──────────────┐
│  Frontend   │ ◄─────────────► │  Gateway P   │
│  (React)    │                 │  (Python)    │
│  :3001      │                 │  :8080       │
└─────────────┘                 └──────────────┘
                                       │
                        ┌──────────────┴──────────────┐
                        │                             │
                    HTTP/REST                     HTTP/REST
                        │                             │
                        ▼                             ▼
                ┌──────────────┐            ┌──────────────┐
                │  Servidor A  │            │  Servidor B  │
                │  (C++)       │            │  (Python)    │
                │  :3001       │            │  :5001       │
                │  Jogo        │            │  Chat/Dicas  │
                └──────────────┘            └──────────────┘
```

---

## 🔧 Pré-requisitos

### Sistema Operacional
- Linux (Ubuntu 22.04 recomendado)

### Ferramentas Necessárias

```bash
# 1. Docker
sudo apt-get update
sudo apt-get install -y docker.io

# 2. Kubernetes (kubectl)
sudo apt-get install -y kubectl

# 3. Minikube
curl -LO https://storage.googleapis.com/minikube/releases/latest/minikube-linux-amd64
sudo install minikube-linux-amd64 /usr/local/bin/minikube

# 4. Node.js e npm (para o frontend)
sudo apt-get install -y nodejs npm

# 5. Python 3 e pip
sudo apt-get install -y python3 python3-pip

# 6. Compilador C++ e dependências
sudo apt-get install -y \
    cmake \
    g++ \
    pkg-config \
    libjsoncpp-dev \
    libgrpc++-dev \
    protobuf-compiler-grpc
```

---

## 📦 Instalação

### 1. Clone o Repositório
```bash
git clone <seu-repositorio>
cd gRPC-Kubernetes-Jogo-da-Forca
```

### 2. Instale Dependências do Frontend gRPC
```bash
cd frontend
npm install
cd ..
```

### 3. Instale Dependências do Frontend REST
```bash
cd rest-version/frontend_rest
npm install
cd ../..
```

### 4. Compile o Servidor A REST (C++)
```bash
cd rest-version/server_a_rest
./build.sh
cd ../..
```

### 5. Inicie o Minikube
```bash
minikube start
```

---

## 🚀 Como Rodar

Você tem **duas opções**: rodar no Kubernetes (recomendado) ou rodar localmente.

### Opção 1: Rodar no Kubernetes (Recomendado)

**Resumo dos passos:**
1. ✅ Deploy dos backends no Kubernetes
2. ✅ **Port-forward dos serviços (OBRIGATÓRIO)**
3. ✅ Iniciar frontends localmente

**Você precisará de 4 terminais:**
- Terminal 1: Port-forward backend gRPC (porta 8080)
- Terminal 2: Port-forward backend REST (porta 8081)
- Terminal 3: Frontend gRPC (porta 3000)
- Terminal 4: Frontend REST (porta 3001)

#### Passo 1: Deploy da Aplicação gRPC

```bash
# Configure o Docker para usar o Minikube
eval $(minikube docker-env)

# Construa as imagens Docker
docker build -t forca-server-a:v1 -f Dockerfile.server-a .
docker build -t forca-server-b:v1 -f Dockerfile.server-b .
docker build -t forca-python-p:v1 -f Dockerfile.python-p .

# Aplique as configurações do Kubernetes
kubectl apply -f k8s/deployments.yaml
kubectl apply -f k8s/services.yaml

# Aguarde os pods ficarem prontos
kubectl get pods -w
```

#### Passo 2: Deploy da Aplicação REST

```bash
# Ainda no ambiente do Minikube
cd rest-version
./deploy_k8s.sh
cd ..
```

#### Passo 3: Configure Port-Forward para os Backends

**IMPORTANTE:** Os backends estão rodando no Kubernetes e precisam de port-forward para serem acessados localmente.

```bash
# Terminal 1: Port-forward do backend gRPC
kubectl port-forward service/service-p 8080:8080
# Mantenha este terminal aberto!

# Terminal 2: Port-forward do backend REST (em outro terminal)
kubectl port-forward service/forca-gateway-rest-service 8081:8080
# Mantenha este terminal aberto!
```

#### Passo 4: Inicie os Frontends Localmente

```bash
# Terminal 3: Frontend gRPC
cd frontend
npm start
# Acesse: http://localhost:3000

# Terminal 4: Frontend REST (em outro terminal)
cd rest-version/frontend_rest
PORT=3001 npm start
# Acesse: http://localhost:3001
```

**⚠️ Nota:** Os port-forwards (Terminais 1 e 2) devem permanecer ativos durante todo o uso das aplicações.

### Opção 2: Rodar Localmente (Desenvolvimento)

```bash
# Use o script automatizado
./start_both_apps.sh
```

Este script irá:
- ✅ Verificar portas disponíveis
- ✅ Iniciar todos os servidores
- ✅ Iniciar ambos os frontends
- ✅ Criar logs em `./logs/`

---

## 🔍 Como Comparar

### 1. Abra Ambas as Aplicações

**Aplicação gRPC:**
- 🌐 URL: http://localhost:3000
- 🏷️ Título: "Jogo da Forca - gRPC"

**Aplicação REST:**
- 🌐 URL: http://localhost:3001
- 🏷️ Título: "Jogo da Forca - REST"

### 2. Teste as Funcionalidades

#### Teste 1: Novo Jogo
1. Clique em "Novo Jogo" em ambas as abas
2. Compare o tempo de resposta
3. Verifique se a palavra mascarada aparece

#### Teste 2: Adivinhar Letras
1. Clique em letras no teclado virtual
2. Observe a velocidade de atualização
3. Compare a fluidez da interface

#### Teste 3: Chat de Dicas
1. Digite "me dê uma dica" no chat
2. Compare o tempo de resposta da IA
3. Observe a qualidade das dicas

#### Teste 4: Modo Espectador
1. Clique em "Espectador"
2. Digite o ID do jogo
3. Veja as atualizações em tempo real

### 3. Observe as Diferenças

**O que comparar:**
- ⏱️ **Velocidade**: Qual responde mais rápido?
- 🔄 **Streaming**: Como funciona o modo espectador?
- 💬 **Chat**: Tempo de resposta das dicas
- 🎯 **Estabilidade**: Alguma falha ou erro?

---

## 📊 Testes de Performance

### Pré-requisitos para os Testes

**IMPORTANTE:** Antes de rodar os testes, certifique-se de que:

1. ✅ Todos os pods do Kubernetes estão rodando
2. ✅ **Port-forwards estão ativos** (portas 8080 e 8081)
3. ✅ Ambos os frontends estão acessíveis

```bash
# Verificar pods
kubectl get pods

# Verificar port-forwards
lsof -i :8080  # gRPC
lsof -i :8081  # REST

# Se necessário, inicie os port-forwards:
kubectl port-forward service/service-p 8080:8080 &
kubectl port-forward service/forca-gateway-rest-service 8081:8080 &
```

### Executar Testes Automatizados

```bash
# Com os port-forwards ativos, execute:
python3 performance_test.py
```

### O que o Teste Faz

1. **Testes Sequenciais** (3 ciclos):
   - Cria novo jogo
   - Adivinha 3 letras
   - **Testa modo espectador** 👁️
   - Envia mensagem no chat
   - Finaliza o jogo

2. **Testes Concorrentes** (3 threads simultâneas):
   - Simula múltiplos usuários
   - Testa carga no servidor
   - Inclui todos os endpoints (jogo, espectador, chat)

3. **Gera Relatório**:
   - Tempo médio de resposta
   - Tempo mínimo/máximo
   - Taxa de sucesso
   - **Estatísticas por endpoint** (incluindo espectador)

### Resultados

O teste gera um arquivo JSON com todos os dados:
```
performance_results_YYYYMMDD_HHMMSS.json
```

**Use este arquivo no seu relatório!**

---

## 📁 Estrutura do Projeto

```
gRPC-Kubernetes-Jogo-da-Forca/
├── 📁 frontend/                    # Frontend gRPC (React)
├── 📁 server_a/                    # Servidor A gRPC (C++)
├── 📁 server_b/                    # Servidor B gRPC (C++)
├── 📁 python_server/               # Gateway P gRPC (Python)
├── 📁 k8s/                         # Configurações Kubernetes gRPC
│   ├── deployments.yaml
│   └── services.yaml
├── 📁 rest-version/                # Versão REST completa
│   ├── 📁 frontend_rest/           # Frontend REST (React)
│   ├── 📁 server_a_rest/           # Servidor A REST (C++)
│   ├── 📁 server_b_rest/           # Servidor B REST (Python)
│   ├── 📁 gateway_p_rest/          # Gateway P REST (Python)
│   ├── 📁 k8s/                     # Configurações Kubernetes REST
│   └── deploy_k8s.sh               # Script de deploy REST
├── 📁 proto/                       # Definições Protocol Buffers
├── 📄 performance_test.py          # Script de testes
├── 📄 COMPARACAO_GRPC_REST.md      # Análise comparativa
├── 📄 start_both_apps.sh           # Script para rodar tudo
└── 📄 README.md                    # Este arquivo
```

---

## 🎯 Comandos Úteis

### Kubernetes

```bash
# Ver todos os pods
kubectl get pods

# Ver logs de um pod
kubectl logs -f <nome-do-pod>

# Ver serviços
kubectl get services

# Deletar tudo do gRPC
kubectl delete -f k8s/

# Deletar tudo do REST
kubectl delete -f rest-version/k8s/

# Ver IP do Minikube
minikube ip

# Parar Minikube
minikube stop
```

### Port-Forward

```bash
# Iniciar port-forwards necessários
kubectl port-forward service/service-p 8080:8080                        # gRPC
kubectl port-forward service/forca-gateway-rest-service 8081:8080       # REST

# Verificar se port-forwards estão ativos
lsof -i :8080
lsof -i :8081

# Matar port-forwards (se necessário)
kill -9 $(lsof -t -i:8080)
kill -9 $(lsof -t -i:8081)
```

### Desenvolvimento

```bash
# Ver portas em uso
lsof -i :3000
lsof -i :3001

# Matar processo em uma porta
kill -9 $(lsof -t -i:3000)

# Ver logs em tempo real
tail -f logs/*.log
```

---

## 🐛 Troubleshooting

### Problema: Porta já em uso
```bash
# Encontre o processo
lsof -i :3000

# Mate o processo
kill -9 <PID>
```

### Problema: Minikube não inicia
```bash
# Deletar e recriar
minikube delete
minikube start
```

### Problema: Frontend não conecta ao backend

**Causa mais comum:** Port-forward não está ativo.

```bash
# 1. Verifique se os pods estão rodando
kubectl get pods

# 2. Verifique se os port-forwards estão ativos
lsof -i :8080  # Backend gRPC
lsof -i :8081  # Backend REST

# 3. Se não estiverem ativos, inicie os port-forwards:
# Terminal 1:
kubectl port-forward service/service-p 8080:8080

# Terminal 2:
kubectl port-forward service/forca-gateway-rest-service 8081:8080

# 4. Verifique os logs dos backends
kubectl logs -l app=forca-python-p
kubectl logs -l app=forca-gateway-rest
```

### Problema: Erro de compilação C++
```bash
# Reinstale dependências
sudo apt-get install --reinstall cmake libjsoncpp-dev

# Limpe e recompile
cd rest-version/server_a_rest
rm -rf build
./build.sh

# Se modificou o código, reconstrua a imagem Docker e reinicie o pod:
eval $(minikube docker-env)
docker build -t forca-server-a-rest:v1 -f rest-version/Dockerfile.server-a-rest .
kubectl rollout restart deployment/forca-server-a-rest-deployment
```

### Problema: Mudanças no código não aparecem

```bash
# Para código Python (Gateway):
eval $(minikube docker-env)
docker build -t forca-gateway-rest:v1 -f rest-version/Dockerfile.gateway-rest .
kubectl rollout restart deployment/forca-gateway-rest-deployment

# Para código C++ (Servidor A REST):
cd rest-version/server_a_rest && ./build.sh && cd ../..
eval $(minikube docker-env)
docker build -t forca-server-a-rest:v1 -f rest-version/Dockerfile.server-a-rest .
kubectl rollout restart deployment/forca-server-a-rest-deployment

# Para frontend (React):
# O React recarrega automaticamente em modo desenvolvimento
# Se não recarregar, pressione Ctrl+C e rode npm start novamente
```

---

## 👥 Autores

Projeto desenvolvido para a disciplina de PSPD - UnB

---

## 📝 Licença

Este projeto é para fins educacionais.