#include "mainwindow.h"
#include "apiclient.h"
#include "uiarecorder.h"
#include <QFormLayout>
#include <QGroupBox>
#include <QHBoxLayout>
#include <QLabel>
#include <QLineEdit>
#include <QMessageBox>
#include <QPlainTextEdit>
#include <QPushButton>
#include <QVBoxLayout>
#include <QWidget>
#include <QCoreApplication>
#include <QDateTime>
#include <QSettings>
#include <QTimer>
#include <QUrl>
#include <QUrlQuery>
#include <QVariant>
#include <QByteArray>
#include <QProcess>
#include <QPointer>
#include <QFileInfo>
#include <QDir>
#include <exception>

MainWindow::MainWindow(QWidget *parent) : QMainWindow(parent)
{
    setWindowTitle(tr("Qt Spy - 录制"));
    setMinimumWidth(480);

    m_baseUrlEdit = new QLineEdit(this);
    m_baseUrlEdit->setPlaceholderText(tr("例如 http://localhost:5001"));
    m_sessionIdEdit = new QLineEdit(this);
    m_sessionIdEdit->setPlaceholderText(tr("从 Web 录制页复制的会话 ID"));
    m_tokenEdit = new QLineEdit(this);
    m_tokenEdit->setPlaceholderText(tr("Bearer Token（与 Web 登录一致）"));
    m_tokenEdit->setEchoMode(QLineEdit::Password);
    m_targetExeEdit = new QLineEdit(this);
    m_targetExeEdit->setPlaceholderText(tr("从录制页复制的目标 exe 路径，如 C:\\App\\demo.exe"));

    m_startStopBtn = new QPushButton(tr("开始录制"), this);
    m_targetLabel = new QLabel(tr("当前目标: —"), this);
    m_targetLabel->setStyleSheet(QStringLiteral("font-weight: bold; color: #0066cc;"));
    m_logEdit = new QPlainTextEdit(this);
    m_logEdit->setReadOnly(true);

    QFormLayout *form = new QFormLayout;
    form->addRow(tr("后端地址:"), m_baseUrlEdit);
    form->addRow(tr("会话 ID:"), m_sessionIdEdit);
    form->addRow(tr("Token:"), m_tokenEdit);
    form->addRow(tr("目标 exe:"), m_targetExeEdit);

    QVBoxLayout *mainLayout = new QVBoxLayout;
    QGroupBox *configBox = new QGroupBox(tr("配置"), this);
    configBox->setLayout(form);
    mainLayout->addWidget(configBox);
    mainLayout->addWidget(m_startStopBtn);
    mainLayout->addWidget(new QLabel(tr("当前捕获目标:"), this));
    mainLayout->addWidget(m_targetLabel);
    mainLayout->addWidget(new QLabel(tr("日志:"), this));
    mainLayout->addWidget(m_logEdit);

    QWidget *central = new QWidget(this);
    central->setLayout(mainLayout);
    setCentralWidget(central);

    m_recorder = new UiaRecorder(this);
    m_api = new ApiClient(this);

    connect(m_startStopBtn, &QPushButton::clicked, this, &MainWindow::onStartStop);
    connect(m_recorder, &UiaRecorder::stepRecorded, this, &MainWindow::onStepRecorded);
    connect(m_recorder, &UiaRecorder::error, this, &MainWindow::onRecorderError);
    connect(m_recorder, &UiaRecorder::debugLog, this, &MainWindow::log);
    connect(m_recorder, &UiaRecorder::targetWindowChanged, this, &MainWindow::onTargetWindowChanged);
    connect(m_api, &ApiClient::stepsSent, this, &MainWindow::onStepsSent);

    loadSettings();
    log(tr("请填写后端地址、会话 ID、Token 和目标 exe（从 Web 录制页复制），然后点击「开始录制」。仅会录制目标 exe 的操作。"));
}

static QString decodeQueryValueAsUtf8(const QString &encoded)
{
    if (encoded.isEmpty()) return encoded;
    /* 手动 percent 解码为字节再按 UTF-8 转 QString，避免依赖 QUrl::fromPercentEncoding 的返回类型 */
    QByteArray raw = encoded.toLatin1();
    QByteArray decoded;
    decoded.reserve(raw.size());
    for (int i = 0; i < raw.size(); ) {
        if (raw[i] == '%' && i + 2 < raw.size()) {
            bool ok = false;
            int hex = raw.mid(i + 1, 2).toInt(&ok, 16);
            if (ok) {
                decoded.append(static_cast<char>(hex));
                i += 3;
                continue;
            }
        }
        if (raw[i] == '+')
            decoded.append(' ');
        else
            decoded.append(raw[i]);
        ++i;
    }
    return QString::fromUtf8(decoded);
}

