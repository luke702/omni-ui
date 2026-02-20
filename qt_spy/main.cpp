#include "mainwindow.h"
#include "protocol_register.h"
#include "crash_logger.h"
#include <QApplication>
#include <QString>
#include <QUrl>
#include <QUrlQuery>

#ifdef Q_OS_WIN
#include <windows.h>
#include <shellapi.h>
#endif

/** 若 URL 可解析且 baseUrl 以 http 开头则视为有效，用于选择正确编码 */
static bool isProtocolUrlValid(const QString &url)
{
    if (url.isEmpty() || !url.startsWith(QStringLiteral("qtspy://"), Qt::CaseInsensitive))
        return false;
    QUrl u(url);
    if (!u.isValid())
        return false;
    QString base = QUrlQuery(u).queryItemValue(QStringLiteral("baseUrl")).trimmed();
    return base.startsWith(QStringLiteral("http://"), Qt::CaseInsensitive)
        || base.startsWith(QStringLiteral("https://"), Qt::CaseInsensitive);
}

int main(int argc, char *argv[])
{
    installCrashLogger();
    QApplication a(argc, argv);
    a.setApplicationName(QStringLiteral("QtSpy"));
    a.setOrganizationName(QStringLiteral("ClaudeProject"));

#ifdef Q_OS_WIN
    registerQtSpyProtocol();
#endif

    MainWindow w;
    w.show();

#ifdef Q_OS_WIN
    int wargc = 0;
    LPWSTR *wargv = CommandLineToArgvW(GetCommandLineW(), &wargc);
    if (wargv && wargc >= 2) {
        QString arg = QString::fromWCharArray(wargv[1]);
        LocalFree(wargv);
        if (arg.startsWith(QStringLiteral("qtspy://"), Qt::CaseInsensitive)) {
            if (!isProtocolUrlValid(arg)) {
                /* 尝试 1：错误 Unicode -> 本地字节 -> 按 UTF-8 解释（系统代码页误当 UTF-8 时） */
                QString argUtf8 = QString::fromUtf8(arg.toLocal8Bit());
                if (isProtocolUrlValid(argUtf8)) {
                    arg = argUtf8;
                } else if (argc >= 2) {
                    /* 尝试 2：argv[1] 直接按 UTF-8（部分协议实现传 UTF-8 字节） */
                    QString argFromArgv = QString::fromUtf8(argv[1]);
                    if (isProtocolUrlValid(argFromArgv))
                        arg = argFromArgv;
                }
            }
            w.fillFromProtocolUrl(arg, true);
        }
    } else if (wargv) {
        LocalFree(wargv);
    }
#else
    if (argc >= 2) {
        QString arg = QString::fromUtf8(argv[1]);
        if (arg.startsWith(QStringLiteral("qtspy://"), Qt::CaseInsensitive))
            w.fillFromProtocolUrl(arg, true);
    }
#endif

    return a.exec();
}
