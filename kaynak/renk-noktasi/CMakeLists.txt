# Dolphin'in renk noktası eklentisi. Containerfile'daki ayrı aşamada derle.sh ile derlenir.
# ECM bilerek kullanılmıyor: tek dosyalık eklentide gereği yok, eksilince derleme de bozulmaz.
cmake_minimum_required(VERSION 3.20)
project(arristo-renk-noktasi LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
set(CMAKE_AUTOMOC ON)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)
set(CMAKE_CXX_VISIBILITY_PRESET hidden)
if(NOT CMAKE_BUILD_TYPE)
    set(CMAKE_BUILD_TYPE Release)
endif()

find_package(Qt6 REQUIRED COMPONENTS Core DBus Widgets)
find_package(KF6KIO REQUIRED)

add_compile_options(-Wall -Wextra)
add_compile_definitions(QT_NO_CAST_TO_ASCII QT_NO_CAST_FROM_ASCII QT_NO_KEYWORDS)

add_library(arristo_renk_noktasi MODULE renk_noktasi.cpp renk_okuyucu.cpp tek_sira.cpp)
set_target_properties(arristo_renk_noktasi PROPERTIES PREFIX "")
target_link_libraries(arristo_renk_noktasi PRIVATE Qt6::Core Qt6::DBus Qt6::Widgets KF6::KIOCore)
target_link_options(arristo_renk_noktasi PRIVATE -Wl,--no-undefined)

add_executable(arristo-renk-dene dene.cpp)
target_link_libraries(arristo-renk-dene PRIVATE Qt6::Core KF6::KIOCore)
