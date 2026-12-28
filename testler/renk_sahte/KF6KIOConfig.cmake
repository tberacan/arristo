# Testler için sahte KIO: KDE paketleri olmayan makinede gerçek CMakeLists.txt derlensin diye.
if(NOT TARGET KF6::KIOCore)
    add_library(sahte_kio SHARED "${CMAKE_CURRENT_LIST_DIR}/koverlayiconplugin.cpp" "${CMAKE_CURRENT_LIST_DIR}/koverlayiconplugin.h")
    set_target_properties(sahte_kio PROPERTIES CXX_VISIBILITY_PRESET default AUTOMOC ON)
    target_include_directories(sahte_kio PUBLIC "${CMAKE_CURRENT_LIST_DIR}")
    target_link_libraries(sahte_kio PUBLIC Qt6::Core)
    add_library(KF6::KIOCore ALIAS sahte_kio)
endif()
