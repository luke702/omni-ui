#include "uiarecorder.h"
#include "uia_worker.h"
#include <QCoreApplication>
#include <QEventLoop>
#include <QFileInfo>
#include <QMetaObject>
#include <QDateTime>
#include <QPointer>
#include <QThread>
#include <QTimer>
#include <QVariantList>
#include <exception>
#include <atomic>

#ifdef Q_OS_WIN
#include <windows.h>
#include <shellapi.h>
#include <shlobj.h>
#include <sddl.h>
#include <lmcons.h>
#include <accctrl.h>
#include <aclapi.h>
#include <Psapi.h>
#include <oleacc.h>
// 注意：MinGW 自带的 uiautomation*.h 通常只包含常量/Provider 接口，不包含 IUIAutomation 客户端接口定义。
// 若系统头未定义客户端接口，则使用项目内 uia_client 头文件，以保证在未安装 Windows SDK 的 MinGW 下也能启用 UIA 录制。
#include <uiautomation.h>
#if !defined(__IUIAutomation_INTERFACE_DEFINED__) && !defined(__IUIAutomationElement_INTERFACE_DEFINED__)
#include "uia_client/UIAutomationClient.h"
#endif

#if defined(__IUIAutomation_INTERFACE_DEFINED__) || defined(__IUIAutomationElement_INTERFACE_DEFINED__)
#define QTSPY_HAS_UIA_CLIENT 1
#else
#define QTSPY_HAS_UIA_CLIENT 0
#endif
#ifndef EVENT_OBJECT_VALUECHANGED
#ifdef EVENT_OBJECT_VALUECHANGE
#define EVENT_OBJECT_VALUECHANGED EVENT_OBJECT_VALUECHANGE
#else
#define EVENT_OBJECT_VALUECHANGED 0x8002
#endif
#endif

// 根据 pid 获取进程主模块完整路径（用于与目标 exe 比对）
static QString getExePathFromPid(DWORD pid)
{
    HANDLE hProcess = OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, FALSE, pid);
    if (!hProcess) return QString();
    wchar_t path[MAX_PATH] = {};
    DWORD size = MAX_PATH;
    if (!GetModuleFileNameExW(hProcess, nullptr, path, size)) {
        CloseHandle(hProcess);
        return QString();
    }
    CloseHandle(hProcess);
    return QString::fromWCharArray(path).trimmed();
}

// 判断进程是否为目标 exe：比较文件名（不区分大小写）
static bool isTargetExe(const QString &exePath, const QString &targetExe)
{
    if (targetExe.isEmpty() || exePath.isEmpty()) return false;
    QFileInfo fiExe(exePath), fiTarget(targetExe.trimmed());
    return fiExe.fileName().compare(fiTarget.fileName(), Qt::CaseInsensitive) == 0;
}



// 根据 hwnd/pid 获取“进程名 + 窗口标题”描述，供界面显示“当前捕获目标”
static QString getProcessInfoFromWindow(HWND hwnd, DWORD pid)
{
    QString exeName;
    HANDLE hProcess = OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, FALSE, pid);
    if (hProcess) {
        wchar_t path[MAX_PATH] = {};
        DWORD size = MAX_PATH;
        if (GetModuleFileNameExW(hProcess, nullptr, path, size)) {
            const wchar_t *base = wcsrchr(path, L'\\');
            exeName = base ? QString::fromWCharArray(base + 1) : QString::fromWCharArray(path);
        }
        CloseHandle(hProcess);
    }
    if (exeName.isEmpty()) exeName = QStringLiteral("(PID %1)").arg(pid);

    wchar_t title[512] = {};
    GetWindowTextW(hwnd, title, 512);
    QString windowTitle = QString::fromWCharArray(title).trimmed();

    if (windowTitle.isEmpty())
        return QStringLiteral("%1 [PID %2]").arg(exeName).arg(pid);
    return QStringLiteral("%1 [PID %2] — %3").arg(exeName).arg(pid).arg(windowTitle);
}
#endif

struct UiaRecorder::Impl {
#ifdef Q_OS_WIN
    HHOOK hMouseHook = nullptr;
    static LRESULT CALLBACK mouseHookCallback(int nCode, WPARAM wParam, LPARAM lParam);
    static UiaRecorder *recorder;

    // UI Automation (严格模式) - 仅在具备 UIA Client 接口头文件时启用
    bool useUia = false;
#if QTSPY_HAS_UIA_CLIENT
    IUIAutomation *automation = nullptr;
    IUIAutomationElement *uiaRoot = nullptr;
    IUIAutomationElement *lastEditElement = nullptr; // AddRef'ed
    QString lastEditAutomationId;
    QString lastEditName;
    QString lastEditClassName;
    int lastEditControlTypeId = 0;

    IUIAutomationFocusChangedEventHandler *focusHandler = nullptr;
    IUIAutomationPropertyChangedEventHandler *propHandler = nullptr;
#endif
#endif
};

#ifdef Q_OS_WIN
UiaRecorder *UiaRecorder::Impl::recorder = nullptr;

// 线程安全的 recorder 指针（safeGetRecorder 与 safeSetRecorder 必须共用同一静态变量，否则钩子回调无法拿到 recorder）
static std::atomic<UiaRecorder*> g_safeRecorder{nullptr};

static UiaRecorder* safeGetRecorder()
{
    return g_safeRecorder.load(std::memory_order_acquire);
}

static void safeSetRecorder(UiaRecorder* recorder)
{
    g_safeRecorder.store(recorder, std::memory_order_release);
}

static QString _bstrToQString(BSTR s)
{
    if (!s) return QString();
    QString out = QString::fromWCharArray(s);
    SysFreeString(s);
    return out.trimmed();
}

#if QTSPY_HAS_UIA_CLIENT
static QString _uiaGetValue(IUIAutomationElement *el)
{
    if (!el) return QString();
    IUIAutomationValuePattern *vp = nullptr;
    HRESULT hr = el->GetCurrentPatternAs(UIA_ValuePatternId, IID_IUIAutomationValuePattern, (void **)&vp);
    if (SUCCEEDED(hr) && vp) {
        BSTR bstr = nullptr;
        if (SUCCEEDED(vp->get_CurrentValue(&bstr))) {
            vp->Release();
            return _bstrToQString(bstr);
        }
        vp->Release();
    }
    // 兜底：尝试读取 Name（部分控件值暴露在 Name）
    BSTR name = nullptr;
    if (SUCCEEDED(el->get_CurrentName(&name))) {
        return _bstrToQString(name);
    }
    return QString();
}
#else
static QString _uiaGetValue(void *)
{
    return QString();
}
#endif

static QVariantList _rectToList(const RECT &r)
{
    QVariantList out;
    out.reserve(4);
    out << (int)r.left << (int)r.top << (int)r.right << (int)r.bottom;
    return out;
}

static QVariantList _pointToList(int x, int y)
{
    QVariantList out;
    out.reserve(2);
    out << x << y;
    return out;
}

static QVariantList _relPointToList(double rx, double ry)
{
    QVariantList out;
    out.reserve(2);
    out << rx << ry;
    return out;
}

static double _clamp01(double v)
{
    if (v < 0.0) return 0.0;
    if (v > 1.0) return 1.0;
    return v;
}

static QString _uiaControlTypeName(int typeId)
{
    switch (typeId) {
    case 50000: return QStringLiteral("Button");
    case 50002: return QStringLiteral("CheckBox");
    case 50003: return QStringLiteral("ComboBox");
    case 50004: return QStringLiteral("Edit");
    case 50007: return QStringLiteral("ListItem");
    case 50008: return QStringLiteral("List");
    case 50011: return QStringLiteral("MenuItem");
    case 50032: return QStringLiteral("Window");
    case 50033: return QStringLiteral("Pane");
    default: return QStringLiteral("Custom");
    }
}

