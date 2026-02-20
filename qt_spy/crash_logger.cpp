#include "crash_logger.h"

#ifdef _WIN32
#include <windows.h>
#include <dbghelp.h>
#include <stdio.h>
#include <time.h>

static const char *g_crashLogPath = nullptr;
static char g_crashLogPathBuf[1024];

static void getCrashLogPath()
{
    if (g_crashLogPath) return;
    wchar_t exePath[MAX_PATH] = {};
    if (GetModuleFileNameW(nullptr, exePath, MAX_PATH) == 0) {
        snprintf(g_crashLogPathBuf, sizeof(g_crashLogPathBuf), "qt_spy_crash.log");
        g_crashLogPath = g_crashLogPathBuf;
        return;
    }
    wchar_t *lastSlash = wcsrchr(exePath, L'\\');
    if (lastSlash) *(lastSlash + 1) = L'\0';
    else exePath[0] = L'\0';
    char dirUtf8[512] = {};
    int n = WideCharToMultiByte(CP_UTF8, 0, exePath, -1, dirUtf8, (int)sizeof(dirUtf8), nullptr, nullptr);
    if (n > 0)
        snprintf(g_crashLogPathBuf, sizeof(g_crashLogPathBuf), "%sqt_spy_crash.log", dirUtf8);
    else
        snprintf(g_crashLogPathBuf, sizeof(g_crashLogPathBuf), "qt_spy_crash.log");
    g_crashLogPath = g_crashLogPathBuf;
}

/** 解析地址所在模块的 DLL/exe 文件名，写入 moduleOut，最多 moduleLen 字节。 */
static void resolveAddressToModule(void *addr, char *moduleOut, int moduleLen)
{
    moduleOut[0] = '\0';
    MEMORY_BASIC_INFORMATION mbi = {};
    if (VirtualQuery(addr, &mbi, sizeof(mbi)) == 0 || !mbi.AllocationBase)
        return;
    wchar_t path[MAX_PATH] = {};
    if (GetModuleFileNameW((HMODULE)mbi.AllocationBase, path, MAX_PATH) == 0)
        return;
    char pathUtf8[MAX_PATH * 3] = {};
    if (WideCharToMultiByte(CP_UTF8, 0, path, -1, pathUtf8, (int)sizeof(pathUtf8), nullptr, nullptr) <= 0)
        return;
    const char *name = strrchr(pathUtf8, '\\');
    if (name) name++; else name = pathUtf8;
    strncpy(moduleOut, name, moduleLen - 1);
    moduleOut[moduleLen - 1] = '\0';
}

static void resolveAddressToLine(void *addr, char *fileOut, int fileLen, DWORD *lineOut)
{
    fileOut[0] = '\0';
    *lineOut = 0;
    HANDLE proc = GetCurrentProcess();
    if (!SymInitialize(proc, nullptr, TRUE))
        return;
    DWORD disp = 0;
    IMAGEHLP_LINE64 line = {};
    line.SizeOfStruct = sizeof(line);
    if (SymGetLineFromAddr64(proc, (DWORD64)(uintptr_t)addr, &disp, &line) && line.FileName) {
        strncpy(fileOut, line.FileName, fileLen - 1);
        fileOut[fileLen - 1] = '\0';
        *lineOut = (DWORD)line.LineNumber;
    }
    SymCleanup(proc);
}

static LONG WINAPI unhandledExceptionFilter(EXCEPTION_POINTERS *p)
{
    getCrashLogPath();
    void *crashAddr = p->ExceptionRecord->ExceptionAddress;
    DWORD code = p->ExceptionRecord->ExceptionCode;

    char module[256] = {};
    resolveAddressToModule(crashAddr, module, (int)sizeof(module));

    char file[512] = {};
    DWORD lineNum = 0;
    resolveAddressToLine(crashAddr, file, (int)sizeof(file), &lineNum);

    char msg[2048];
    int len = snprintf(msg, sizeof(msg),
        "[qt_spy crash] time=%lld code=0x%lX address=%p",
        (long long)time(nullptr), (unsigned long)code, crashAddr);
    if (module[0])
        len += snprintf(msg + len, sizeof(msg) - (size_t)len, " module=%s", module);
    if (file[0] && lineNum > 0)
        len += snprintf(msg + len, sizeof(msg) - (size_t)len, " file=%s line=%lu", file, (unsigned long)lineNum);
    len += snprintf(msg + len, sizeof(msg) - (size_t)len, "\r\n");
    if (len <= 0) len = (int)sizeof(msg);

    HANDLE h = CreateFileA(g_crashLogPath, GENERIC_WRITE, FILE_SHARE_READ, nullptr, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
    if (h != INVALID_HANDLE_VALUE) {
        SetFilePointer(h, 0, nullptr, FILE_END);
        DWORD written = 0;
        WriteFile(h, msg, (DWORD)(size_t)len, &written, nullptr);
        CloseHandle(h);
    }
    fprintf(stderr, "%.*s", len, msg);
    fflush(stderr);

    return EXCEPTION_EXECUTE_HANDLER;
}

#endif /* _WIN32 */

void installCrashLogger()
{
#ifdef _WIN32
    SetUnhandledExceptionFilter(unhandledExceptionFilter);
#else
    (void)0;
#endif
}
