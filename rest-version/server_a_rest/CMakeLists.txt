cmake_minimum_required(VERSION 3.16)
project(forca_server_a_rest)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_FLAGS "${CMAKE_CXX_FLAGS} -Wall -Wextra")

# Encontrar pacotes necessários
find_package(PkgConfig REQUIRED)
pkg_check_modules(JSONCPP REQUIRED jsoncpp)

# Adicionar o executável
add_executable(forca_server_a_rest forca_server_rest.cpp)

# Linkar bibliotecas
target_link_libraries(forca_server_a_rest 
    ${JSONCPP_LIBRARIES}
    pthread
)

# Incluir diretórios
target_include_directories(forca_server_a_rest PRIVATE ${JSONCPP_INCLUDE_DIRS})
target_compile_options(forca_server_a_rest PRIVATE ${JSONCPP_CFLAGS_OTHER})