#if QTSPY_HAS_UIA_CLIENT
static QVariantList _uiaBuildPath(IUIAutomation *automation, IUIAutomationElement *el, HWND topHwnd)
{
    QVariantList out;
    if (!automation || !el || !topHwnd) return out;

    IUIAutomationTreeWalker *walker = nullptr;
    if (FAILED(automation->get_ControlViewWalker(&walker)) || !walker)
        return out;

    const int MAX_DEPTH = 12;
    QList<IUIAutomationElement *> chain;
    chain.reserve(MAX_DEPTH);

    IUIAutomationElement *cur = el;
    cur->AddRef();
    for (int depth = 0; depth < MAX_DEPTH && cur; ++depth) {
        chain.append(cur);

        UIA_HWND hwndCur = 0;
        cur->get_CurrentNativeWindowHandle(&hwndCur);
        int ct = 0;
        cur->get_CurrentControlType(&ct);
        if ((HWND)(uintptr_t)hwndCur == topHwnd && ct == 50032) {
            break;
        }

        IUIAutomationElement *parent = nullptr;
        HRESULT hr = walker->GetParentElement(cur, &parent);
        if (FAILED(hr) || !parent) break;
        cur = parent; // already AddRef'ed by API
    }

    std::reverse(chain.begin(), chain.end());

    for (int i = 0; i < chain.size(); ++i) {
        IUIAutomationElement *node = chain[i];
        if (!node) continue;

        int ct = 0;
        node->get_CurrentControlType(&ct);
        QString ctName = _uiaControlTypeName(ct);

        BSTR bAuto = nullptr, bName = nullptr, bClass = nullptr;
        node->get_CurrentAutomationId(&bAuto);
        node->get_CurrentName(&bName);
        node->get_CurrentClassName(&bClass);
        QString autoId = _bstrToQString(bAuto);
        QString name = _bstrToQString(bName);
        QString className = _bstrToQString(bClass);

        int idx = 0;
        if (i > 0) {
            IUIAutomationElement *parent = chain[i - 1];
            if (parent) {
                IUIAutomationElement *child = nullptr;
                if (SUCCEEDED(walker->GetFirstChildElement(parent, &child)) && child) {
                    int sameTypeCount = 0;
                    while (child) {
                        int ctChild = 0;
                        child->get_CurrentControlType(&ctChild);
                        if (ctChild == ct) {
                            BOOL same = FALSE;
                            automation->CompareElements(child, node, &same);
                            if (same) {
                                idx = sameTypeCount;
                                child->Release();
                                break;
                            }
                            sameTypeCount++;
                        }
                        IUIAutomationElement *next = nullptr;
                        walker->GetNextSiblingElement(child, &next);
                        child->Release();
                        child = next;
                    }
                }
            }
        }

        QVariantMap seg;
        seg.insert(QStringLiteral("ControlType"), ctName);
        if (!autoId.isEmpty()) seg.insert(QStringLiteral("AutomationId"), autoId);
        if (!name.isEmpty()) seg.insert(QStringLiteral("Name"), name);
        if (!className.isEmpty()) seg.insert(QStringLiteral("ClassName"), className);
        seg.insert(QStringLiteral("idx"), idx);
        out.append(seg);
    }

    for (auto *p : chain) {
        if (p) p->Release();
    }
    walker->Release();
    return out;
}
#else
static QVariantList _uiaBuildPath(void *, void *, HWND)
{
    return {};
}
#endif

#if QTSPY_HAS_UIA_CLIENT
static QVariantMap _uiaBuildExtrasFromElement(IUIAutomation *automation, IUIAutomationElement *el, HWND topHwnd)
{
    QVariantMap extras;
    if (!el) return extras;

    RECT r = {};
    if (SUCCEEDED(el->get_CurrentBoundingRectangle(&r))) {
        if (r.right > r.left && r.bottom > r.top)
            extras.insert(QStringLiteral("rect"), _rectToList(r));
    }

    POINT pt = {};
    BOOL gotClickable = FALSE;
    HRESULT hrPt = el->GetClickablePoint(&pt, &gotClickable);
    if (SUCCEEDED(hrPt) && gotClickable) {
        extras.insert(QStringLiteral("click_point_screen"), _pointToList((int)pt.x, (int)pt.y));
    } else if (extras.contains(QStringLiteral("rect"))) {
        QVariantList rl = extras.value(QStringLiteral("rect")).toList();
        if (rl.size() == 4) {
            int l = rl[0].toInt(), t = rl[1].toInt(), rr = rl[2].toInt(), bb = rl[3].toInt();
            extras.insert(QStringLiteral("click_point_screen"), _pointToList((l + rr) / 2, (t + bb) / 2));
        }
    }

    if (topHwnd && extras.contains(QStringLiteral("click_point_screen"))) {
        RECT wr = {};
        if (GetWindowRect(topHwnd, &wr)) {
            int w = (wr.right - wr.left);
            int h = (wr.bottom - wr.top);
            if (w > 0 && h > 0) {
                QVariantList p = extras.value(QStringLiteral("click_point_screen")).toList();
                if (p.size() == 2) {
                    int x = p[0].toInt();
                    int y = p[1].toInt();
                    double rx = _clamp01((double)(x - wr.left) / (double)w);
                    double ry = _clamp01((double)(y - wr.top) / (double)h);
                    extras.insert(QStringLiteral("click_point_rel"), _relPointToList(rx, ry));
                }
            }
        }
    }

    if (automation && topHwnd) {
        QVariantList path = _uiaBuildPath(automation, el, topHwnd);
        if (!path.isEmpty())
            extras.insert(QStringLiteral("path"), path);
    }

    return extras;
}
#else
static QVariantMap _uiaBuildExtrasFromElement(void *, void *, HWND)
{
    return {};
}
#endif

struct _UiaInfo {
    int pid = 0;
    qint64 hwnd = 0;
    int controlTypeId = 0;
    QString automationId;
    QString name;
    QString className;
    QString value;
};

#if QTSPY_HAS_UIA_CLIENT
static bool _extractUiaInfo(IUIAutomationElement *el, _UiaInfo *out, bool withValue)
{
    if (!el || !out) return false;
    out->pid = 0;
    out->hwnd = 0;
    out->controlTypeId = 0;
    out->automationId.clear();
    out->name.clear();
    out->className.clear();
    out->value.clear();

    int pid = 0;
    if (FAILED(el->get_CurrentProcessId(&pid))) pid = 0;
    out->pid = pid;

    UIA_HWND hwnd = 0;
    if (FAILED(el->get_CurrentNativeWindowHandle(&hwnd))) hwnd = 0;
    out->hwnd = static_cast<qint64>(reinterpret_cast<qint64>(hwnd));

    int ct = 0;
    if (FAILED(el->get_CurrentControlType(&ct))) ct = 0;
    out->controlTypeId = ct;

    BSTR bAuto = nullptr;
    if (SUCCEEDED(el->get_CurrentAutomationId(&bAuto))) out->automationId = _bstrToQString(bAuto);
    BSTR bName = nullptr;
    if (SUCCEEDED(el->get_CurrentName(&bName))) out->name = _bstrToQString(bName);
    BSTR bClass = nullptr;
    if (SUCCEEDED(el->get_CurrentClassName(&bClass))) out->className = _bstrToQString(bClass);

    if (withValue) out->value = _uiaGetValue(el);
    return true;
}
#else
static bool _extractUiaInfo(void *, _UiaInfo *, bool)
{
    return false;
}
#endif

#if QTSPY_HAS_UIA_CLIENT
class _FocusChangedHandler final : public IUIAutomationFocusChangedEventHandler {
public:
    /** automation 可选：由 UiaWorker 创建时传入，否则从 m_rec->uiaAutomation() 取。 */
    _FocusChangedHandler(UiaRecorder *rec, const QString &targetExe, IUIAutomation *automation = nullptr)
        : m_rec(rec), m_targetExe(targetExe), m_automation(automation)
    {}

    ~_FocusChangedHandler()
    {
        if (m_lastEditElement) {
            m_lastEditElement->Release();
            m_lastEditElement = nullptr;
        }
    }

    ULONG STDMETHODCALLTYPE AddRef() override { return (ULONG)InterlockedIncrement(&m_ref); }
    ULONG STDMETHODCALLTYPE Release() override {
        LONG r = InterlockedDecrement(&m_ref);
        if (r == 0) delete this;
        return (ULONG)r;
    }
    HRESULT STDMETHODCALLTYPE QueryInterface(REFIID riid, void **ppvObject) override {
        if (!ppvObject) return E_POINTER;
        *ppvObject = nullptr;
        if (riid == IID_IUnknown || riid == IID_IUIAutomationFocusChangedEventHandler) {
            *ppvObject = static_cast<IUIAutomationFocusChangedEventHandler *>(this);
            AddRef();
            return S_OK;
        }
        return E_NOINTERFACE;
    }

