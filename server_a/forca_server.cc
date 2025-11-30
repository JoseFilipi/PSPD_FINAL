#include <iostream>
#include <fstream>
#include <string>
#include <vector>
#include <memory>
#include <mutex>
#include <algorithm>
#include <condition_variable>
#include <map>
#include <grpcpp/grpcpp.h>

// Os arquivos gerados estarão no diretório de build
#include "forca.grpc.pb.h"

// Estrutura para manter o estado de cada jogo
struct GameState {
    std::string secret_word;
    std::string masked_word;
    int remaining_attempts = 7;
    std::string wrong_guesses;
    std::string status = "JOGANDO";
    int update_counter = 0;
};

class ForcaServiceImpl final : public forca::Forca::Service {
public:
    ForcaServiceImpl() {
        LoadWords("palavras.txt");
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
            std::cerr << "Erro: Nao foi possivel abrir o arquivo de palavras: " << filename << std::endl;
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
        std::sort(words.begin(), words.end());
        std::cout << "Carregadas " << words.size() << " palavras." << std::endl;
    }

    // Método para limpar jogos finalizados
    void CleanupFinishedGames() {
        auto it = active_games.begin();
        while (it != active_games.end()) {
            if (it->second.status != "JOGANDO") {
                it = active_games.erase(it);
            } else {
                ++it;
            }
        }
    }

    // Método para popular a resposta gRPC a partir do estado do jogo
    void PopulateEstadoJogo(const std::string& game_id, const GameState& state, forca::EstadoJogo* reply) {
            reply->set_id_jogo(game_id);
            reply->set_palavra_mascarada(state.masked_word);
            reply->set_tentativas_restantes(state.remaining_attempts);
            reply->set_letras_erradas(state.wrong_guesses);

            if (state.status == "VITORIA") {
                reply->set_status(forca::EstadoJogo::VITORIA);
            } else if (state.status == "DERROTA") {
                reply->set_status(forca::EstadoJogo::DERROTA);
            } else {
                reply->set_status(forca::EstadoJogo::JOGANDO);
            }
        }

    grpc::Status IniciarJogo(grpc::ServerContext* context, const forca::PedidoNovoJogo* request, forca::EstadoJogo* reply) override {
        std::lock_guard<std::mutex> lock(mtx);

        if (words.empty()) {
            return grpc::Status(grpc::StatusCode::FAILED_PRECONDITION, "Nenhuma palavra carregada no servidor.");
        }

        // Limpa jogos finalizados antes de verificar o limite
        CleanupFinishedGames();


        std::string game_id = "jogo-" + std::to_string(active_games.size() + 1);
        
        GameState new_game;
        new_game.secret_word = words[current_word_index];
        new_game.masked_word = std::string(new_game.secret_word.length(), '_');
        
        // Avança para a próxima palavra de forma circular
        current_word_index = (current_word_index + 1) % words.size();

        active_games[game_id] = new_game;
        
        PopulateEstadoJogo(game_id, new_game, reply);
        reply->set_id_jogo(game_id + "#" + new_game.secret_word);
        std::cout << "Novo jogo iniciado ID: " << game_id << " com a palavra: " << new_game.secret_word << std::endl;
        return grpc::Status::OK;
    }
    
