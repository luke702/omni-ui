#ifndef MAINWINDOW_H
#define MAINWINDOW_H

#include <QMainWindow>

class QLabel;
class QLineEdit;
class QPlainTextEdit;
class QPushButton;
class UiaRecorder;
class ApiClient;

class MainWindow : public QMainWindow
{
    Q_OBJECT
public:
    explicit MainWindow(QWidget *parent = nullptr);
    ~MainWindow();
    /** 从 qtspy://launch?baseUrl=...&sessionId=...&token=...&targetExe=... 解析并填充表单；若 autoStart 为 true 则延迟自动开始录制，3s 后自动启动目标程序 */
    void fillFromProtocolUrl(const QString &url, bool autoStart = true);

private slots:
    void onStartStop();
    /** 仅启动目标 exe（用于协议唤起后 3s 延迟启动） */
    void launchTargetExe();
    void onStepRecorded(const QVariantMap &step);
    void onStepsSent(bool ok, const QString &message);
    void onRecorderError(const QString &message);
    void onTargetWindowChanged(const QString &processInfo);

private:
    void loadSettings();
    void saveSettings();
    void log(const QString &text);
    void setRecording(bool recording);
    void doLaunchTargetExe(const QString &targetExe);

    QLineEdit *m_baseUrlEdit = nullptr;
    QLineEdit *m_sessionIdEdit = nullptr;
    QLineEdit *m_tokenEdit = nullptr;
    QLineEdit *m_targetExeEdit = nullptr;
    QPushButton *m_startStopBtn = nullptr;
    QLabel *m_targetLabel = nullptr;
    QPlainTextEdit *m_logEdit = nullptr;

    UiaRecorder *m_recorder = nullptr;
    ApiClient *m_api = nullptr;
    bool m_recording = false;
    /** 本次由协议唤起并自动开始录制时为 true，用于跳过 onStartStop 中立即启动目标，改由 3s 定时器启动 */
    bool m_launchTargetAfter3s = false;
    /** 协议唤起时保存的目标 exe 路径，供 3s 后启动使用，避免依赖输入框内容 */
    QString m_pendingTargetExeForLaunch;
};

#endif // MAINWINDOW_H