    HRESULT STDMETHODCALLTYPE HandleFocusChangedEvent(IUIAutomationElement *sender) override {
        // 安全检查：确保UiaRecorder对象仍然有效
        if (!m_rec || !sender) return S_OK;
        
        // 检查录制状态
        if (!m_rec->isActive()) return S_OK;
        
        // 检查静态引用是否仍然指向当前对象
        if (safeGetRecorder() != m_rec) return S_OK;

        _UiaInfo info;
        if (!_extractUiaInfo(sender, &info, false)) return S_OK;
        if (info.pid <= 0 || info.pid == (int)GetCurrentProcessId()) return S_OK;
        QString exePath = getExePathFromPid((DWORD)info.pid);
        if (!isTargetExe(exePath, m_targetExe)) return S_OK;

        HWND hwnd = (HWND)(uintptr_t)info.hwnd;
        if (hwnd) {
            QString processInfo = getProcessInfoFromWindow(hwnd, (DWORD)info.pid);
            // 再次检查对象有效性
            if (m_rec && m_rec->isActive() && safeGetRecorder() == m_rec) {
                QMetaObject::invokeMethod(m_rec, "emitTargetWindow", Qt::QueuedConnection, Q_ARG(QString, processInfo));
            }
        }

        if (m_lastEditElement) {
            QString prevValue = _uiaGetValue(m_lastEditElement);
            if (!prevValue.isEmpty()) {
                // 再次检查对象有效性
                if (m_rec && m_rec->isActive() && safeGetRecorder() == m_rec) {
                    QMetaObject::invokeMethod(m_rec, "emitFillStepWithValue", Qt::QueuedConnection,
                        Q_ARG(QString, m_lastEditAutomationId),
                        Q_ARG(QString, m_lastEditName),
                        Q_ARG(QString, m_lastEditClassName),
                        Q_ARG(int, m_lastEditControlTypeId),
                        Q_ARG(QString, prevValue));
                }
            }
            m_lastEditElement->Release();
            m_lastEditElement = nullptr;
            m_lastEditAutomationId.clear();
            m_lastEditName.clear();
            m_lastEditClassName.clear();
            m_lastEditControlTypeId = 0;
        }

        const bool isEdit = (info.controlTypeId == UIA_EditControlTypeId || info.controlTypeId == 50004);
        if (isEdit) {
            HWND native = (HWND)(uintptr_t)info.hwnd;
            HWND top = native ? GetAncestor(native, GA_ROOT) : nullptr;
            IUIAutomation *aut = m_automation ? m_automation : (m_rec ? (IUIAutomation *)m_rec->uiaAutomation() : nullptr);
            QVariantMap extras = _uiaBuildExtrasFromElement(aut, sender, top);

            // 再次检查对象有效性
            if (m_rec && m_rec->isActive() && safeGetRecorder() == m_rec) {
                QMetaObject::invokeMethod(m_rec, "emitStepFromUiaEx", Qt::QueuedConnection,
                    Q_ARG(QString, info.automationId),
                    Q_ARG(QString, info.name),
                    Q_ARG(QString, info.className),
                    Q_ARG(int, info.controlTypeId),
                    Q_ARG(QString, QString()),
                    Q_ARG(QVariantMap, extras));
                QMetaObject::invokeMethod(m_rec, "scheduleEditValuePoll", Qt::QueuedConnection,
                    Q_ARG(QString, info.automationId),
                    Q_ARG(QString, info.name),
                    Q_ARG(QString, info.className),
                    Q_ARG(int, info.controlTypeId));
            }

            sender->AddRef();
            m_lastEditElement = sender;
            m_lastEditAutomationId = info.automationId;
            m_lastEditName = info.name;
            m_lastEditClassName = info.className;
            m_lastEditControlTypeId = info.controlTypeId;
        }
        return S_OK;
    }

private:
    LONG m_ref = 1;
    UiaRecorder *m_rec = nullptr;
    QString m_targetExe;
    IUIAutomation *m_automation = nullptr;

    IUIAutomationElement *m_lastEditElement = nullptr; // AddRef'ed
    QString m_lastEditAutomationId;
    QString m_lastEditName;
    QString m_lastEditClassName;
    int m_lastEditControlTypeId = 0;
};
#endif

#if QTSPY_HAS_UIA_CLIENT
class _PropChangedHandler final : public IUIAutomationPropertyChangedEventHandler {
public:
    _PropChangedHandler(UiaRecorder *rec, const QString &targetExe)
        : m_rec(rec), m_targetExe(targetExe)
    {}

    ULONG STDMETHODCALLTYPE AddRef() override { return (ULONG)InterlockedIncrement(&m_ref); }
    ULONG STDMETHODCALLTYPE Release() override {
        LONG r = InterlockedDecrement(&m_ref);
        if (r == 0) delete this;
        return (ULONG)r;
    }
    HRESULT STDMETHODCALLTYPE QueryInterface(REFIID riid, void **ppvObject) override {
        if (!ppvObject) return E_POINTER;
        *ppvObject = nullptr;
        if (riid == IID_IUnknown || riid == IID_IUIAutomationPropertyChangedEventHandler) {
            *ppvObject = static_cast<IUIAutomationPropertyChangedEventHandler *>(this);
            AddRef();
            return S_OK;
        }
        return E_NOINTERFACE;
    }

    HRESULT STDMETHODCALLTYPE HandlePropertyChangedEvent(IUIAutomationElement *sender, PROPERTYID propertyId, VARIANT newValue) override {
        // 安全检查：确保UiaRecorder对象仍然有效
        if (!m_rec || !sender) return S_OK;
        
        // 检查录制状态
        if (!m_rec->isActive()) return S_OK;
        
        // 检查静态引用是否仍然指向当前对象
        if (safeGetRecorder() != m_rec) return S_OK;
        
        if (propertyId != UIA_ValueValuePropertyId) return S_OK;

        _UiaInfo info;
        if (!_extractUiaInfo(sender, &info, false)) return S_OK;
        if (info.pid <= 0 || info.pid == (int)GetCurrentProcessId()) return S_OK;
        QString exePath = getExePathFromPid((DWORD)info.pid);
        if (!isTargetExe(exePath, m_targetExe)) return S_OK;

        const bool isEdit = (info.controlTypeId == UIA_EditControlTypeId || info.controlTypeId == 50004);
        if (!isEdit) return S_OK;

        QString value;
        if (newValue.vt == VT_BSTR && newValue.bstrVal) {
            value = QString::fromWCharArray(newValue.bstrVal).trimmed();
        }
        if (value.isEmpty()) value = _uiaGetValue(sender);
        if (value.isEmpty()) return S_OK;

        // 再次检查对象有效性
        if (m_rec && m_rec->isActive() && safeGetRecorder() == m_rec) {
            QMetaObject::invokeMethod(m_rec, "enqueueValueChange", Qt::QueuedConnection,
                Q_ARG(QString, info.automationId),
                Q_ARG(QString, info.name),
                Q_ARG(QString, info.className),
                Q_ARG(int, info.controlTypeId),
                Q_ARG(QString, value));
        }
        return S_OK;
    }

private:
    LONG m_ref = 1;
    UiaRecorder *m_rec = nullptr;
    QString m_targetExe;
};
#endif

// ---------- UiaWorker：在独立 MTA 线程中执行所有 UIA 调用（符合微软 uiauto-threading 文档） ----------
#ifdef Q_OS_WIN
#if QTSPY_HAS_UIA_CLIENT
struct UiaWorker::Impl {
    IUIAutomation *automation = nullptr;
    IUIAutomationElement *uiaRoot = nullptr;
    IUIAutomationFocusChangedEventHandler *focusHandler = nullptr;
    IUIAutomationPropertyChangedEventHandler *propHandler = nullptr;
};
#endif
#endif

UiaWorker::UiaWorker(QObject *parent) : QObject(parent)
{
#ifdef Q_OS_WIN
#if QTSPY_HAS_UIA_CLIENT
    m_impl = new UiaWorker::Impl;
#else
    m_impl = nullptr;
#endif
#else
    m_impl = nullptr;
#endif
}

