import QtQuick 2.15
import "../package/contents/ui" as Widget

Rectangle {
    width: 364
    height: 190
    color: "#2e3440"
    function pair(mouse, headset) {
        return [{id:'mouse',name:'Mouse',icon:'🖱',percentage:82,status:mouse},
                {id:'headset',name:'Headset',icon:'🎧',percentage:43,status:headset}]
    }
    Column {
        x: 16
        anchors.verticalCenter: parent.verticalCenter
        spacing: 9
        Repeater {
            model: [pair("discharging", "discharging"), pair("charging", "discharging"),
                    pair("discharging", "charging"), pair("charging", "charging")]
            Widget.BatteryStrip { devices: modelData }
        }
    }
    Rectangle { width: 1; height: parent.height - 36; color: "#4c566a"; x: 227; y: 18 }
    Widget.BatteryStrip {
        x: 275
        anchors.verticalCenter: parent.verticalCenter
        vertical: true
        devices: pair("charging", "charging")
    }
}
