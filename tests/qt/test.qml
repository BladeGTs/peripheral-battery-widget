import QtQml 2.15
import "../native" 1.0 as Native

Native.BatteryProcess {
    readonly property url script: Qt.resolvedUrl("../fake worker.py")
    property int step: 0
    Component.onCompleted: start(script)
    onSnapshot: {
        var expected = ["готов", "обновлён", "готов", "обновлён", null, "готов"]
        if (JSON.parse(payload).state !== expected[step]) {
            console.error("Unexpected snapshot at step", step, payload)
            return Qt.exit(1)
        }
        switch (step++) {
        case 0: refresh(); break
        case 1: stop(); start(script); break
        case 2: refresh(); break
        case 3: refresh(); break // second refresh makes the fake worker crash
        case 5: Qt.quit(); break // destruction must also reap a running worker
        }
    }
    onStopped: {
        if (step !== 4 || !reason) {
            console.error("Unexpected stop at step", step, reason)
            return Qt.exit(1)
        }
        step++
        start(script)
    }
}
