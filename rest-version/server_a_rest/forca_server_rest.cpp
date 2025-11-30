#include <iostream>
#include <fstream>
#include <string>
#include <vector>
#include <memory>
#include <mutex>
#include <algorithm>
#include <condition_variable>
#include <map>
#include <sstream>
#include <thread>
#include <chrono>
#include <cstring>
#include <sys/socket.h>
#include <netinet/in.h>
#include <unistd.h>
#include <json/json.h>

// Estrutura para manter o estado de cada jogo (MESMA LÓGICA DO gRPC)
struct GameState {
    std::string secret_word;
    std::string masked_word;
    int remaining_attempts = 7;
    std::string wrong_guesses;
    std::string status = "JOGANDO";
    int update_counter = 0;
};

class ForcaServerRest {
public:
    ForcaServerRest() {
        LoadWords("palavras.txt");
    }

    void Start(int port = 3001) {
        int server_fd, new_socket;
        struct sockaddr_in address;
        int opt = 1;
        int addrlen = sizeof(address);

        // Criar socket
        if ((server_fd = socket(AF_INET, SOCK_STREAM, 0)) == 0) {
            perror("socket failed");
            exit(EXIT_FAILURE);
        }

        // Configurar socket
        if (setsockopt(server_fd, SOL_SOCKET, SO_REUSEADDR | SO_REUSEPORT, &opt, sizeof(opt))) {
            perror("setsockopt");
            exit(EXIT_FAILURE);
        }

        address.sin_family = AF_INET;
        address.sin_addr.s_addr = INADDR_ANY;
        address.sin_port = htons(port);

        // Bind
        if (bind(server_fd, (struct sockaddr *)&address, sizeof(address)) < 0) {
            perror("bind failed");
            exit(EXIT_FAILURE);
        }

        // Listen
        if (listen(server_fd, 3) < 0) {
            perror("listen");
            exit(EXIT_FAILURE);
        }

        std::cout << "🎮 Servidor A (REST) rodando na porta " << port << std::endl;
        std::cout << "📚 Palavras carregadas: " << words.size() << std::endl;

        while (true) {
            if ((new_socket = accept(server_fd, (struct sockaddr *)&address, (socklen_t*)&addrlen)) < 0) {
                perror("accept");
                exit(EXIT_FAILURE);
            }

            // Processar requisição em thread separada
            std::thread(&ForcaServerRest::HandleRequest, this, new_socket).detach();
        }
    }

private:
    std::vector<std::string> words;
    int current_word_index = 0;
    std::mutex mtx;
    std::condition_variable game_update_cv;
    std::map<std::string, GameState> active_games;

    void LoadWords(const std::string& filename) {
        std::ifstream file(filename);
        if (!file.is_open()) {
            std::cerr << "Erro: Não foi possível abrir o arquivo de palavras: " << filename << std::endl;
            return;
        }
        std::string word;
        while (std::getline(file, word)) {
            // Garante que a palavra esteja em maiúsculas e sem espaços
            word.erase(std::remove_if(word.begin(), word.end(), ::isspace), word.end());
            std::transform(word.begin(), word.end(), word.begin(), ::toupper);
            if (!word.empty()) {
                words.push_back(word);
            }
        }
        file.close();
        std::cout << "Carregadas " << words.size() << " palavras do arquivo." << std::endl;
    }

    std::string GenerateGameId() {
        static int counter = 1;
        return "jogo-" + std::to_string(counter++);
    }

    std::string CreateMaskedWord(const std::string& word) {
        std::string masked;
        for (char c : word) {
            if (std::isalpha(c)) {
                masked += '_';
            } else {
                masked += c;
            }
        }
        return masked;
    }

    void PopulateGameStateJson(const std::string& game_id, const GameState& game, Json::Value& json_response, bool include_secret = false) {
        json_response["id_jogo"] = game_id;
        json_response["palavra_mascarada"] = game.masked_word;
        json_response["tentativas_restantes"] = game.remaining_attempts;
        json_response["letras_erradas"] = game.wrong_guesses;
        json_response["status"] = game.status;
        
        // Incluir palavra secreta apenas quando solicitado (para o gateway usar no chat)
        if (include_secret) {
            json_response["palavra_secreta"] = game.secret_word;
        }
    }

    void HandleRequest(int socket) {
        char buffer[4096] = {0};
        read(socket, buffer, 4096);
        
        std::string request(buffer);
        std::string response = ProcessHttpRequest(request);
        
        send(socket, response.c_str(), response.length(), 0);
        close(socket);
    }

