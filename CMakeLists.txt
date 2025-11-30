cmake_minimum_required(VERSION 3.15)
project(grpc_forca)

find_package(PkgConfig REQUIRED)
pkg_check_modules(Protobuf REQUIRED protobuf)
pkg_check_modules(GRPC REQUIRED grpc++)

find_program(PROTOC_EXECUTABLE protoc)
find_program(GRPC_CPP_PLUGIN_EXECUTABLE grpc_cpp_plugin)

# ... (seção add_custom_command sem alterações) ...
add_custom_command(
    OUTPUT  ${CMAKE_CURRENT_BINARY_DIR}/forca.pb.cc
            ${CMAKE_CURRENT_BINARY_DIR}/forca.pb.h
            ${CMAKE_CURRENT_BINARY_DIR}/forca.grpc.pb.cc
            ${CMAKE_CURRENT_BINARY_DIR}/forca.grpc.pb.h
    COMMAND ${PROTOC_EXECUTABLE}
        --cpp_out=${CMAKE_CURRENT_BINARY_DIR}
        --grpc_out=${CMAKE_CURRENT_BINARY_DIR}
        --plugin=protoc-gen-grpc=${GRPC_CPP_PLUGIN_EXECUTABLE}
        -I ${CMAKE_CURRENT_SOURCE_DIR}/proto
        ${CMAKE_CURRENT_SOURCE_DIR}/proto/forca.proto
    DEPENDS ${CMAKE_CURRENT_SOURCE_DIR}/proto/forca.proto
)

set(PROTO_GENERATED_FILES
    ${CMAKE_CURRENT_BINARY_DIR}/forca.pb.cc
    ${CMAKE_CURRENT_BINARY_DIR}/forca.grpc.pb.cc
)

add_executable(forca_server server_a/forca_server.cc ${PROTO_GENERATED_FILES})
target_include_directories(forca_server PRIVATE ${CMAKE_CURRENT_BINARY_DIR} ${GRPC_INCLUDE_DIRS} ${Protobuf_INCLUDE_DIRS})
target_link_libraries(forca_server PRIVATE ${GRPC_LIBRARIES} ${Protobuf_LIBRARIES} -static-libstdc++)

# ADICIONE A LINHA ABAIXO PARA FORÇAR LINKAGEM ESTÁTICA DAS DEPENDÊNCIAS
set(BUILD_SHARED_LIBS OFF)

include(FetchContent)
FetchContent_Declare(
  json
  GIT_REPOSITORY https://github.com/nlohmann/json.git
  GIT_TAG v3.10.5
)
FetchContent_MakeAvailable(json)

FetchContent_Declare(
    cpr
    GIT_REPOSITORY https://github.com/libcpr/cpr.git
    GIT_TAG 1.9.0
)
FetchContent_MakeAvailable(cpr)

add_executable(dicas_server server_b/dicas_server.cc ${PROTO_GENERATED_FILES})
target_include_directories(dicas_server PRIVATE ${CMAKE_CURRENT_BINARY_DIR} ${GRPC_INCLUDE_DIRS} ${Protobuf_INCLUDE_DIRS})
target_link_libraries(dicas_server PRIVATE ${GRPC_LIBRARIES} ${Protobuf_LIBRARIES} cpr::cpr nlohmann_json::nlohmann_json -static-libstdc++)