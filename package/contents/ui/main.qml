import QtQuick 2.15
import org.kde.plasma.core 2.0 as PlasmaCore
import org.kde.plasma.plasmoid 2.0
import "../native" 1.0 as Native
import "Status.js" as Status

Item {
    id: root
    property var snapshot: Status.empty()
    property bool busy: false
    function start() {
        restartTimer.stop()
        busy = true
        watchdog.restart()
        backend.start(Qt.resolvedUrl("../scripts/battery.py"))
    }
    function refresh() {
        if (restartTimer.running) start()
        else if (!busy) {
            busy = true
            backend.refresh()
        }
    }
    function failed(reason) {
        watchdog.stop()
        busy = false
        snapshot = Status.empty("error", reason)
        restartTimer.restart()
    }
    Plasmoid.title: "Заряд периферии"
    Plasmoid.icon: "battery"
    Plasmoid.status: PlasmaCore.Types.ActiveStatus
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    Plasmoid.toolTipMainText: busy ? "Заряд периферии · обновление…" : "Заряд периферии"
    Plasmoid.toolTipTextFormat: Text.PlainText
    Plasmoid.toolTipSubText: Status.tooltip(snapshot)
    Plasmoid.preferredRepresentation: Plasmoid.compactRepresentation
    Plasmoid.compactRepresentation: BatteryStrip {
        devices: root.snapshot.devices
        busy: root.busy
        vertical: plasmoid.formFactor === PlasmaCore.Types.Vertical
        onRefreshRequested: root.refresh()
    }
    Plasmoid.fullRepresentation: BatteryStrip {
        devices: root.snapshot.devices
        busy: root.busy
        onRefreshRequested: root.refresh()
    }
    Native.BatteryProcess {
        id: backend
        onSnapshot: {
            root.snapshot = Status.parse(payload, Date.now())
            root.busy = root.snapshot.busy === true
            watchdog.restart()
        }
        onStopped: root.failed(reason)
    }
    Timer {
        id: restartTimer
        interval: 5000
        onTriggered: root.start()
    }
    Timer {
        id: watchdog
        // Both devices may be idle for 60 s, followed by up to 12 s of HID I/O.
        interval: 80000
        onTriggered: {
            backend.stop()
            root.failed("Нет ответа от процесса чтения заряда")
        }
    }
    Timer {
        interval: 10000
        running: true
        repeat: true
        onTriggered: {
            // Wall time advances during suspend even when the polling clock pauses.
            var fresh = Status.expire(root.snapshot, Date.now())
            if (fresh !== root.snapshot) {
                root.snapshot = fresh
                root.refresh()
            }
        }
    }
    Component.onCompleted: start()
    Component.onDestruction: backend.stop()
}
