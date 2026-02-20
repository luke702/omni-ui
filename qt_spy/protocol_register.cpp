#include "protocol_register.h"
#include <QCoreApplication>
#include <QDir>

#ifdef Q_OS_WIN
#include <windows.h>
#endif

bool registerQtSpyProtocol()
{
#ifdef Q_OS_WIN
    const QString exePath = QDir::toNativeSeparators(QCoreApplication::applicationFilePath());
    if (exePath.isEmpty())
        return false;

    // Command line for protocol: "C:\path\to\qt_spy.exe" "%1"
    const QString command = QStringLiteral("\"%1\" \"%2\"").arg(exePath, QStringLiteral("%1"));
    const std::wstring cmdW = command.toStdWString();

    HKEY hKeyRoot = nullptr;
    if (RegCreateKeyExW(HKEY_CURRENT_USER, L"Software\\Classes\\qtspy", 0, nullptr,
                       REG_OPTION_NON_VOLATILE, KEY_WRITE, nullptr, &hKeyRoot, nullptr) != ERROR_SUCCESS)
        return false;

    const wchar_t *urlDesc = L"URL:Qt Spy Protocol";
    RegSetValueExW(hKeyRoot, nullptr, 0, REG_SZ, reinterpret_cast<const BYTE *>(urlDesc),
                  static_cast<DWORD>((wcslen(urlDesc) + 1) * sizeof(wchar_t)));

    const wchar_t urlProtocol[] = L"";
    RegSetValueExW(hKeyRoot, L"URL Protocol", 0, REG_SZ, reinterpret_cast<const BYTE *>(urlProtocol), sizeof(urlProtocol));

    HKEY hKeyCmd = nullptr;
    if (RegCreateKeyExW(hKeyRoot, L"shell\\open\\command", 0, nullptr,
                        REG_OPTION_NON_VOLATILE, KEY_WRITE, nullptr, &hKeyCmd, nullptr) != ERROR_SUCCESS) {
        RegCloseKey(hKeyRoot);
        return false;
    }

    RegSetValueExW(hKeyCmd, nullptr, 0, REG_SZ,
                  reinterpret_cast<const BYTE *>(cmdW.c_str()),
                  static_cast<DWORD>((cmdW.size() + 1) * sizeof(wchar_t)));

    RegCloseKey(hKeyCmd);
    RegCloseKey(hKeyRoot);
    return true;
#else
    return false;
#endif
}
