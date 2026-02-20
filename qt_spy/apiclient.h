#ifndef APICLIENT_H
#define APICLIENT_H

#include <QObject>
#include <QString>
#include <QVariantMap>

class QNetworkAccessManager;
class QNetworkReply;

class ApiClient : public QObject
{
    Q_OBJECT
public:
    explicit ApiClient(QObject *parent = nullptr);
    void setBaseUrl(const QString &url);
    void setSessionId(const QString &id);
    void setToken(const QString &token);
    void sendSteps(const QVariantList &steps);

signals:
    void stepsSent(bool ok, const QString &message);

private:
    void onFinished(QNetworkReply *reply);

    QNetworkAccessManager *m_nam = nullptr;
    QString m_baseUrl;
    QString m_sessionId;
    QString m_token;
};

#endif // APICLIENT_H
