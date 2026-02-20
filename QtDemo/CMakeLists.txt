cmake_minimum_required(VERSION 3.10)
project(BookManager LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 11)
set(CMAKE_AUTOMOC ON)
set(CMAKE_AUTORCC ON)
set(CMAKE_AUTOUIC ON)

find_package(Qt5 COMPONENTS Core Widgets Sql REQUIRED)

add_executable(BookManager
    main.cpp
    mainwindow.cpp
    logindialog.cpp
)

target_link_libraries(BookManager
    Qt5::Core
    Qt5::Widgets
    Qt5::Sql
)