UiaWorker::~UiaWorker()
{
#ifdef Q_OS_WIN
#if QTSPY_HAS_UIA_CLIENT
    if (m_impl) {
        if (m_impl->propHandler && m_impl->uiaRoot && m_impl->automation) {
            m_impl->automation->RemoveAutomationPropertyChangedEventHandler(m_impl->uiaRoot, m_impl->propHandler);
            m_impl->propHandler->Release();
        } else if (m_impl->propHandler) m_impl->propHandler->Release();
        if (m_impl->focusHandler && m_impl->automation) {
            m_impl->automation->RemoveFocusChangedEventHandler(m_impl->focusHandler);
            m_impl->focusHandler->Release();
        }
        if (m_impl->uiaRoot) m_impl->uiaRoot->Release();
        if (m_impl->automation) m_impl->automation->Release();
        CoUninitialize();
        delete m_impl;
        m_impl = nullptr;
    }
#endif
#endif
}

#ifdef Q_OS_WIN
#if QTSPY_HAS_UIA_CLIENT
void UiaWorker::startUia(const QString &targetExe, QObject *recorder)
{
    m_targetExe = targetExe;
    UiaRecorder *rec = qobject_cast<UiaRecorder *>(recorder);
    if (!rec || !m_impl) {
        emit started(false, tr("内部错误：recorder 或 worker 未就绪"));
        return;
    }
    HRESULT co = CoInitializeEx(nullptr, COINIT_MULTITHREADED);
    if (FAILED(co)) {
        emit started(false, tr("工作线程 COM(MTA) 初始化失败 hr=0x%1").arg((quint64)co, 8, 16, QChar('0')));
        return;
    }
    HRESULT hr = CoCreateInstance(CLSID_CUIAutomation, nullptr, CLSCTX_INPROC_SERVER, IID_IUIAutomation, (void **)&m_impl->automation);
    if (FAILED(hr) || !m_impl->automation) {
        CoUninitialize();
        emit started(false, tr("UIA CoCreateInstance 失败 hr=0x%1").arg((quint64)hr, 8, 16, QChar('0')));
        return;
    }
    // 关闭焦点/属性事件：其回调易触发 uiautomationcore.dll 崩溃；仅用 automation 做点击 ElementFromPoint，不调用 GetRootElement
    const bool useFocusPropertyHandlers = false;
    if (useFocusPropertyHandlers) {
        int retryCount = 0;
        const int maxRetries = 3;
        do {
            emit debugLog(tr("UIA 工作线程: 尝试 GetRootElement (第%1次)").arg(retryCount + 1));
            hr = m_impl->automation->GetRootElement(&m_impl->uiaRoot);
            if (SUCCEEDED(hr) && m_impl->uiaRoot) {
                emit debugLog(tr("UIA 工作线程: GetRootElement 成功"));
                break;
            }
            DWORD lastErr = GetLastError();
            emit debugLog(tr("UIA 工作线程: GetRootElement 失败 hr=0x%1 GetLastError=%2")
                .arg((quint64)hr, 8, 16, QChar('0')).arg(lastErr));
            retryCount++;
            if (retryCount < maxRetries)
                Sleep(100);
        } while (retryCount < maxRetries);

        if (FAILED(hr) || !m_impl->uiaRoot) {
            m_impl->automation->Release();
            m_impl->automation = nullptr;
            CoUninitialize();
            emit debugLog(tr("UIA 工作线程: MTA 下 GetRootElement 失败，尝试改用 STA 重试"));
            co = CoInitializeEx(nullptr, COINIT_APARTMENTTHREADED);
            if (FAILED(co)) {
                emit started(false, tr("UIA GetRootElement 失败 hr=0x%1，且 STA 重试时 COM 初始化失败").arg((quint64)hr, 8, 16, QChar('0')));
                return;
            }
            hr = CoCreateInstance(CLSID_CUIAutomation, nullptr, CLSCTX_INPROC_SERVER, IID_IUIAutomation, (void **)&m_impl->automation);
            if (FAILED(hr) || !m_impl->automation) {
                CoUninitialize();
                emit started(false, tr("UIA GetRootElement 失败，STA 重试时 CoCreateInstance 失败 hr=0x%1").arg((quint64)hr, 8, 16, QChar('0')));
                return;
            }
            hr = m_impl->automation->GetRootElement(&m_impl->uiaRoot);
            if (FAILED(hr) || !m_impl->uiaRoot) {
                m_impl->automation->Release();
                m_impl->automation = nullptr;
                CoUninitialize();
                emit started(false, tr("UIA GetRootElement 失败 hr=0x%1").arg((quint64)hr, 8, 16, QChar('0')));
                return;
            }
            emit debugLog(tr("UIA 工作线程: STA 下 GetRootElement 成功"));
        }
    }
    if (useFocusPropertyHandlers && m_impl->uiaRoot) {
        m_impl->focusHandler = new _FocusChangedHandler(rec, targetExe, m_impl->automation);
        m_impl->propHandler = new _PropChangedHandler(rec, targetExe);
        HRESULT h1 = m_impl->automation->AddFocusChangedEventHandler(nullptr, m_impl->focusHandler);
        PROPERTYID props[] = { UIA_ValueValuePropertyId };
        HRESULT h2 = m_impl->automation->AddAutomationPropertyChangedEventHandler(
            m_impl->uiaRoot, TreeScope_Subtree, nullptr, m_impl->propHandler, props, 1);
        if (!SUCCEEDED(h1) && !SUCCEEDED(h2)) {
            m_impl->focusHandler->Release();
            m_impl->propHandler->Release();
            m_impl->focusHandler = nullptr;
            m_impl->propHandler = nullptr;
        }
    }
    if (!useFocusPropertyHandlers)
        emit debugLog(tr("UIA 仅使用点击 ElementFromPoint，未注册焦点/属性事件（避免 uiautomationcore 崩溃）"));
    emit started(true, QString());
}

void UiaWorker::stopUia()
{
    if (!m_impl || !m_impl->automation) {
        emit stopped();
        return;
    }
    IUIAutomationFocusChangedEventHandler *fh = m_impl->focusHandler;
    IUIAutomationPropertyChangedEventHandler *ph = m_impl->propHandler;
    m_impl->focusHandler = nullptr;
    m_impl->propHandler = nullptr;
    if (fh) m_impl->automation->RemoveFocusChangedEventHandler(fh);
    if (ph && m_impl->uiaRoot) m_impl->automation->RemoveAutomationPropertyChangedEventHandler(m_impl->uiaRoot, ph);
    QTimer::singleShot(2000, this, [fh, ph]() {
        if (fh) fh->Release();
        if (ph) ph->Release();
    });
    if (m_impl->uiaRoot) { m_impl->uiaRoot->Release(); m_impl->uiaRoot = nullptr; }
    m_impl->automation->Release();
    m_impl->automation = nullptr;
    CoUninitialize();
    emit stopped();
}

void UiaWorker::elementFromPoint(int x, int y, qint64 requestId)
{
    QVariantMap out;
    if (!m_impl || !m_impl->automation) {
        emit elementFromPointResult(requestId, false, out);
        return;
    }
    POINT pt = { (LONG)x, (LONG)y };
    IUIAutomationElement *el = nullptr;
    HRESULT hr = m_impl->automation->ElementFromPoint(pt, &el);
    if (FAILED(hr) || !el) {
        emit elementFromPointResult(requestId, false, out);
        return;
    }
    _UiaInfo info;
    if (!_extractUiaInfo(el, &info, true)) {
        el->Release();
        emit elementFromPointResult(requestId, false, out);
        return;
    }
    HWND native = (HWND)(uintptr_t)info.hwnd;
    HWND top = native ? GetAncestor(native, GA_ROOT) : nullptr;
    QVariantMap extras = _uiaBuildExtrasFromElement(m_impl->automation, el, top);
    el->Release();
    if (info.pid <= 0 || info.pid == (int)GetCurrentProcessId()) {
        emit elementFromPointResult(requestId, false, out);
        return;
    }
    QString exePath = getExePathFromPid((DWORD)info.pid);
    if (!isTargetExe(exePath, m_targetExe)) {
        emit elementFromPointResult(requestId, false, out);
        return;
    }
    out.insert(QStringLiteral("AutomationId"), info.automationId);
    out.insert(QStringLiteral("Name"), info.name);
    out.insert(QStringLiteral("ClassName"), info.className);
    out.insert(QStringLiteral("ControlType"), info.controlTypeId);
    out.insert(QStringLiteral("value"), info.value);
    out.insert(QStringLiteral("extras"), extras);
    emit elementFromPointResult(requestId, true, out);
}

