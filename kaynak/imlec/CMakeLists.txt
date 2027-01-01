# Sallayınca büyüyen imleç. Containerfile'daki ayrı aşamada derle.sh ile derlenir.
cmake_minimum_required(VERSION 3.20)
project(arristo-imlec LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOMOC ON)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)

find_package(ECM REQUIRED NO_MODULE)
list(APPEND CMAKE_MODULE_PATH ${ECM_MODULE_PATH})
find_package(Qt6 REQUIRED COMPONENTS Core Gui Widgets DBus Quick)
find_package(KF6CoreAddons REQUIRED)
find_package(KF6Config REQUIRED)
find_package(KWin REQUIRED)

add_library(arristo_imlec MODULE main.cpp shakecursor.cpp shakedetector.cpp)
set_target_properties(arristo_imlec PROPERTIES PREFIX "")
kconfig_add_kcfg_files(arristo_imlec shakecursorconfig.kcfgc)
target_include_directories(arristo_imlec PRIVATE ${CMAKE_CURRENT_SOURCE_DIR} ${CMAKE_CURRENT_BINARY_DIR})
target_link_libraries(arristo_imlec PRIVATE KWin::kwin KF6::CoreAddons KF6::ConfigCore KF6::ConfigGui Qt6::Core Qt6::Gui)
target_link_options(arristo_imlec PRIVATE -Wl,--no-undefined)
