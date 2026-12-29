#include <QCoreApplication>
#include <QFileInfo>
#include <QQmlComponent>
#include <QQmlEngine>
#include <QTimer>

int main(int argc, char **argv)
{
    QCoreApplication app(argc, argv);
    QQmlEngine engine;
    QObject::connect(&engine, &QQmlEngine::quit, &app, &QCoreApplication::quit);
    QObject::connect(&engine, &QQmlEngine::exit, &QCoreApplication::exit);
    QQmlComponent component(&engine, QUrl::fromLocalFile(QFileInfo("ui/test.qml").absoluteFilePath()));
    QScopedPointer<QObject> object(component.create());
    if (!object) {
        qCritical() << component.errors();
        return 1;
    }
    QTimer::singleShot(4000, [] { QCoreApplication::exit(2); });
    return app.exec();
}
