import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Services.Mpris
import "Tracks.js" as Tracks

Item {
  id: root

  property var players: Mpris.players.values
  readonly property var track: Tracks.playingTrack(players)
  readonly property bool following: preferences.followPlayback
  readonly property bool changing: changes.running || worker.running
  readonly property string desired: following && track ? track.file : ""
  readonly property string owner: String(Date.now()) + "-" + Math.random().toString(36).slice(2)
  readonly property string helper: decodeURIComponent(String(Qt.resolvedUrl("wallpaper.py")).replace(/^file:\/\//, ""))
  readonly property string wallpaperDirectory: {
    const path = Quickshell.env("OMARCHY_RADIO_WALLPAPERS")
    if (!path) return decodeURIComponent(String(Qt.resolvedUrl("wallpapers")).replace(/^file:\/\//, ""))
    return path.startsWith("/") ? path : Quickshell.env("HOME") + "/" + path
  }
  property var requested: null
  property int lastExitCode: 0

  onDesiredChanged: changes.restart()
  Component.onCompleted: changes.start()
  Component.onDestruction: {
    if (requested)
      Quickshell.execDetached(["python3", helper, "release", owner])
  }

  PersistentProperties {
    id: preferences
    reloadableId: "radio-wallpaper"
    property bool followPlayback: true
  }

  Timer {
    id: changes
    interval: 400
    onTriggered: root.reconcile()
  }

  function toggleFollowing() {
    preferences.followPlayback = !following
  }

  function openDirectory() {
    Quickshell.execDetached(["xdg-open", wallpaperDirectory])
  }

  function reconcile() {
    if (worker.running || requested === desired) return
    requested = desired
    worker.command = ["python3", helper, "reconcile", owner, requested]
    worker.running = true
  }

  Process {
    id: worker
    stderr: StdioCollector {
      onStreamFinished: {
        var message = String(text || "").trim()
        if (message) console.warn("radio-wallpaper: " + message)
      }
    }
    onExited: function(exitCode) {
      root.lastExitCode = exitCode
      if (root.requested !== root.desired && !changes.running)
        changes.restart()
    }
  }

  IpcHandler {
    target: "radioWallpaper"
    function status(): string {
      return JSON.stringify({
        title: root.track ? root.track.title : "",
        artist: root.track ? root.track.artist : "",
        filename: root.desired,
        following: root.following,
        changing: root.changing,
        lastExitCode: root.lastExitCode
      })
    }
    function refresh(): string {
      root.requested = null
      changes.restart()
      return "ok"
    }
    function pause(): string {
      if (root.following) root.toggleFollowing()
      return "ok"
    }
    function resume(): string {
      if (!root.following) root.toggleFollowing()
      return "ok"
    }
  }
}
