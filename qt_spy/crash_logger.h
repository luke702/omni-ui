#ifndef CRASH_LOGGER_H
#define CRASH_LOGGER_H

/** 安装未处理异常过滤器，崩溃时将异常码、地址及若有可能的文件:行号写入 qt_spy_crash.log（与 exe 同目录），并打印到 stderr。仅 Windows 有效。 */
void installCrashLogger();

#endif
