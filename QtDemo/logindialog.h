#ifndef LOGINDIALOG_H
#define LOGINDIALOG_H

#include <QDialog>

class QLineEdit;
class QPushButton;

class LoginDialog : public QDialog
{
    Q_OBJECT
public:
    explicit LoginDialog(QWidget *parent = nullptr);

private slots:
    void onLogin();

private:
    void setupUi();

    QLineEdit *m_editUser = nullptr;
    QLineEdit *m_editPass = nullptr;
    QPushButton *m_btnLogin = nullptr;
    QPushButton *m_btnCancel = nullptr;
};

#endif // LOGINDIALOG_H
