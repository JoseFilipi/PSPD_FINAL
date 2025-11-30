#!/bin/bash

echo "🔨 Compilando Servidor A (REST) em C++..."
echo "=========================================="

# Criar diretório de build
mkdir -p build
cd build

# Executar CMake
echo "📋 Configurando com CMake..."
cmake .. || {
    echo "❌ Erro ao executar CMake"
    echo "💡 Certifique-se de ter instalado:"
    echo "   sudo apt-get install cmake libjsoncpp-dev"
    exit 1
}

# Compilar
echo "🔧 Compilando..."
make -j$(nproc) || {
    echo "❌ Erro na compilação"
    exit 1
}

# Copiar executável para o diretório raiz
echo "📦 Copiando executável..."
cp forca_server_a_rest ../ || {
    echo "❌ Erro ao copiar executável"
    exit 1
}

# Copiar arquivo de palavras
if [ -f ../palavras.txt ]; then
    cp ../palavras.txt .
fi

cd ..

echo ""
echo "✅ Servidor A (REST) compilado com sucesso!"
echo "🚀 Para executar: ./forca_server_a_rest"
echo ""
