#ifndef UIARECORDER_H
#define UIARECORDER_H

#include <QObject>
#include <QString>
#include <QVariant>

#ifdef Q_OS_WIN
#include <windows.h>
#endif

class QTimer;
class QThread;
class UiaWorker;

class UiaRecorder : public QObject
{
    Q_OBJECT
public:
    explicit UiaRecorder(QObject *parent = nullptr);
    ~UiaRecorder();
    bool start();
    void stop();
    bool isActive() const { return m_active; }
    /** 设定仅录制的目标 exe（项目中的 app_path，可为完整路径或文件名如 demo.exe） */
    void setTargetExe(const QString &pathOrName);
    /** 供 UIA 事件处理器获取 automation 指针，仅当 QTSPY_HAS_UIA_CLIENT 时有效。 */
    void *uiaAutomation() const;

signals:
    void stepRecorded(const QVariantMap &step);
    void error(const QString &message);
    void debugLog(const QString &message);
    void targetWindowChanged(const QString &processInfo);

public slots:
    void emitDebugLog(const QString &message);
    void emitStepFromUia(const QString &automationId, const QString &name,
                         const QString &className, int controlTypeId, const QString &contentValue = QString());
    void emitStepFromUiaEx(const QString &automationId, const QString &name,
                           const QString &className, int controlTypeId, const QString &contentValue,
                           const QVariantMap &selectorExtras);
    void emitTargetWindow(const QString &processInfo);
    /** 输入框值变化时由事件线程投递到主线程，防抖后上报 fill 步骤（包含 AutomationId/ClassName 以便回放精确定位） */
    void enqueueValueChange(const QString &automationId, const QString &name, const QString &className, int controlTypeId, const QString &value);
    /** 防抖定时器到时，上报待处理的 fill 步骤 */
    void flushPendingFill();
    /** 焦点离开输入框时补发该输入框的当前值 */
    void emitFillStepWithValue(const QString &automationId, const QString &name, const QString &className, int controlTypeId, const QString &value);
    /** 焦点进入输入框时安排延迟轮询，一段时间后尝试读取该输入框的值并补发 fill（不依赖焦点离开） */
    void scheduleEditValuePoll(const QString &automationId, const QString &name, const QString &className, int controlTypeId);
    void onEditValuePollTimeout();
    /** 由鼠标钩子通过 invokeMethod 调用：向 UIA 工作线程请求该点的元素信息，结果在 onElementFromPointResult 中处理。 */
    void requestElementFromPoint(int x, int y, qint64 hwnd);
    void onUiaStarted(bool ok, const QString &errorMessage);
    void onUiaStopped();
    void onElementFromPointResult(qint64 requestId, bool success, const QVariantMap &uiaData);

private:
    bool shouldEmitStep(const QString &automationId, const QString &name, int controlTypeId);
    QString controlTypeName(int typeId);
    qint64 currentTimestampMs();
    QVariantMap buildUiaExtrasBySelector(const QString &automationId, int controlTypeId, const QString &className);
    
    // 权限检查
    bool checkIfUserIsAdmin() const;

    bool m_active = false;
    qint64 m_lastStepTime = 0;
    QString m_lastStepAutomationId;
    QString m_lastStepName;
    int m_lastStepRole = -1;
    static const int DEBOUNCE_MS = 400;
    static const int VALUE_CHANGE_DEBOUNCE_MS = 500;
    /** 目标 exe（项目 app_path），仅录制该程序的焦点/点击，其他程序过滤；空表示未设置 */
    QString m_targetExe;
    /** fill 防抖：待上报的控件名、角色、值 */
    QString m_pendingFillAutomationId;
    QString m_pendingFillName;
    QString m_pendingFillClassName;
    int m_pendingFillRole = -1;
    QString m_pendingFillValue;
    QTimer *m_valueChangeTimer = nullptr;
    /** 输入框延迟轮询：焦点在输入框时 2.5s 后尝试读取值并补发 fill */
    static const int EDIT_VALUE_POLL_MS = 2500;
    QTimer *m_editValuePollTimer = nullptr;
    QString m_editPollAutomationId;
    QString m_editPollName;
    QString m_editPollClassName;
    int m_editPollRole = -1;
    /** UIA 专用 MTA 工作线程与 worker（仅 QTSPY_HAS_UIA_CLIENT 时创建） */
    QThread *m_uiaThread = nullptr;
    UiaWorker *m_uiaWorker = nullptr;
    qint64 m_nextRequestId = 0;
    qint64 m_pendingRequestId = -1;
    qint64 m_pendingHwnd = 0;
    int m_pendingPtX = 0;
    int m_pendingPtY = 0;
    struct Impl;
    Impl *m_impl = nullptr;
};

#endif // UIARECORDER_H
