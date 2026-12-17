import json
import os
import signal

if (
    os.environ.get("XDG_SESSION_TYPE") == "wayland"
    and "GNOME" in os.environ.get("XDG_CURRENT_DESKTOP", "").upper()
):
    os.environ.setdefault("GDK_BACKEND", "x11,wayland")

import gi
try:
    gi.require_version("GtkLayerShell", "0.1")
except ValueError:
    pass
gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk

from renderer.display import createWindow


class backgroundData:
    def __init__(self, backgroundName):
        self.backgroundName = backgroundName
        self.update()        

    def update(self):
        with open(f"backgrounds/{self.backgroundName}/settings.json") as file:
            self.settings = json.load(file)

        with open(f"backgrounds/{self.backgroundName}/objects.json") as file:
            self.objects = json.load(file)

        self.display = [["#"] * self.settings["width"] for _ in range(self.settings["height"])]


def main():
    signal.signal(signal.SIGINT, signal.SIG_DFL)

    data = backgroundData("test")

    window, drawingArea = createWindow(data=data)

    def frame():
        data.update()
        drawingArea.queue_draw()
        return True

    GLib.timeout_add(1000 // data.settings["fps"], frame)
    Gtk.main()


main()