#else
void UiaWorker::startUia(const QString &, QObject *) { emit started(false, tr("无 UIA 支持")); }
void UiaWorker::stopUia() { emit stopped(); }
void UiaWorker::elementFromPoint(int, int, qint64) { }
#endif
#else
void UiaWorker::startUia(const QString &, QObject *) { emit started(false, QString()); }
void UiaWorker::stopUia() { emit stopped(); }
void UiaWorker::elementFromPoint(int, int, qint64) { }
#endif
#endif

#ifdef Q_OS_WIN
// 鼠标左键按下：先 AccessibleObjectFromPoint，失败则用窗口根 accHitTest 回退
LRESULT CALLBACK UiaRecorder::Impl::mouseHookCallback(int nCode, WPARAM wParam, LPARAM lParam)
{
    if (nCode >= 0 && wParam == WM_LBUTTONDOWN) {
        // 使用安全的访问方式
        UiaRecorder* recorder = safeGetRecorder();
        if (!recorder) {
            return CallNextHookEx(nullptr, nCode, wParam, lParam);
        }
        
        // 检查recorder状态
        if (!recorder->m_active) {
            return CallNextHookEx(nullptr, nCode, wParam, lParam);
        }
        
        auto *p = reinterpret_cast<MSLLHOOKSTRUCT *>(lParam);
        POINT pt = { p->pt.x, p->pt.y };
        HWND hwnd = WindowFromPoint(pt);
        if (!hwnd) return CallNextHookEx(nullptr, nCode, wParam, lParam);
        DWORD pid = 0;
        GetWindowThreadProcessId(hwnd, &pid);
        if (pid == GetCurrentProcessId())
            return CallNextHookEx(nullptr, nCode, wParam, lParam);

        // 只录制项目设定的目标 exe
        QString exePath = getExePathFromPid(pid);
        if (!isTargetExe(exePath, recorder->m_targetExe))
            return CallNextHookEx(nullptr, nCode, wParam, lParam); // 非目标 exe，过滤

        QString processInfo = getProcessInfoFromWindow(hwnd, pid);
        QMetaObject::invokeMethod(recorder, "emitTargetWindow", Qt::QueuedConnection, Q_ARG(QString, processInfo));

#if QTSPY_HAS_UIA_CLIENT
        // 有 UIA 工作线程时：由工作线程执行 ElementFromPoint，结果在 onElementFromPointResult 中发步；此处只发请求
        if (recorder->m_impl->useUia && recorder->m_uiaWorker) {
            QMetaObject::invokeMethod(recorder, "requestElementFromPoint", Qt::QueuedConnection,
                Q_ARG(int, (int)p->pt.x), Q_ARG(int, (int)p->pt.y), Q_ARG(qint64, (qint64)(uintptr_t)hwnd));
            QPointer<UiaRecorder> rec(recorder);
            QTimer::singleShot(100, [rec, hwnd]() {
                if (!rec || !rec->m_active) return;
                if (!IsWindow(hwnd)) return;
                WCHAR className[256] = {0};
                if (GetClassName(hwnd, className, 255) > 0) {
                    QString cls = QString::fromWCharArray(className).toLower();
                    if (cls == QLatin1String("edit") || cls == QLatin1String("richedit20w") ||
                        cls.contains(QLatin1String("edit")) || cls.contains(QLatin1String("text"))) {
                        WCHAR text[1024] = {0};
                        if (GetWindowText(hwnd, text, 1023) > 0) {
                            QString content = QString::fromWCharArray(text);
                            if (!content.isEmpty()) {
                                QMetaObject::invokeMethod(rec, "enqueueValueChange", Qt::QueuedConnection,
                                    Q_ARG(QString, QString::number((quintptr)hwnd, 16)),
                                    Q_ARG(QString, ""), Q_ARG(QString, cls), Q_ARG(int, 0x2a), Q_ARG(QString, content));
                            }
                        }
                    }
                }
            });
            return CallNextHookEx(nullptr, nCode, wParam, lParam);
        }
#endif

        // 无 UIA worker 或未启用 UIA：延迟 100ms 检查编辑框并记录简单点击
        QPointer<UiaRecorder> rec(recorder);
        QTimer::singleShot(100, [rec, hwnd]() {
            if (!rec || !rec->m_active) return;
            if (!IsWindow(hwnd)) return; // 窗口可能已关闭
            WCHAR className[256] = {0};
            if (GetClassName(hwnd, className, 255) > 0) {
                QString cls = QString::fromWCharArray(className).toLower();
                if (cls == QLatin1String("edit") || cls == QLatin1String("richedit20w") ||
                    cls.contains(QLatin1String("edit")) || cls.contains(QLatin1String("text"))) {
                    WCHAR text[1024] = {0};
                    if (GetWindowText(hwnd, text, 1023) > 0) {
                        QString content = QString::fromWCharArray(text);
                        if (!content.isEmpty()) {
                            QString identifier = QString::number((quintptr)hwnd, 16);
                            QMetaObject::invokeMethod(rec, "enqueueValueChange", Qt::QueuedConnection,
                                Q_ARG(QString, identifier),
                                Q_ARG(QString, ""),
                                Q_ARG(QString, cls),
                                Q_ARG(int, 0x2a), // Edit ControlType
                                Q_ARG(QString, content));
                        }
                    }
                }
            }
        });

        // 记录点击事件
        QString action = QStringLiteral("click");
        QVariantMap extras;
        extras.insert(QStringLiteral("x"), static_cast<int>(p->pt.x));
        extras.insert(QStringLiteral("y"), static_cast<int>(p->pt.y));
        extras.insert(QStringLiteral("hwnd"), (quintptr)hwnd);
        
        QMetaObject::invokeMethod(recorder, "emitStepFromUiaEx", Qt::QueuedConnection,
            Q_ARG(QString, ""),
            Q_ARG(QString, ""),
            Q_ARG(QString, ""),
            Q_ARG(int, 0),
            Q_ARG(QString, action),
            Q_ARG(QVariantMap, extras));
    }
    return CallNextHookEx(nullptr, nCode, wParam, lParam);
}
#endif

void UiaRecorder::requestElementFromPoint(int x, int y, qint64 hwnd)
{
#if QTSPY_HAS_UIA_CLIENT
    if (!m_uiaWorker || !m_impl->useUia) return;
    m_nextRequestId++;
    m_pendingRequestId = m_nextRequestId;
    m_pendingHwnd = hwnd;
    m_pendingPtX = x;
    m_pendingPtY = y;
    QMetaObject::invokeMethod(m_uiaWorker, "elementFromPoint", Qt::QueuedConnection,
        Q_ARG(int, x), Q_ARG(int, y), Q_ARG(qint64, m_pendingRequestId));
#else
    (void)x;
    (void)y;
    (void)hwnd;
#endif
}

void UiaRecorder::onUiaStarted(bool ok, const QString &errorMessage)
{
    (void)ok;
    (void)errorMessage;
    // 实际等待在 start() 的 lambda 中处理
}

void UiaRecorder::onUiaStopped()
{
    // 实际等待在 stop() 的 event loop 中处理
}

void UiaRecorder::onElementFromPointResult(qint64 requestId, bool success, const QVariantMap &uiaData)
{
#if QTSPY_HAS_UIA_CLIENT
    if (requestId != m_pendingRequestId || !m_active) return;
    qint64 hwnd = m_pendingHwnd;
    int px = m_pendingPtX;
    int py = m_pendingPtY;
    m_pendingRequestId = -1;
    m_pendingHwnd = 0;

    if (success && !uiaData.isEmpty()) {
        QString automationId = uiaData.value(QStringLiteral("AutomationId")).toString();
        QString name = uiaData.value(QStringLiteral("Name")).toString();
        QString className = uiaData.value(QStringLiteral("ClassName")).toString();
        int controlTypeId = uiaData.value(QStringLiteral("ControlType")).toInt();
        QString value = uiaData.value(QStringLiteral("value")).toString();
        QVariantMap extras = uiaData.value(QStringLiteral("extras")).toMap();
        emitStepFromUiaEx(automationId, name, className, controlTypeId, QStringLiteral("click"), extras);
    } else {
        QVariantMap extras;
        extras.insert(QStringLiteral("x"), px);
        extras.insert(QStringLiteral("y"), py);
        extras.insert(QStringLiteral("hwnd"), hwnd);
        emitStepFromUiaEx(QString(), QString(), QString(), 0, QStringLiteral("click"), extras);
    }
#else
    (void)requestId;
    (void)success;
    (void)uiaData;
#endif
}

