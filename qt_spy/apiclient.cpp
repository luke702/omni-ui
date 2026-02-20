#include "apiclient.h"
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QNetworkReply>
#include <QNetworkRequest>
#include <QUrlQuery>

ApiClient::ApiClient(QObject *parent) : QObject(parent)
{
    m_nam = new QNetworkAccessManager(this);
}

void ApiClient::setBaseUrl(const QString &url)
{
    m_baseUrl = url.trimmed();
    if (m_baseUrl.endsWith(QLatin1Char('/')))
        m_baseUrl.chop(1);
}

void ApiClient::setSessionId(const QString &id)
{
    m_sessionId = id.trimmed();
}

void ApiClient::setToken(const QString &token)
{
    m_token = token.trimmed();
}

void ApiClient::sendSteps(const QVariantList &steps)
{
    if (m_baseUrl.isEmpty() || m_sessionId.isEmpty()) {
        emit stepsSent(false, tr("请先设置后端地址和会话 ID"));
        return;
    }

    QUrl url(m_baseUrl + QStringLiteral("/api/v1/qt/recording/sessions/") + m_sessionId + QStringLiteral("/steps"));
    QNetworkRequest req(url);
    req.setHeader(QNetworkRequest::ContentTypeHeader, QStringLiteral("application/json"));
    if (!m_token.isEmpty())
        req.setRawHeader("Authorization", ("Bearer " + m_token).toUtf8());

    QJsonArray arr;
    for (const QVariant &v : steps) {
        QJsonObject obj = QJsonObject::fromVariantMap(v.toMap());
        arr.append(obj);
    }
    QJsonObject body;
    body.insert(QStringLiteral("steps"), arr);
    QByteArray data = QJsonDocument(body).toJson(QJsonDocument::Compact);

    QNetworkReply *reply = m_nam->put(req, data);
    connect(reply, &QNetworkReply::finished, this, [this, reply]() { onFinished(reply); });
}

void ApiClient::onFinished(QNetworkReply *reply)
{
    reply->deleteLater();
    int code = reply->attribute(QNetworkRequest::HttpStatusCodeAttribute).toInt();
    QByteArray resp = reply->readAll();
    QString msg = QString::fromUtf8(resp);
    if (code >= 200 && code < 300)
        emit stepsSent(true, tr("已上报 %1 步").arg(msg));
    else
        emit stepsSent(false, tr("HTTP %1: %2").arg(code).arg(msg));
}