void MainWindow::fillFromProtocolUrl(const QString &url, bool autoStart)
{
    if (url.isEmpty() || !url.startsWith(QStringLiteral("qtspy://"), Qt::CaseInsensitive))
        return;
    QUrl u(url);
    if (!u.isValid())
        return;
    /* 从原始 query 按 UTF-8 解码各参数，避免 QUrlQuery 在部分环境下解码异常 */
    QString baseUrl, sessionId, token, targetExe;
    QString query = u.query(QUrl::FullyEncoded);
    const QStringList pairs = query.split(QLatin1Char('&'));
    for (const QString &pair : pairs) {
        int eq = pair.indexOf(QLatin1Char('='));
        if (eq <= 0) continue;
        QString key = pair.left(eq).trimmed();
        QString val = pair.mid(eq + 1);
        QString decoded = decodeQueryValueAsUtf8(val).trimmed();
        if (key == QLatin1String("baseUrl")) baseUrl = decoded;
        else if (key == QLatin1String("sessionId")) sessionId = decoded;
        else if (key == QLatin1String("token")) token = decoded;
        else if (key == QLatin1String("targetExe")) targetExe = decoded;
    }
    if (!baseUrl.isEmpty())
        m_baseUrlEdit->setText(baseUrl);
    if (!sessionId.isEmpty())
        m_sessionIdEdit->setText(sessionId);
    if (!token.isEmpty())
        m_tokenEdit->setText(token);
    if (!targetExe.isEmpty())
        m_targetExeEdit->setText(targetExe);
    log(tr("已从网页填入参数。"));
    if (autoStart && !baseUrl.isEmpty() && !sessionId.isEmpty() && !targetExe.isEmpty()) {
        m_launchTargetAfter3s = true;
        m_pendingTargetExeForLaunch = targetExe;
        QTimer::singleShot(400, this, &MainWindow::onStartStop);
        QTimer::singleShot(3000, this, &MainWindow::launchTargetExe);
    }
}

MainWindow::~MainWindow()
{
    if (m_recording)
        m_recorder->stop();
    saveSettings();
}

void MainWindow::loadSettings()
{
    QSettings s(QSettings::IniFormat, QSettings::UserScope, QCoreApplication::organizationName(), QCoreApplication::applicationName());
    s.beginGroup(QStringLiteral("Spy"));
    m_baseUrlEdit->setText(s.value(QStringLiteral("baseUrl")).toString());
    m_sessionIdEdit->setText(s.value(QStringLiteral("sessionId")).toString());
    m_targetExeEdit->setText(s.value(QStringLiteral("targetExe")).toString());
    s.endGroup();
}

void MainWindow::saveSettings()
{
    QSettings s(QSettings::IniFormat, QSettings::UserScope, QCoreApplication::organizationName(), QCoreApplication::applicationName());
    s.beginGroup(QStringLiteral("Spy"));
    s.setValue(QStringLiteral("baseUrl"), m_baseUrlEdit->text().trimmed());
    s.setValue(QStringLiteral("sessionId"), m_sessionIdEdit->text().trimmed());
    s.setValue(QStringLiteral("targetExe"), m_targetExeEdit->text().trimmed());
    s.endGroup();
}

void MainWindow::log(const QString &text)
{
    m_logEdit->appendPlainText(QDateTime::currentDateTime().toString(QStringLiteral("hh:mm:ss ")) + text);
}

void MainWindow::onTargetWindowChanged(const QString &processInfo)
{
    m_targetLabel->setText(tr("当前目标: %1").arg(processInfo));
}

void MainWindow::setRecording(bool recording)
{
    m_recording = recording;
    m_startStopBtn->setText(recording ? tr("停止录制") : tr("开始录制"));
    m_baseUrlEdit->setEnabled(!recording);
    m_sessionIdEdit->setEnabled(!recording);
    m_tokenEdit->setEnabled(!recording);
    m_targetExeEdit->setEnabled(!recording);
}

