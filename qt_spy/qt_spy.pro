QT       += core gui network
greaterThan(QT_MAJOR_VERSION, 4): QT += widgets
CONFIG   += c++17
TARGET    = qt_spy
TEMPLATE  = app
SOURCES  += main.cpp \
            mainwindow.cpp \
            uiarecorder.cpp \
            apiclient.cpp \
            protocol_register.cpp \
            crash_logger.cpp \
            uia_client/uia_client_guids.cpp
HEADERS  += mainwindow.h \
            uiarecorder.h \
            apiclient.h \
            protocol_register.h \
            crash_logger.h \
            uia_worker.h
win32 {
    DEFINES += UNICODE _UNICODE
    LIBS += -lole32 -loleaut32 -loleacc -lpsapi -lshell32 -ldbghelp
}