    grpc::Status AdivinharLetra(grpc::ServerContext* context, const forca::LetraAdivinhada* request, forca::EstadoJogo* reply) override {
        std::lock_guard<std::mutex> lock(mtx);

        auto it = active_games.find(request->id_jogo());
        if (it == active_games.end()) {
            return grpc::Status(grpc::StatusCode::NOT_FOUND, "Jogo nao encontrado.");
        }

        GameState& game = it->second;
        if (game.status != "JOGANDO") {
            PopulateEstadoJogo(request->id_jogo(), game, reply);
            return grpc::Status::OK; // Jogo já terminou, apenas retorna o estado final
        }

        std::string guess = request->letra();
        std::transform(guess.begin(), guess.end(), guess.begin(), ::toupper);

        // Se a tentativa tem mais de 1 caractere, trata como tentativa de palavra completa
        if (guess.length() > 1) {
            if (guess == game.secret_word) {
                game.status = "VITORIA";
                game.masked_word = game.secret_word; // Revela a palavra completa
            } else {
                game.remaining_attempts--; // Perde uma tentativa por palavra errada
                if (game.remaining_attempts <= 0) {
                    game.status = "DERROTA";
                }
            }
        } else {
            // Lógica original para letra única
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
            
            if (game.masked_word == game.secret_word) {
                game.status = "VITORIA";
            } else if (game.remaining_attempts <= 0) {
                game.status = "DERROTA";
            }
        }

        game.update_counter++;
        game_update_cv.notify_all();

        PopulateEstadoJogo(request->id_jogo(), game, reply);
        return grpc::Status::OK;
    }

    grpc::Status PalpiteFinal(grpc::ServerContext* context, grpc::ServerReader<forca::LetraAdivinhada>* reader, forca::ResultadoFinal* reply) override {
        std::string final_word;
        std::string game_id;
        forca::LetraAdivinhada part;

        // Lê o stream de letras para formar a palavra
        while (reader->Read(&part)) {
            if (game_id.empty()) game_id = part.id_jogo();
            final_word += part.letra();
        }
        
        std::transform(final_word.begin(), final_word.end(), final_word.begin(), ::toupper);

        std::lock_guard<std::mutex> lock(mtx);
        auto it = active_games.find(game_id);
        if (it == active_games.end()) {
            return grpc::Status(grpc::StatusCode::NOT_FOUND, "Jogo nao encontrado.");
        }

        GameState& game = it->second;
        reply->set_id_jogo(game_id);

        if (final_word == game.secret_word) {
            game.status = "VITORIA";
            reply->set_acertou(true);
            reply->set_mensagem("Parabens! Voce acertou a palavra!");
        } else {
            game.status = "DERROTA";
            game.remaining_attempts = 0; // Finaliza o jogo
            reply->set_acertou(false);
            reply->set_mensagem("Que pena! A palavra era " + game.secret_word);
        }

        return grpc::Status::OK;
    }

    grpc::Status AcompanharJogo(grpc::ServerContext* context, const forca::PedidoJogo* request, grpc::ServerWriter<forca::EstadoJogo>* writer) override {
        std::string game_id = request->id_jogo();
        int last_sent_update = -1;

        std::cout << "Um espectador conectou para acompanhar o jogo: " << game_id << std::endl;

        while (!context->IsCancelled()) {
            std::unique_lock<std::mutex> lock(mtx);

            game_update_cv.wait(lock, [&]{
                auto it = active_games.find(game_id);
                return it != active_games.end() && it->second.update_counter > last_sent_update;
            });

            auto it = active_games.find(game_id);
            if (it == active_games.end()) {
                break;
            }

            const GameState& game = it->second;
            
            forca::EstadoJogo update;
            PopulateEstadoJogo(game_id, game, &update);
            writer->Write(update);

            last_sent_update = game.update_counter;

            if (game.status != "JOGANDO") {
                break;
            }
        }

        std::cout << "Espectador do jogo " << game_id << " desconectou." << std::endl;
        return grpc::Status::OK;
    }
};

void RunServerA() {
    std::string server_address("0.0.0.0:50051");
    ForcaServiceImpl service;

    grpc::ServerBuilder builder;
    builder.AddListeningPort(server_address, grpc::InsecureServerCredentials());
    builder.RegisterService(&service);

    std::unique_ptr<grpc::Server> server(builder.BuildAndStart());
    std::cout << "Servidor A (Forca) escutando em " << server_address << std::endl;
    server->Wait();
}

int main(int argc, char** argv) {
    RunServerA();
    return 0;
}