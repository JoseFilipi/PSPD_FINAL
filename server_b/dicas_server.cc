#include <iostream>
#include <string>
#include <memory>
#include <grpcpp/grpcpp.h>
#include <cpr/cpr.h> // Lib para requests HTTP
#include <nlohmann/json.hpp> // Lib para JSON

#include "forca.grpc.pb.h"

// Para conveniência
using json = nlohmann::json;

class DicasServiceImpl final : public forca::Dicas::Service {

    // Função que chama a API do Ollama
std::string GetOllamaHint(const std::string& user_prompt, const std::string& masked_word, const std::string& secret_word) {
        std::string ollama_url = "https://ollama.ailab.unb.br/api/gpt-oss/generate";
        std::string api_key = "e8b6d8e0f47f3e02c6a10d38c1d67415";

        // Monta o prompt para o LLM
        std::string full_prompt = "Voce eh um assistente para um jogo da forca. A palavra secreta eh '" + secret_word + "' e o estado atual que o jogador ve eh '" + masked_word + "'. O jogador pediu: '" + user_prompt + "'. De uma dica curta e util sem revelar letras que ainda nao foram descobertas.";        
        // Cria o corpo da requisição em JSON
        json request_body = {
            {"model", "gpt-oss:120b"},
            {"prompt", full_prompt},
            {"stream", false}
        };

        try {
            cpr::Response r = cpr::Post(cpr::Url{ollama_url},
                                        cpr::Header{{"Content-Type", "application/json"},
                                                    {"apikey", api_key}},
                                        cpr::Body{request_body.dump()});

            if (r.status_code == 200) {
                auto response_json = json::parse(r.text);
                // O caminho para o texto pode variar dependendo da API
                if (response_json.contains("response")) {
                    return response_json["response"];
                } else {
                    return "Nao consegui extrair a resposta do JSON.";
                }
            } else {
                std::cerr << "Erro na API Ollama. Status: " << r.status_code << " Corpo: " << r.text << std::endl;
                return "Desculpe, estou com problemas para gerar uma dica agora.";
            }
        } catch (const std::exception& e) {
            std::cerr << "Excecao ao chamar a API: " << e.what() << '\n';
            return "Erro de conexao ao tentar gerar a dica.";
        }
    }

    grpc::Status ChatDicas(grpc::ServerContext* context, grpc::ServerReaderWriter<forca::MensagemChat, forca::MensagemChat>* stream) override {
        forca::MensagemChat msg_from_client;

        while (stream->Read(&msg_from_client)) {
            std::string combined_id = msg_from_client.id_jogo();
            std::string game_id;
            std::string secret_word;
            
            size_t delimiter_pos = combined_id.find('#');
            if (delimiter_pos != std::string::npos) {
                game_id = combined_id.substr(0, delimiter_pos);
                secret_word = combined_id.substr(delimiter_pos + 1);
            } else {
                game_id = combined_id; // Caso algo dê errado, usa o id todo
            }

            std::cout << "Jogador (" << game_id << "): " << msg_from_client.texto() << std::endl;
            
            // Pega a dica do Ollama usando a palavra secreta extraída
            std::string hint = GetOllamaHint(msg_from_client.texto(), msg_from_client.palavra_mascarada(), secret_word);
            
            forca::MensagemChat reply_to_client;
            reply_to_client.set_id_jogo(game_id); // Responde com o ID real
            reply_to_client.set_autor("dica_bot");
            reply_to_client.set_texto(hint);
            
            stream->Write(reply_to_client);
        }
        return grpc::Status::OK;
    }
};

void RunServerB() {
    std::string server_address("0.0.0.0:50052");
    DicasServiceImpl service;

    grpc::ServerBuilder builder;
    builder.AddListeningPort(server_address, grpc::InsecureServerCredentials());
    builder.RegisterService(&service);

    std::unique_ptr<grpc::Server> server(builder.BuildAndStart());
    std::cout << "Servidor B (Dicas) escutando em " << server_address << std::endl;
    server->Wait();
}

int main(int argc, char** argv) {
    RunServerB();
    return 0;
}