UiaRecorder::UiaRecorder(QObject *parent) : QObject(parent)
{
    m_impl = new Impl;
}

UiaRecorder::~UiaRecorder()
{
    stop();
    delete m_impl;
    m_impl = nullptr;
}

void UiaRecorder::emitDebugLog(const QString &message)
{
    emit debugLog(message);
}

void UiaRecorder::emitTargetWindow(const QString &processInfo)
{
    emit targetWindowChanged(processInfo);
}

void UiaRecorder::enqueueValueChange(const QString &automationId, const QString &name, const QString &className, int controlTypeId, const QString &value)
{
    if (automationId.isEmpty() && name.isEmpty() && className.isEmpty() && controlTypeId <= 0)
        return;
    if (m_pendingFillAutomationId != automationId || m_pendingFillName != name || m_pendingFillClassName != className || m_pendingFillRole != controlTypeId) {
        flushPendingFill();
    }
    m_pendingFillAutomationId = automationId;
    m_pendingFillName = name;
    m_pendingFillClassName = className;
    m_pendingFillRole = controlTypeId;
    m_pendingFillValue = value;
    if (!m_valueChangeTimer) {
        m_valueChangeTimer = new QTimer(this);
        m_valueChangeTimer->setSingleShot(true);
        connect(m_valueChangeTimer, &QTimer::timeout, this, &UiaRecorder::flushPendingFill);
    }
    m_valueChangeTimer->start(VALUE_CHANGE_DEBOUNCE_MS);
}

void UiaRecorder::flushPendingFill()
{
    if (m_valueChangeTimer && m_valueChangeTimer->isActive())
        m_valueChangeTimer->stop();
    if (m_pendingFillName.isEmpty() && m_pendingFillRole < 0)
        return;
    QVariantMap value;
    if (!m_pendingFillAutomationId.isEmpty()) value.insert(QStringLiteral("AutomationId"), m_pendingFillAutomationId);
    if (!m_pendingFillName.isEmpty()) value.insert(QStringLiteral("Name"), m_pendingFillName);
    value.insert(QStringLiteral("ControlType"), controlTypeName(m_pendingFillRole));
    if (!m_pendingFillClassName.isEmpty()) value.insert(QStringLiteral("ClassName"), m_pendingFillClassName);
    // 尝试补齐 rect/path/click_point_rel（仅当启用了 UIA 且有 AutomationId 时）
    {
        QVariantMap extras = buildUiaExtrasBySelector(m_pendingFillAutomationId, m_pendingFillRole, m_pendingFillClassName);
        if (!extras.isEmpty()) {
            for (auto it = extras.begin(); it != extras.end(); ++it)
                value.insert(it.key(), it.value());
        }
    }
    QVariantMap selector_qt;
    selector_qt.insert(QStringLiteral("strategy"), QStringLiteral("uia"));
    selector_qt.insert(QStringLiteral("value"), value);
    QVariantMap step;
    step.insert(QStringLiteral("action"), QStringLiteral("fill"));
    step.insert(QStringLiteral("selector_qt"), selector_qt);
    step.insert(QStringLiteral("value"), m_pendingFillValue);
    step.insert(QStringLiteral("timestamp"), currentTimestampMs());
    if (!m_pendingFillName.isEmpty())
        step.insert(QStringLiteral("content"), m_pendingFillName);
    else if (!m_pendingFillAutomationId.isEmpty())
        step.insert(QStringLiteral("content"), m_pendingFillAutomationId);
    emit debugLog(tr("[输入] 控件=%1 值=%2")
        .arg(m_pendingFillName.isEmpty() ? (m_pendingFillAutomationId.isEmpty() ? tr("(空)") : m_pendingFillAutomationId) : m_pendingFillName)
        .arg(m_pendingFillValue.length() > 40 ? m_pendingFillValue.left(40) + QStringLiteral("…") : m_pendingFillValue));
    emit stepRecorded(step);
    m_pendingFillAutomationId.clear();
    m_pendingFillName.clear();
    m_pendingFillClassName.clear();
    m_pendingFillValue.clear();
    m_pendingFillRole = -1;
}

void UiaRecorder::emitFillStepWithValue(const QString &automationId, const QString &name, const QString &className, int controlTypeId, const QString &value)
{
    if (value.isEmpty())
        return;
    QVariantMap valMap;
    if (!automationId.isEmpty()) valMap.insert(QStringLiteral("AutomationId"), automationId);
    if (!name.isEmpty()) valMap.insert(QStringLiteral("Name"), name);
    valMap.insert(QStringLiteral("ControlType"), controlTypeName(controlTypeId));
    if (!className.isEmpty()) valMap.insert(QStringLiteral("ClassName"), className);
    // 尝试补齐 rect/path/click_point_rel（仅当启用了 UIA 且有 AutomationId 时）
    {
        QVariantMap extras = buildUiaExtrasBySelector(automationId, controlTypeId, className);
        if (!extras.isEmpty()) {
            for (auto it = extras.begin(); it != extras.end(); ++it)
                valMap.insert(it.key(), it.value());
        }
    }
    QVariantMap selector_qt;
    selector_qt.insert(QStringLiteral("strategy"), QStringLiteral("uia"));
    selector_qt.insert(QStringLiteral("value"), valMap);
    QVariantMap step;
    step.insert(QStringLiteral("action"), QStringLiteral("fill"));
    step.insert(QStringLiteral("selector_qt"), selector_qt);
    step.insert(QStringLiteral("value"), value);
    step.insert(QStringLiteral("timestamp"), currentTimestampMs());
    if (!name.isEmpty())
        step.insert(QStringLiteral("content"), name);
    else if (!automationId.isEmpty())
        step.insert(QStringLiteral("content"), automationId);
    emit debugLog(tr("[输入] 焦点离开时补录 控件=%1 值=%2")
        .arg(name.isEmpty() ? (automationId.isEmpty() ? tr("(空)") : automationId) : name)
        .arg(value.length() > 40 ? value.left(40) + QStringLiteral("…") : value));
    emit stepRecorded(step);
}

void UiaRecorder::scheduleEditValuePoll(const QString &automationId, const QString &name, const QString &className, int controlTypeId)
{
    m_editPollAutomationId = automationId;
    m_editPollName = name;
    m_editPollClassName = className;
    m_editPollRole = controlTypeId;
    if (!m_editValuePollTimer) {
        m_editValuePollTimer = new QTimer(this);
        m_editValuePollTimer->setSingleShot(true);
        connect(m_editValuePollTimer, &QTimer::timeout, this, &UiaRecorder::onEditValuePollTimeout);
    }
    m_editValuePollTimer->start(EDIT_VALUE_POLL_MS);
}

void UiaRecorder::onEditValuePollTimeout()
{
#ifdef Q_OS_WIN
#if QTSPY_HAS_UIA_CLIENT
    if (m_impl && m_impl->automation) {
        IUIAutomationElement *focused = nullptr;
        HRESULT hr = m_impl->automation->GetFocusedElement(&focused);
        if (SUCCEEDED(hr) && focused) {
            _UiaInfo info;
            _extractUiaInfo(focused, &info, true);
            focused->Release();
            const bool isEdit = (info.controlTypeId == 50004);
            if (isEdit
                && (m_editPollAutomationId.isEmpty() || info.automationId == m_editPollAutomationId)
                && !info.value.isEmpty()) {
                QString useAuto = !m_editPollAutomationId.isEmpty() ? m_editPollAutomationId : info.automationId;
                QString useName = !m_editPollName.isEmpty() ? m_editPollName : info.name;
                QString useClass = !m_editPollClassName.isEmpty() ? m_editPollClassName : info.className;
                emit debugLog(tr("[输入] 延迟轮询补录 控件=%1 值=%2")
                    .arg(useName.isEmpty() ? (useAuto.isEmpty() ? tr("(空)") : useAuto) : useName)
                    .arg(info.value.length() > 40 ? info.value.left(40) + QStringLiteral("…") : info.value));
                emitFillStepWithValue(useAuto, useName, useClass, info.controlTypeId, info.value);
            }
        }
    }
#endif
#endif
    m_editPollName.clear();
    m_editPollAutomationId.clear();
    m_editPollClassName.clear();
    m_editPollRole = -1;
}

