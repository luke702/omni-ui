#ifndef UIA_WORKER_H
#define UIA_WORKER_H

#include <QObject>
#include <QString>
#include <QVariant>

/** 在独立 MTA 线程中运行所有 UI Automation 调用，与主线程通过信号/槽（QueuedConnection）交互。
 *  符合微软文档：UIA 应在不拥有窗口的 MTA 线程上调用，事件在同一线程注册/移除。 */
class UiaWorker : public QObject
{
    Q_OBJECT
public:
    explicit UiaWorker(QObject *parent = nullptr);
    ~UiaWorker();

public slots:
    /** 在工作线程中执行：CoInit(MTA)、创建 IUIAutomation、注册焦点/属性事件，recorder 用于回调。 */
    void startUia(const QString &targetExe, QObject *recorder);
    /** 在工作线程中执行：移除事件、释放 UIA 对象、CoUninit。 */
    void stopUia();
    /** 在工作线程中执行：ElementFromPoint(x,y)，结果通过 elementFromPointResult 发回。 */
    void elementFromPoint(int x, int y, qint64 requestId);

signals:
    void started(bool ok, const QString &errorMessage);
    void stopped();
    void elementFromPointResult(qint64 requestId, bool success, const QVariantMap &uiaData);
    void debugLog(const QString &message);

private:
    struct Impl;
    Impl *m_impl = nullptr;
    QString m_targetExe;
};

#endif