    std::string ProcessHttpRequest(const std::string& request) {
        auto start_time = std::chrono::high_resolution_clock::now();
        
        // Parse HTTP request
        std::istringstream iss(request);
        std::string method, path, version;
        iss >> method >> path >> version;

        Json::Value json_response;
        std::string status_code = "200 OK";
        
        try {
            if (method == "POST" && path == "/iniciar-jogo") {
                HandleIniciarJogo(json_response);
            }
            else if (method == "POST" && path == "/adivinhar-letra") {
                std::string body = ExtractBody(request);
                HandleAdivinharLetra(body, json_response, status_code);
            }
            else if (method == "POST" && path == "/palpite-final") {
                std::string body = ExtractBody(request);
                HandlePalpiteFinal(body, json_response, status_code);
            }
            else if (method == "GET" && path.find("/acompanhar-jogo/") == 0) {
                std::string game_id = path.substr(17); // Remove "/acompanhar-jogo/"
                HandleAcompanharJogo(game_id, json_response, status_code);
            }
            else if (method == "GET" && path == "/jogos-ativos") {
                HandleJogosAtivos(json_response);
            }
            else if (method == "DELETE" && path.find("/finalizar-jogo/") == 0) {
                std::string game_id = path.substr(16); // Remove "/finalizar-jogo/"
                HandleFinalizarJogo(game_id, json_response);
            }
            else if (method == "GET" && path == "/health") {
                HandleHealth(json_response);
            }
            else {
                json_response["error"] = "Endpoint não encontrado";
                status_code = "404 Not Found";
            }
        }
        catch (const std::exception& e) {
            json_response["error"] = e.what();
            status_code = "500 Internal Server Error";
        }

        // Adicionar metadata de performance
        auto end_time = std::chrono::high_resolution_clock::now();
        auto duration = std::chrono::duration_cast<std::chrono::milliseconds>(end_time - start_time);
        json_response["_metadata"]["response_time_ms"] = static_cast<int>(duration.count());
        json_response["_metadata"]["method"] = "REST";

        // Construir resposta HTTP
        Json::StreamWriterBuilder builder;
        std::string json_string = Json::writeString(builder, json_response);
        
        std::string http_response = "HTTP/1.1 " + status_code + "\r\n";
        http_response += "Content-Type: application/json\r\n";
        http_response += "Access-Control-Allow-Origin: *\r\n";
        http_response += "Access-Control-Allow-Methods: GET, POST, DELETE, OPTIONS\r\n";
        http_response += "Access-Control-Allow-Headers: Content-Type\r\n";
        http_response += "Content-Length: " + std::to_string(json_string.length()) + "\r\n";
        http_response += "\r\n";
        http_response += json_string;
        
        return http_response;
    }

    std::string ExtractBody(const std::string& request) {
        size_t body_start = request.find("\r\n\r\n");
        if (body_start != std::string::npos) {
            return request.substr(body_start + 4);
        }
        return "";
    }

    void HandleIniciarJogo(Json::Value& response) {
        std::lock_guard<std::mutex> lock(mtx);
        
        if (words.empty()) {
            throw std::runtime_error("Nenhuma palavra disponível");
        }

        std::string secret_word = words[current_word_index % words.size()];
        current_word_index++;

        GameState new_game;
        new_game.secret_word = secret_word;
        new_game.masked_word = CreateMaskedWord(secret_word);

        std::string game_id = GenerateGameId();
        active_games[game_id] = new_game;

        // Incluir palavra secreta na resposta para o gateway usar no chat
        PopulateGameStateJson(game_id, new_game, response, true);
        
        std::cout << "Novo jogo iniciado ID: " << game_id << " com a palavra: " << secret_word << std::endl;
    }

