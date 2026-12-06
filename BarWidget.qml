import QtQuick
import qs.Commons as Commons
import qs.Ui

BarWidget {
  id: root
  moduleName: "io.github.jamesmoriartydecripto.radio-wallpaper"

  property var service: bar?.shell?.serviceFor(moduleName) ?? null
  property bool popupOpen: false
  readonly property var track: service?.track ?? null

  implicitWidth: launcher.implicitWidth
  implicitHeight: launcher.implicitHeight

  function close() { popupOpen = false }

  function imageUrl() {
    if (!popupOpen || !track || !service) return ""
    const filename = service.wallpaperDirectory + "/" + track.file
    return "file://" + filename.split("/").map(encodeURIComponent).join("/")
  }

  Commons.Translations {
    id: strings
    directory: Qt.resolvedUrl("i18n")
  }

  WidgetButton {
    id: launcher
    anchors.fill: parent
    bar: root.bar
    text: "󰸉"
    tooltipText: strings.t("name")
    dimmed: !!root.service && !root.service.following
    active: !!root.track && !!root.service?.following
    activeColor: Commons.Color.accent
    pressFeedbackButtons: Qt.LeftButton | Qt.RightButton
    onPressed: function(button) {
      if (button === Qt.LeftButton) root.popupOpen = !root.popupOpen
      else if (button === Qt.RightButton && root.service) root.service.toggleFollowing()
    }
  }

  PopupCard {
    id: popup
    anchorItem: launcher
    bar: root.bar
    owner: root
    open: root.popupOpen
    contentWidth: popup.fittedContentWidth(Commons.Style.space(316))
    contentHeight: popup.fittedContentHeight(content.implicitHeight)

    Column {
      id: content
      width: parent.width
      spacing: Commons.Style.space(8)

      Text {
        width: parent.width
        textFormat: Text.PlainText
        text: strings.t("name")
        color: Commons.Color.popups.text
        font.family: Commons.Style.font.family
        font.pixelSize: Commons.Style.font.subtitle
        font.bold: true
        elide: Text.ElideRight
      }

      Text {
        width: parent.width
        textFormat: Text.PlainText
        text: !root.service ? strings.t("unavailable")
          : root.service.changing ? strings.t("changing")
          : root.service.lastExitCode !== 0 ? strings.t("error")
          : !root.service.following ? strings.t("paused")
          : root.track ? strings.t("following") : strings.t("waiting")
        color: Commons.Color.popups.text
        opacity: 0.78
        font.family: Commons.Style.font.family
        font.pixelSize: Commons.Style.font.bodySmall
        wrapMode: Text.Wrap
      }

      Image {
        visible: status === Image.Ready
        width: parent.width
        height: width * 9 / 16
        source: root.imageUrl()
        sourceSize: Qt.size(640, 360)
        asynchronous: true
        cache: false
        fillMode: Image.PreserveAspectCrop
      }

      Column {
        visible: !!root.track
        width: parent.width
        spacing: Commons.Style.space(2)

        Text {
          width: parent.width
          textFormat: Text.PlainText
          text: root.track?.title ?? ""
          color: Commons.Color.popups.text
          font.family: Commons.Style.font.family
          font.pixelSize: Commons.Style.font.body
          font.bold: true
          wrapMode: Text.Wrap
        }

        Text {
          width: parent.width
          textFormat: Text.PlainText
          text: root.track?.artist ?? ""
          color: Commons.Color.popups.text
          opacity: 0.78
          font.family: Commons.Style.font.family
          font.pixelSize: Commons.Style.font.bodySmall
          elide: Text.ElideRight
        }
      }

      Column {
        width: parent.width
        spacing: Commons.Style.space(4)

        Button {
          width: parent.width
          foreground: Commons.Color.popups.text
          text: root.service?.following ? strings.t("pause") : strings.t("resume")
          iconText: root.service?.following ? "󰏤" : "󰐊"
          focusable: true
          leftAlign: true
          enabled: !!root.service
          onClicked: root.service.toggleFollowing()
        }

        Button {
          width: parent.width
          foreground: Commons.Color.popups.text
          text: strings.t("folder")
          iconText: "󰉋"
          focusable: true
          leftAlign: true
          enabled: !!root.service
          onClicked: {
            root.service.openDirectory()
            root.close()
          }
        }
      }
    }
  }
}