void UiaRecorder::emitStepFromUia(const QString &automationId, const QString &name,
                                  const QString &className, int controlTypeId, const QString &contentValue)
{
    emitStepFromUiaEx(automationId, name, className, controlTypeId, contentValue, QVariantMap());
}

void UiaRecorder::emitStepFromUiaEx(const QString &automationId, const QString &name,
                                   const QString &className, int controlTypeId, const QString &contentValue,
                                   const QVariantMap &selectorExtras)
{
    if (!shouldEmitStep(automationId, name, controlTypeId))
        return;
    m_lastStepTime = currentTimestampMs();
    m_lastStepAutomationId = automationId;
    m_lastStepName = name;
    m_lastStepRole = controlTypeId;

    QVariantMap value;
    if (!automationId.isEmpty()) value.insert(QStringLiteral("AutomationId"), automationId);
    if (!name.isEmpty()) value.insert(QStringLiteral("Name"), name);
    value.insert(QStringLiteral("ControlType"), controlTypeName(controlTypeId));
    if (!className.isEmpty()) value.insert(QStringLiteral("ClassName"), className);
    // merge extras (rect/click_point_rel/path...)
    if (!selectorExtras.isEmpty()) {
        for (auto it = selectorExtras.begin(); it != selectorExtras.end(); ++it) {
            value.insert(it.key(), it.value());
        }
    }

    QVariantMap selector_qt;
    selector_qt.insert(QStringLiteral("strategy"), QStringLiteral("uia"));
    selector_qt.insert(QStringLiteral("value"), value);

    QString action = QStringLiteral("click");
    if (controlTypeId == 50004 || controlTypeId == 0x2D) action = QStringLiteral("fill"); // UIA Edit / ROLE_SYSTEM_TEXT

    QVariantMap step;
    step.insert(QStringLiteral("action"), action);
    step.insert(QStringLiteral("selector_qt"), selector_qt);
    step.insert(QStringLiteral("timestamp"), currentTimestampMs());
    if (action == QStringLiteral("fill"))
        step.insert(QStringLiteral("value"), QString());
    if (!name.isEmpty())
        step.insert(QStringLiteral("content"), name);
    else if (!automationId.isEmpty())
        step.insert(QStringLiteral("content"), automationId);
    if (!contentValue.isEmpty())
        step.insert(QStringLiteral("content_value"), contentValue);

    emit stepRecorded(step);
}

qint64 UiaRecorder::currentTimestampMs()
{
    return QDateTime::currentMSecsSinceEpoch();
}

QVariantMap UiaRecorder::buildUiaExtrasBySelector(const QString &automationId, int controlTypeId, const QString &className)
{
#ifdef Q_OS_WIN
#if !QTSPY_HAS_UIA_CLIENT
    Q_UNUSED(automationId);
    Q_UNUSED(controlTypeId);
    Q_UNUSED(className);
    return QVariantMap();
#else
    QVariantMap empty;
    if (!m_impl || !m_impl->useUia || !m_impl->automation)
        return empty;
    if (automationId.trimmed().isEmpty())
        return empty;

    // 从当前焦点所在顶层窗口内查找（避免命中其它进程/其它窗口同名控件）
    IUIAutomationElement *focused = nullptr;
    if (FAILED(m_impl->automation->GetFocusedElement(&focused)) || !focused)
        return empty;

    UIA_HWND hwndFocused = 0;
    focused->get_CurrentNativeWindowHandle(&hwndFocused);
    focused->Release();

    HWND top = hwndFocused ? GetAncestor((HWND)(uintptr_t)hwndFocused, GA_ROOT) : nullptr;
    if (!top)
        return empty;

    IUIAutomationElement *topEl = nullptr;
    if (FAILED(m_impl->automation->ElementFromHandle((UIA_HWND)top, &topEl)) || !topEl)
        return empty;

    VARIANT vAuto;
    VariantInit(&vAuto);
    vAuto.vt = VT_BSTR;
    vAuto.bstrVal = SysAllocString((const wchar_t *)automationId.utf16());

    IUIAutomationCondition *condAuto = nullptr;
    HRESULT hr = m_impl->automation->CreatePropertyCondition(UIA_AutomationIdPropertyId, vAuto, &condAuto);
    VariantClear(&vAuto);
    if (FAILED(hr) || !condAuto) {
        topEl->Release();
        return empty;
    }

    IUIAutomationCondition *cond = condAuto;

    // 可选：ControlType 限制，减少误匹配
    if (controlTypeId >= 50000) {
        VARIANT vCt;
        VariantInit(&vCt);
        vCt.vt = VT_I4;
        vCt.lVal = controlTypeId;
        IUIAutomationCondition *condCt = nullptr;
        if (SUCCEEDED(m_impl->automation->CreatePropertyCondition(UIA_ControlTypePropertyId, vCt, &condCt)) && condCt) {
            IUIAutomationCondition *andCond = nullptr;
            if (SUCCEEDED(m_impl->automation->CreateAndCondition(condAuto, condCt, &andCond)) && andCond) {
                cond = andCond;
            }
            condCt->Release();
        }
        VariantClear(&vCt);
    }

    IUIAutomationElement *found = nullptr;
    hr = topEl->FindFirst(TreeScope_Subtree, cond, &found);

    if (cond != condAuto)
        cond->Release();
    condAuto->Release();
    topEl->Release();

    if (FAILED(hr) || !found)
        return empty;

    // 可选：ClassName 校验（不一致则不补齐，避免错补）
    if (!className.trimmed().isEmpty()) {
        BSTR bClass = nullptr;
        if (SUCCEEDED(found->get_CurrentClassName(&bClass))) {
            QString got = _bstrToQString(bClass);
            if (!got.isEmpty() && got != className) {
                found->Release();
                return empty;
            }
        }
    }

    QVariantMap extras = _uiaBuildExtrasFromElement(m_impl->automation, found, top);
    found->Release();
    return extras;
#endif
#else
    return QVariantMap();
#endif
}

bool UiaRecorder::shouldEmitStep(const QString &automationId, const QString &name, int controlTypeId)
{
    qint64 now = currentTimestampMs();
    if (m_lastStepTime > 0 && (now - m_lastStepTime) < DEBOUNCE_MS) {
        if (!automationId.isEmpty()) {
            if (m_lastStepAutomationId == automationId && m_lastStepRole == controlTypeId)
                return false;
        } else {
            if (m_lastStepAutomationId.isEmpty() && m_lastStepName == name && m_lastStepRole == controlTypeId)
                return false;
        }
    }
    return true;
}

QString UiaRecorder::controlTypeName(int typeId)
{
    // typeId: UIA control type (50000+) or IAccessible role (ROLE_SYSTEM_*)
    if (typeId >= 50000) {
        switch (typeId) {
        case 50000: return QStringLiteral("Button");
        case 50002: return QStringLiteral("CheckBox");
        case 50003: return QStringLiteral("ComboBox");
        case 50004: return QStringLiteral("Edit");
        case 50007: return QStringLiteral("ListItem");
        case 50008: return QStringLiteral("List");
        case 50011: return QStringLiteral("MenuItem");
        case 50032: return QStringLiteral("Window");
        case 50033: return QStringLiteral("Pane");
        default: return QStringLiteral("Custom");
        }
    }
    // IAccessible roles
    switch (typeId) {
    case 0x2C: return QStringLiteral("Button");   // ROLE_SYSTEM_PUSHBUTTON
    case 0x2D: return QStringLiteral("Edit");     // ROLE_SYSTEM_TEXT
    case 0x01: return QStringLiteral("Window");   // ROLE_SYSTEM_WINDOW
    case 0x10: return QStringLiteral("Pane");     // ROLE_SYSTEM_CLIENT
    case 0x2B: return QStringLiteral("MenuItem"); // ROLE_SYSTEM_MENUITEM
    case 0x0C: return QStringLiteral("CheckBox");  // ROLE_SYSTEM_CHECKBUTTON
    case 0x2E: return QStringLiteral("ComboBox");  // ROLE_SYSTEM_COMBOBOX
    case 0x08: return QStringLiteral("List");      // ROLE_SYSTEM_LIST
    case 0x09: return QStringLiteral("ListItem"); // ROLE_SYSTEM_LISTITEM
    default: return QStringLiteral("Custom");
    }
}