    void HandleAdivinharLetra(const std::string& body, Json::Value& response, std::string& status_code) {
        std::lock_guard<std::mutex> lock(mtx);

        Json::Reader reader;
        Json::Value request_json;
        if (!reader.parse(body, request_json)) {
            throw std::runtime_error("JSON inválido");
        }

        std::string game_id = request_json["id_jogo"].asString();
        std::string letra = request_json["letra"].asString();

        auto it = active_games.find(game_id);
        if (it == active_games.end()) {
            response["error"] = "Jogo não encontrado";
            status_code = "404 Not Found";
            return;
        }

        GameState& game = it->second;
        if (game.status != "JOGANDO") {
            PopulateGameStateJson(game_id, game, response);
            return;
        }

        std::string guess = letra;
        std::transform(guess.begin(), guess.end(), guess.begin(), ::toupper);

        // MESMA LÓGICA DO gRPC
        if (guess.length() > 1) {
            // Tentativa de palavra completa
            if (guess == game.secret_word) {
                game.status = "VITORIA";
                game.masked_word = game.secret_word;
            } else {
                game.remaining_attempts--;
                if (game.remaining_attempts <= 0) {
                    game.status = "DERROTA";
                }
            }
        } else {
            // Lógica para letra única
            char guessed_char = guess[0];
            bool found = false;

            for (size_t i = 0; i < game.secret_word.length(); ++i) {
                if (game.secret_word[i] == guessed_char) {
                    game.masked_word[i] = guessed_char;
                    found = true;
                }
            }

            if (!found) {
                if (game.wrong_guesses.find(guessed_char) == std::string::npos) {
                    game.remaining_attempts--;
                    game.wrong_guesses += guessed_char;
                }
            }

            // Verificar vitória
            if (game.masked_word.find('_') == std::string::npos) {
                game.status = "VITORIA";
            } else if (game.remaining_attempts <= 0) {
                game.status = "DERROTA";
            }
        }

        game.update_counter++;
        PopulateGameStateJson(game_id, game, response);
        
        // Notificar watchers (simulado)
        game_update_cv.notify_all();
    }

    void HandlePalpiteFinal(const std::string& body, Json::Value& response, std::string& status_code) {
        std::lock_guard<std::mutex> lock(mtx);

        Json::Reader reader;
        Json::Value request_json;
        if (!reader.parse(body, request_json)) {
            throw std::runtime_error("JSON inválido");
        }

        std::string game_id = request_json["id_jogo"].asString();
        // Aceitar tanto "palavra_completa" quanto "palpite" para compatibilidade
        std::string palavra_completa = request_json.isMember("palavra_completa") 
            ? request_json["palavra_completa"].asString() 
            : request_json["palpite"].asString();

        auto it = active_games.find(game_id);
        if (it == active_games.end()) {
            response["error"] = "Jogo não encontrado";
            status_code = "404 Not Found";
            return;
        }

        GameState& game = it->second;
        if (game.status != "JOGANDO") {
            response["error"] = "Jogo já finalizado";
            status_code = "400 Bad Request";
            return;
        }

        std::string upper_word = palavra_completa;
        std::transform(upper_word.begin(), upper_word.end(), upper_word.begin(), ::toupper);
        
        bool acertou = (upper_word == game.secret_word);

        if (acertou) {
            game.status = "VITORIA";
            game.masked_word = game.secret_word;
        } else {
            game.status = "DERROTA";
            game.remaining_attempts = 0;
        }

        game.update_counter++;

        // Retornar estado completo do jogo (compatível com o frontend)
        PopulateGameStateJson(game_id, game, response);
        response["acertou"] = acertou;
        response["mensagem"] = acertou ? "Parabéns! Você acertou!" : "Que pena! Tente novamente.";
    }

    void HandleAcompanharJogo(const std::string& game_id, Json::Value& response, std::string& status_code) {
        std::lock_guard<std::mutex> lock(mtx);
        
        auto it = active_games.find(game_id);
        if (it == active_games.end()) {
            response["error"] = "Jogo não encontrado";
            status_code = "404 Not Found";
            return;
        }

        response["message"] = "Para acompanhar o jogo em tempo real, use WebSocket ou polling";
        response["polling_url"] = "/acompanhar-jogo/" + game_id;
        PopulateGameStateJson(game_id, it->second, response["current_state"]);
    }

    void HandleJogosAtivos(Json::Value& response) {
        std::lock_guard<std::mutex> lock(mtx);
        
        Json::Value jogos(Json::arrayValue);
        for (const auto& pair : active_games) {
            Json::Value jogo;
            PopulateGameStateJson(pair.first, pair.second, jogo);
            jogos.append(jogo);
        }
        
        response["jogos"] = jogos;
        response["total"] = static_cast<int>(active_games.size());
    }

    void HandleFinalizarJogo(const std::string& game_id, Json::Value& response) {
        std::lock_guard<std::mutex> lock(mtx);
        
        auto it = active_games.find(game_id);
        if (it != active_games.end()) {
            active_games.erase(it);
            response["message"] = "Jogo finalizado com sucesso";
        } else {
            response["error"] = "Jogo não encontrado";
        }
    }

    void HandleHealth(Json::Value& response) {
        response["status"] = "healthy";
        response["service"] = "forca-server-a-rest";
        response["active_games"] = static_cast<int>(active_games.size());
        response["timestamp"] = std::to_string(std::chrono::duration_cast<std::chrono::seconds>(
            std::chrono::system_clock::now().time_since_epoch()).count());
    }
};

int main() {
    ForcaServerRest server;
    server.Start(3001);
    return 0;
}
