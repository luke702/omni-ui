#include "logindialog.h"
#include <QLineEdit>
#include <QPushButton>
#include <QFormLayout>
#include <QHBoxLayout>
#include <QVBoxLayout>
#include <QMessageBox>
#include <QLabel>

LoginDialog::LoginDialog(QWidget *parent)
    : QDialog(parent)
{
    setWindowTitle("登录 - 图书管理系统");
    setFixedSize(320, 160);
    setupUi();
}

void LoginDialog::setupUi()
{
    QVBoxLayout *mainLayout = new QVBoxLayout(this);

    QFormLayout *formLayout = new QFormLayout();
    m_editUser = new QLineEdit(this);
    m_editUser->setPlaceholderText("请输入用户名");
    m_editUser->setMaxLength(32);
    m_editPass = new QLineEdit(this);
    m_editPass->setPlaceholderText("请输入密码");
    m_editPass->setEchoMode(QLineEdit::Password);
    m_editPass->setMaxLength(32);

    formLayout->addRow("用户名:", m_editUser);
    formLayout->addRow("密码:", m_editPass);
    mainLayout->addLayout(formLayout);

    QHBoxLayout *btnLayout = new QHBoxLayout();
    btnLayout->addStretch();
    m_btnLogin = new QPushButton("登录", this);
    m_btnCancel = new QPushButton("取消", this);
    connect(m_btnLogin, &QPushButton::clicked, this, &LoginDialog::onLogin);
    connect(m_btnCancel, &QPushButton::clicked, this, &QDialog::reject);

    m_editPass->setFocus();
    connect(m_editPass, &QLineEdit::returnPressed, this, &LoginDialog::onLogin);

    btnLayout->addWidget(m_btnLogin);
    btnLayout->addWidget(m_btnCancel);
    mainLayout->addLayout(btnLayout);
}

void LoginDialog::onLogin()
{
    QString user = m_editUser->text().trimmed();
    QString pass = m_editPass->text();

    if (user == QLatin1String("admin") && pass == QLatin1String("admin")) {
        accept();
        return;
    }
    QMessageBox::warning(this, "登录失败", "用户名或密码错误，请重试。");
    m_editPass->clear();
    m_editPass->setFocus();
}
