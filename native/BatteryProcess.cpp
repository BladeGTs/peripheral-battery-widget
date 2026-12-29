// SPDX-License-Identifier: GPL-2.0-or-later
#include <QFileInfo>
#include <QProcess>
#include <QQmlExtensionPlugin>
#include <QtQml/qqml.h>
#include <QUrl>

class BatteryProcess : public QObject
{
    Q_OBJECT
public:
    BatteryProcess()
    {
        process.setProcessChannelMode(QProcess::ForwardedErrorChannel);
        connect(&process, &QProcess::readyReadStandardOutput, this, [this] {
            while (!stopping && process.canReadLine())
                emit snapshot(QString::fromUtf8(process.readLine().trimmed()));
        });
        connect(&process, &QProcess::errorOccurred, this, [this](QProcess::ProcessError error) {
            // All other exit paths are reported once by finished().
            if (!stopping && error == QProcess::FailedToStart)
                emit stopped(process.errorString());
        });
        connect(&process, qOverload<int, QProcess::ExitStatus>(&QProcess::finished),
                this, [this](int code, QProcess::ExitStatus status) {
            if (!stopping)
                emit stopped(status == QProcess::CrashExit
                    ? tr("Процесс чтения заряда аварийно завершился")
                    : tr("Процесс чтения заряда завершился (код %1)").arg(code));
        });
    }

    ~BatteryProcess() override { stop(); }

    Q_INVOKABLE void start(const QUrl &script)
    {
        if (process.state() != QProcess::NotRunning)
            return;
        if (!script.isLocalFile() || !QFileInfo(script.toLocalFile()).isFile()) {
            emit stopped(tr("Не найден локальный скрипт чтения заряда"));
            return;
        }
        stopping = false;
        process.start(QStringLiteral("/usr/bin/python3"),
                      {QStringLiteral("-u"), script.toLocalFile(), QStringLiteral("--watch")});
    }

    Q_INVOKABLE void refresh()
    {
        if (!stopping && process.state() == QProcess::Running)
            process.write("refresh\n");
    }

    Q_INVOKABLE void stop()
    {
        stopping = true;
        if (process.state() == QProcess::NotRunning)
            return;
        // EOF asks the worker to exit. Bound the wait even during a blocked HID read.
        process.closeWriteChannel();
        if (!process.waitForFinished(50) && process.state() != QProcess::NotRunning) {
            process.kill();
            process.waitForFinished(100);
        }
    }

signals:
    void snapshot(const QString &payload);
    void stopped(const QString &reason);

private:
    QProcess process;
    bool stopping = false;
};

class BatteryPlugin : public QQmlExtensionPlugin
{
    Q_OBJECT
    Q_PLUGIN_METADATA(IID QQmlExtensionInterface_iid)
public:
    void registerTypes(const char *uri) override
    {
        qmlRegisterType<BatteryProcess>(uri, 1, 0, "BatteryProcess");
    }
};

#include "BatteryProcess.moc"