void *UiaRecorder::uiaAutomation() const
{
#ifdef Q_OS_WIN
#if QTSPY_HAS_UIA_CLIENT
    return m_impl ? static_cast<void *>(m_impl->automation) : nullptr;
#else
    return nullptr;
#endif
#else
    return nullptr;
#endif
}

void UiaRecorder::setTargetExe(const QString &pathOrName)
{
    m_targetExe = pathOrName.trimmed();
}

bool UiaRecorder::start()
{
#ifdef Q_OS_WIN
    if (m_active) return true;
    
    try {
        emit debugLog(tr("=== 开始录制启动流程 ==="));
        emit debugLog(tr("目标exe设置: %1").arg(m_targetExe.isEmpty() ? tr("(未设置)") : m_targetExe));
        safeSetRecorder(this);
        m_impl->useUia = false;

        // 设为 false 时完全不加载 UIA（uiautomationcore.dll），仅录制 (x,y,hwnd) 简单点击，避免崩溃
        const bool kUseUia = false;
#if QTSPY_HAS_UIA_CLIENT
        if (kUseUia) {
            if (!m_uiaThread) {
                m_uiaThread = new QThread(this);
                m_uiaWorker = new UiaWorker();
                m_uiaWorker->moveToThread(m_uiaThread);
                connect(m_uiaThread, &QThread::finished, m_uiaWorker, &QObject::deleteLater);
                connect(m_uiaWorker, &UiaWorker::started, this, &UiaRecorder::onUiaStarted, Qt::QueuedConnection);
                connect(m_uiaWorker, &UiaWorker::stopped, this, &UiaRecorder::onUiaStopped, Qt::QueuedConnection);
                connect(m_uiaWorker, &UiaWorker::elementFromPointResult, this, &UiaRecorder::onElementFromPointResult, Qt::QueuedConnection);
                connect(m_uiaWorker, &UiaWorker::debugLog, this, &UiaRecorder::emitDebugLog, Qt::QueuedConnection);
            }
            m_uiaThread->start();
            bool uiaOk = false;
            QString uiaError;
            QEventLoop loop;
            QMetaObject::Connection conn = connect(m_uiaWorker, &UiaWorker::started, this, [&uiaOk, &uiaError, &loop](bool ok, const QString &msg) {
                uiaOk = ok;
                uiaError = msg;
                loop.quit();
            }, Qt::QueuedConnection);
            QTimer::singleShot(5000, &loop, &QEventLoop::quit);
            QMetaObject::invokeMethod(m_uiaWorker, "startUia", Qt::QueuedConnection,
                Q_ARG(QString, m_targetExe), Q_ARG(QObject*, this));
            loop.exec();
            disconnect(conn);
            if (!uiaOk) {
                emit error(uiaError.isEmpty() ? tr("UIA 工作线程启动超时或失败") : uiaError);
                safeSetRecorder(nullptr);
                return false;
            }
            m_impl->useUia = true;
            emit debugLog(tr("UIA 录制已启用（MTA 工作线程，AutomationId 优先）"));
        } else {
            emit debugLog(tr("当前使用简单点击录制 (x,y,hwnd)，未启用 UIA（避免 uiautomationcore.dll 崩溃）"));
        }
#else
        emit debugLog(tr("当前使用简单点击录制（本机无 UIA 头文件）"));
#endif

        m_impl->hMouseHook = SetWindowsHookEx(WH_MOUSE_LL, Impl::mouseHookCallback, GetModuleHandle(nullptr), 0);
        if (!m_impl->hMouseHook) {
            DWORD lastError = GetLastError();
            emit debugLog(tr("鼠标钩子注册失败，错误代码: %1").arg(lastError));
            if (!m_impl->useUia) {
                safeSetRecorder(nullptr);
                emit error(tr("Failed to register UIA/mouse hook, error code: %1").arg(lastError));
                return false;
            }
        } else {
            emit debugLog(tr("鼠标钩子注册成功"));
        }
        
        emit debugLog(tr("=== 录制启动完成 ==="));
        m_active = true;
        return true;
    } catch (const std::exception& e) {
        emit debugLog(tr("录制启动时发生异常: %1").arg(QString::fromStdString(e.what())));
        emit error(tr("录制启动时发生异常: %1").arg(QString::fromStdString(e.what())));
        return false;
    } catch (...) {
        emit debugLog(tr("录制启动时发生未知异常，可能的崩溃原因：内存访问违规、空指针解引用、资源竞争等"));
        emit error(tr("录制启动时发生未知异常"));
        return false;
    }
#else
    emit error(tr("仅支持 Windows 平台"));
    return false;
#endif
}

void UiaRecorder::stop()
{
#ifdef Q_OS_WIN
    if (!m_active) return;
    
    // 首先取消所有可能的异步调用
    emit debugLog(tr("开始停止录制流程"));
    
    // 清理定时器
    if (m_valueChangeTimer) {
        m_valueChangeTimer->stop();
        delete m_valueChangeTimer;
        m_valueChangeTimer = nullptr;
    }
    if (m_editValuePollTimer) {
        m_editValuePollTimer->stop();
        delete m_editValuePollTimer;
        m_editValuePollTimer = nullptr;
    }
    
    if (m_impl->hMouseHook) {
        UnhookWindowsHookEx(m_impl->hMouseHook);
        m_impl->hMouseHook = nullptr;
        emit debugLog(tr("鼠标钩子已卸载"));
    }

#if QTSPY_HAS_UIA_CLIENT
    if (m_impl->useUia && m_uiaWorker) {
        emit debugLog(tr("通知 UIA 工作线程停止"));
        QEventLoop loop;
        connect(m_uiaWorker, &UiaWorker::stopped, &loop, &QEventLoop::quit, Qt::QueuedConnection);
        QTimer::singleShot(6000, &loop, &QEventLoop::quit);
        QMetaObject::invokeMethod(m_uiaWorker, "stopUia", Qt::QueuedConnection);
        loop.exec();
        if (m_uiaThread && m_uiaThread->isRunning())
            m_uiaThread->quit();
        m_impl->useUia = false;
        emit debugLog(tr("UIA 工作线程已停止"));
    }
#endif

    // 清理其他状态
    m_editPollName.clear();
    m_editPollAutomationId.clear();
    m_editPollClassName.clear();
    m_editPollRole = -1;
    m_pendingFillAutomationId.clear();
    m_pendingFillName.clear();
    m_pendingFillClassName.clear();
    m_pendingFillValue.clear();
    m_pendingFillRole = -1;
    
    // 清理静态引用
    safeSetRecorder(nullptr);
    m_active = false;
    
    emit debugLog(tr("录制已完全停止"));
#endif
}

void CALLBACK _uiarecorder_win_event_proc(HWINEVENTHOOK hook, DWORD event, HWND hwnd,
                                           LONG idObject, LONG idChild, DWORD dwEventThread, DWORD dwmsEventTime)
{
    (void)hook;
    (void)event;
    (void)hwnd;
    (void)idObject;
    (void)idChild;
    (void)dwEventThread;
    (void)dwmsEventTime;
    // 空实现 - MSAA已被移除
}

bool UiaRecorder::checkIfUserIsAdmin() const
{
    BOOL isAdmin = FALSE;
    PSID adminGroup = nullptr;
    
    // 创建管理员组SID
    SID_IDENTIFIER_AUTHORITY ntAuthority = SECURITY_NT_AUTHORITY;
    if (AllocateAndInitializeSid(&ntAuthority, 2, SECURITY_BUILTIN_DOMAIN_RID, 
                                DOMAIN_ALIAS_RID_ADMINS, 0, 0, 0, 0, 0, 0, &adminGroup)) {
        // 检查当前令牌是否包含管理员组
        if (!CheckTokenMembership(nullptr, adminGroup, &isAdmin)) {
            isAdmin = FALSE;
        }
        FreeSid(adminGroup);
    }
    
    return isAdmin;
}