void MainWindow::onStartStop()
{
    if (m_recording) {
        m_recorder->stop();
        setRecording(false);
        log(tr("已停止录制。"));
        return;
    }

    // 添加输入验证和崩溃保护
    QString baseUrl = m_baseUrlEdit->text().trimmed();
    QString sessionId = m_sessionIdEdit->text().trimmed();
    QString token = m_tokenEdit->text().trimmed();
    QString targetExe = m_targetExeEdit->text().trimmed();

    if (baseUrl.isEmpty()) {
        QMessageBox::warning(this, tr("配置"), tr("请填写后端地址。"));
        return;
    }
    if (sessionId.isEmpty()) {
        QMessageBox::warning(this, tr("配置"), tr("请填写会话 ID（从 Web 录制页复制）。"));
        return;
    }
    if (targetExe.isEmpty()) {
        QMessageBox::warning(this, tr("配置"), tr("请填写目标 exe（从 Web 录制页复制项目中的可执行文件路径）。"));
        return;
    }

    try {
        // 设置API配置
        m_api->setBaseUrl(baseUrl);
        m_api->setSessionId(sessionId);
        m_api->setToken(token);
        
        // 设置录制目标
        m_recorder->setTargetExe(targetExe);
        
        // 启动录制
        if (m_recorder->start()) {
            setRecording(true);
            log(tr("已开始录制，仅录制目标 exe 的操作。"));
            
            // 延迟启动目标程序，避免同时初始化导致冲突（用 QPointer 防止窗口已关闭时 use-after-free）
            if (!m_launchTargetAfter3s && !targetExe.isEmpty()) {
                QPointer<MainWindow> guard(this);
                QTimer::singleShot(1000, [guard, targetExe]() {
                    if (!guard) return;
                    guard->doLaunchTargetExe(targetExe);
                });
            }
        } else {
            log(tr("录制启动失败，请查看详细错误信息。"));
            QMessageBox::critical(this, tr("错误"), tr("录制启动失败，请检查配置和系统环境。"));
        }
    } catch (const std::exception& e) {
        log(tr("启动录制时发生异常: %1").arg(QString::fromStdString(e.what())));
        QMessageBox::critical(this, tr("错误"), tr("启动录制时发生异常: %1").arg(QString::fromStdString(e.what())));
    } catch (...) {
        log(tr("启动录制时发生未知异常"));
        QMessageBox::critical(this, tr("错误"), tr("启动录制时发生未知异常"));
    }
}

void MainWindow::launchTargetExe()
{
    m_launchTargetAfter3s = false;
    QString path = m_pendingTargetExeForLaunch.trimmed();
    if (path.isEmpty())
        path = m_targetExeEdit->text().trimmed();
    m_pendingTargetExeForLaunch.clear();
    log(tr("3s 定时：正在启动目标程序…"));
    if (!path.isEmpty())
        doLaunchTargetExe(path);
}

void MainWindow::doLaunchTargetExe(const QString &targetExe)
{
    if (targetExe.isEmpty()) return;
    QFileInfo fi(targetExe);
    QString exePath = fi.absoluteFilePath();
    QString workDir = fi.absolutePath();
    if (!fi.exists() || !fi.isFile()) {
        log(tr("目标 exe 不存在或不是文件，未自动启动: %1").arg(exePath));
        return;
    }
    QProcess p;
    p.setProgram(exePath);
    p.setArguments(QStringList());
    p.setWorkingDirectory(workDir);
    if (p.startDetached()) {
        log(tr("已启动目标程序: %1").arg(exePath));
    } else {
        log(tr("启动目标程序失败: %1").arg(exePath));
    }
}

void MainWindow::onStepRecorded(const QVariantMap &step)
{
    QVariantList list;
    list.append(step);
    m_api->sendSteps(list);
    QString action = step.value(QStringLiteral("action")).toString();
    log(tr("录制: %1").arg(action));
}

void MainWindow::onStepsSent(bool ok, const QString &message)
{
    if (!ok)
        log(tr("上报失败: %1").arg(message));
}

void MainWindow::onRecorderError(const QString &message)
{
    log(tr("错误: %1").arg(message));
    QMessageBox::warning(this, tr("Qt Spy"), message);
}
