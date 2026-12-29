import QtQuick 2.15
import QtQuick.Layouts 1.15
import org.kde.plasma.core 2.0 as PlasmaCore
import org.kde.plasma.components 3.0 as PlasmaComponents
import "Status.js" as Status

Item {
    id: strip
    property var devices: Status.empty().devices
    property bool vertical: false
    property bool busy: false
    signal refreshRequested()
    implicitWidth: grid.implicitWidth + 12
    implicitHeight: grid.implicitHeight + 8
    Layout.minimumWidth: implicitWidth
    Layout.minimumHeight: implicitHeight
    Layout.preferredWidth: implicitWidth
    Layout.preferredHeight: implicitHeight
    Accessible.name: "Заряд мыши и наушников"
    Accessible.description: devices.map(function(d) {
        return d.name + ': ' + Status.chargeText(d) + ', ' + Status.stateText(d.status)
    }).join(', ')
    Accessible.role: Accessible.Button
    Accessible.onPressAction: refreshRequested()

    GridLayout {
        id: grid
        anchors.centerIn: parent
        columns: strip.vertical ? 1 : 2
        columnSpacing: 16
        rowSpacing: 8
        Repeater {
            model: strip.devices
            delegate: GridLayout {
                columns: strip.vertical ? 1 : 2
                columnSpacing: 5
                rowSpacing: 0
                PlasmaComponents.Label {
                    text: modelData.icon
                    font.family: "Noto Color Emoji"
                    font.pixelSize: 23
                    Layout.alignment: Qt.AlignCenter
                    opacity: Status.hasCharge(modelData) ? 1 : 0.45
                    Image {
                        anchors.top: parent.top
                        anchors.right: parent.right
                        width: 12
                        height: 16
                        sourceSize.width: 24
                        sourceSize.height: 32
                        source: "charging.svg"
                        visible: Status.isCharging(modelData)
                    }
                }
                PlasmaComponents.Label {
                    text: Status.chargeText(modelData)
                    font.pixelSize: strip.vertical ? 12 : 14
                    font.weight: Font.DemiBold
                    color: Status.isLow(modelData) ? PlasmaCore.Theme.negativeTextColor : PlasmaCore.Theme.textColor
                    opacity: Status.hasCharge(modelData) ? 1 : 0.55
                    Layout.alignment: Qt.AlignCenter
                }
            }
        }
    }
    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.LeftButton
        cursorShape: strip.busy ? Qt.BusyCursor : Qt.PointingHandCursor
        onClicked: strip.refreshRequested()
    }
}
