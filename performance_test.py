#!/usr/bin/env python3
"""
Script de Teste de Performance - gRPC vs REST
Compara o desempenho das duas implementações do Jogo da Forca
"""

import requests
import time
import statistics
import json
from datetime import datetime
import concurrent.futures
import threading

# URLs das aplicações
GRPC_BASE_URL = "http://localhost:8080"  # Gateway gRPC
REST_BASE_URL = "http://localhost:8081"  # Gateway REST

class PerformanceTest:
    def __init__(self):
        self.results = {
            'grpc': {'requests': [], 'errors': 0, 'total_time': 0},
            'rest': {'requests': [], 'errors': 0, 'total_time': 0}
        }
        
    def make_request(self, method, url, data=None, timeout=30):
        """Faz uma requisição e mede o tempo de resposta"""
        start_time = time.time()
        try:
            if method == 'GET':
                response = requests.get(url, timeout=timeout)
            elif method == 'POST':
                response = requests.post(url, json=data, timeout=timeout)
            elif method == 'DELETE':
                response = requests.delete(url, timeout=timeout)
            
            end_time = time.time()
            response_time = (end_time - start_time) * 1000  # em ms
            
            return {
                'success': True,
                'response_time': response_time,
                'status_code': response.status_code,
                'response_size': len(response.content)
            }
        except Exception as e:
            end_time = time.time()
            response_time = (end_time - start_time) * 1000
            return {
                'success': False,
                'response_time': response_time,
                'error': str(e)
            }
    
    def test_novo_jogo(self, base_url, app_type):
        """Testa criação de novo jogo"""
        print(f"  📝 Testando novo jogo ({app_type})...")
        
        result = self.make_request('POST', f'{base_url}/jogo/novo', {})
        self.results[app_type]['requests'].append({
            'endpoint': 'novo_jogo',
            'response_time': result['response_time'],
            'success': result['success']
        })
        
        if not result['success']:
            self.results[app_type]['errors'] += 1
            return None
        
        return result
    
    def test_adivinhar_letra(self, base_url, app_type, game_id, letra):
        """Testa adivinhação de letra"""
        print(f"  🔤 Testando letra '{letra}' ({app_type})...")
        
        data = {'id_jogo': game_id, 'letra': letra}
        result = self.make_request('POST', f'{base_url}/jogo/letra', data)
        
        self.results[app_type]['requests'].append({
            'endpoint': 'adivinhar_letra',
            'response_time': result['response_time'],
            'success': result['success']
        })
        
        if not result['success']:
            self.results[app_type]['errors'] += 1
        
        return result
    
    def test_chat_message(self, base_url, app_type, game_id, message):
        """Testa envio de mensagem no chat"""
        print(f"  💬 Testando chat ({app_type})...")
        
        data = {
            'id_jogo': game_id,
            'autor': 'jogador',
            'texto': message,
            'palavra_mascarada': '_ _ _ _ _'
        }
        result = self.make_request('POST', f'{base_url}/chat/message', data)
        
        self.results[app_type]['requests'].append({
            'endpoint': 'chat_message',
            'response_time': result['response_time'],
            'success': result['success']
        })
        
        if not result['success']:
            self.results[app_type]['errors'] += 1
        
        return result
    
    def test_espectador(self, base_url, app_type, game_id):
        """Testa modo espectador"""
        print(f"  👁️  Testando modo espectador ({app_type})...")
        
        result = self.make_request('GET', f'{base_url}/espectador/{game_id}')
        
        self.results[app_type]['requests'].append({
            'endpoint': 'espectador',
            'response_time': result['response_time'],
            'success': result['success']
        })
        
        if not result['success']:
            self.results[app_type]['errors'] += 1
        
        return result
    
    def test_finalizar_jogo(self, base_url, app_type, game_id):
        """Testa finalização do jogo"""
        print(f"  🏁 Testando finalizar jogo ({app_type})...")
        
        data = {'id_jogo': game_id}
        result = self.make_request('POST', f'{base_url}/jogo/finalizar', data)
        
        self.results[app_type]['requests'].append({
            'endpoint': 'finalizar_jogo',
            'response_time': result['response_time'],
            'success': result['success']
        })
        
        if not result['success']:
            self.results[app_type]['errors'] += 1
        
        return result
    
    def run_single_test_cycle(self, base_url, app_type):
        """Executa um ciclo completo de teste"""
        print(f"\n🔄 Executando ciclo de teste para {app_type.upper()}...")
        
        # 1. Criar novo jogo
        novo_jogo = self.test_novo_jogo(base_url, app_type)
        if not novo_jogo or not novo_jogo['success']:
            print(f"❌ Falha ao criar jogo para {app_type}")
            return False
        
        # Extrair ID do jogo (assumindo resposta JSON)
        try:
            response_data = requests.post(f'{base_url}/jogo/novo', json={}).json()
            game_id = response_data.get('id_jogo', 'test-game-1')
        except:
            game_id = 'test-game-1'
        
        # 2. Testar algumas letras
        letras_teste = ['A', 'E', 'I', 'O', 'U', 'R', 'S', 'T']
        for letra in letras_teste[:3]:  # Testar apenas 3 letras para não demorar muito
            self.test_adivinhar_letra(base_url, app_type, game_id, letra)
            time.sleep(0.1)  # Pequeno delay entre requisições
        
        # 3. Testar modo espectador
        self.test_espectador(base_url, app_type, game_id)
        
        # 4. Testar chat
        self.test_chat_message(base_url, app_type, game_id, "Preciso de uma dica!")
        
        # 5. Finalizar jogo
        self.test_finalizar_jogo(base_url, app_type, game_id)
        
        return True
    
    def run_concurrent_tests(self, base_url, app_type, num_threads=5):
        """Executa testes concorrentes"""
        print(f"\n🚀 Executando testes concorrentes para {app_type.upper()} ({num_threads} threads)...")
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=num_threads) as executor:
            futures = []
            for i in range(num_threads):
                future = executor.submit(self.run_single_test_cycle, base_url, app_type)
                futures.append(future)
            
            # Aguardar todos os testes terminarem
            concurrent.futures.wait(futures)
    
    def calculate_statistics(self, app_type):
        """Calcula estatísticas dos testes"""
        requests = self.results[app_type]['requests']
        if not requests:
            return {}
        
        response_times = [req['response_time'] for req in requests if req['success']]
        
        if not response_times:
            return {'error': 'Nenhuma requisição bem-sucedida'}
        
        stats = {
            'total_requests': len(requests),
            'successful_requests': len(response_times),
            'failed_requests': len(requests) - len(response_times),
            'success_rate': (len(response_times) / len(requests)) * 100,
            'avg_response_time': statistics.mean(response_times),
            'min_response_time': min(response_times),
            'max_response_time': max(response_times),
            'median_response_time': statistics.median(response_times),
        }
        
        if len(response_times) > 1:
            stats['std_deviation'] = statistics.stdev(response_times)
        
        # Estatísticas por endpoint
        endpoints = {}
        for req in requests:
            endpoint = req['endpoint']
            if endpoint not in endpoints:
                endpoints[endpoint] = []
            if req['success']:
                endpoints[endpoint].append(req['response_time'])
        
        stats['by_endpoint'] = {}
        for endpoint, times in endpoints.items():
            if times:
                stats['by_endpoint'][endpoint] = {
                    'count': len(times),
                    'avg_time': statistics.mean(times),
                    'min_time': min(times),
                    'max_time': max(times)
                }
        
        return stats
    
    def print_results(self):
        """Imprime resultados formatados"""
        print("\n" + "="*80)
        print("📊 RESULTADOS DO TESTE DE PERFORMANCE")
        print("="*80)
        
        grpc_stats = self.calculate_statistics('grpc')
        rest_stats = self.calculate_statistics('rest')
        
        # Tabela comparativa
        print(f"\n{'Métrica':<30} {'gRPC':<15} {'REST':<15} {'Diferença':<15}")
        print("-" * 75)
        
        if grpc_stats and rest_stats and 'avg_response_time' in grpc_stats and 'avg_response_time' in rest_stats:
            grpc_avg = grpc_stats['avg_response_time']
            rest_avg = rest_stats['avg_response_time']
            diff_pct = ((rest_avg - grpc_avg) / grpc_avg) * 100
            
            print(f"{'Tempo Médio (ms)':<30} {grpc_avg:<15.2f} {rest_avg:<15.2f} {diff_pct:+.1f}%")
            print(f"{'Tempo Mínimo (ms)':<30} {grpc_stats['min_response_time']:<15.2f} {rest_stats['min_response_time']:<15.2f}")
            print(f"{'Tempo Máximo (ms)':<30} {grpc_stats['max_response_time']:<15.2f} {rest_stats['max_response_time']:<15.2f}")
            print(f"{'Taxa de Sucesso (%)':<30} {grpc_stats['success_rate']:<15.1f} {rest_stats['success_rate']:<15.1f}")
            print(f"{'Total de Requisições':<30} {grpc_stats['total_requests']:<15} {rest_stats['total_requests']:<15}")
        
        # Detalhes por aplicação
        for app_type in ['grpc', 'rest']:
            stats = grpc_stats if app_type == 'grpc' else rest_stats
            if not stats or 'error' in stats:
                print(f"\n❌ {app_type.upper()}: {stats.get('error', 'Sem dados')}")
                continue
            
            print(f"\n📈 DETALHES {app_type.upper()}:")
            print(f"   Requisições totais: {stats['total_requests']}")
            print(f"   Requisições bem-sucedidas: {stats['successful_requests']}")
            print(f"   Taxa de sucesso: {stats['success_rate']:.1f}%")
            print(f"   Tempo médio: {stats['avg_response_time']:.2f} ms")
            print(f"   Tempo mediano: {stats['median_response_time']:.2f} ms")
            
            if 'by_endpoint' in stats:
                print(f"   Por endpoint:")
                for endpoint, endpoint_stats in stats['by_endpoint'].items():
                    print(f"     {endpoint}: {endpoint_stats['avg_time']:.2f} ms (média)")
    
    def save_results_to_file(self):
        """Salva resultados em arquivo JSON"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"performance_results_{timestamp}.json"
        
        results_data = {
            'timestamp': datetime.now().isoformat(),
            'grpc_stats': self.calculate_statistics('grpc'),
            'rest_stats': self.calculate_statistics('rest'),
            'raw_data': self.results
        }
        
        with open(filename, 'w') as f:
            json.dump(results_data, f, indent=2)
        
        print(f"\n💾 Resultados salvos em: {filename}")
        return filename

def main():
    print("🚀 TESTE DE PERFORMANCE: gRPC vs REST")
    print("=====================================")
    print("Este script compara o desempenho das duas implementações")
    print("do Jogo da Forca para análise no relatório.\n")
    
    # Verificar se os serviços estão rodando
    print("🔍 Verificando se os serviços estão disponíveis...")
    
    try:
        grpc_health = requests.get(f"{GRPC_BASE_URL}/health", timeout=5)
        print("✅ Aplicação gRPC está rodando")
    except:
        print("❌ Aplicação gRPC não está disponível")
        print("   Execute: ./start_both_apps.sh")
        return
    
    try:
        rest_health = requests.get(f"{REST_BASE_URL}/health", timeout=5)
        print("✅ Aplicação REST está rodando")
    except:
        print("❌ Aplicação REST não está disponível")
        print("   Execute: ./start_both_apps.sh")
        return
    
    # Executar testes
    test = PerformanceTest()
    
    print("\n🧪 Iniciando testes de performance...")
    
    # Testes sequenciais
    print("\n1️⃣ TESTES SEQUENCIAIS")
    for i in range(3):  # 3 ciclos de teste
        print(f"\n--- Ciclo {i+1}/3 ---")
        test.run_single_test_cycle(GRPC_BASE_URL, 'grpc')
        time.sleep(1)  # Pausa entre testes
        test.run_single_test_cycle(REST_BASE_URL, 'rest')
        time.sleep(1)
    
    # Testes concorrentes
    print("\n2️⃣ TESTES CONCORRENTES")
    test.run_concurrent_tests(GRPC_BASE_URL, 'grpc', num_threads=3)
    time.sleep(2)
    test.run_concurrent_tests(REST_BASE_URL, 'rest', num_threads=3)
    
    # Mostrar resultados
    test.print_results()
    
    # Salvar resultados
    filename = test.save_results_to_file()
    
    print(f"\n✅ Teste concluído!")
    print(f"📄 Use os dados do arquivo {filename} no seu relatório.")

if __name__ == "__main__":
    main()
