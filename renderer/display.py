from gi.repository import Gtk, Gdk
import cairo

try:
    from gi.repository import GtkLayerShell
except (ImportError, ValueError):
    GtkLayerShell = None

WINDOW_TITLE = "DesktopBackgroundRenderer"


def putToDisplay(data, cairoContext, screenWidth, screenHeight, backgroundColour="#000000", usableArea=None):
    '''
    Takes the 2d matrix of pixels and puts them onto the screen
    '''

    cols, rows = data.settings["width"], data.settings["height"]
    print(data.settings)

    def parseColour(hexColour):
        rgba = Gdk.RGBA()
        rgba.parse(hexColour)
        return rgba.red, rgba.green, rgba.blue

    cairoContext.set_source_rgb(*parseColour(backgroundColour))
    cairoContext.paint()

    if usableArea is None:
        areaLeft, areaTop, areaWidth, areaHeight = 0, 0, screenWidth, screenHeight
    else:
        areaLeft, areaTop, areaWidth, areaHeight = usableArea

    cairoContext.select_font_face("monospace", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)

    verticalScale = data.settings.get("verticalScale", 0.75)

    refSize = 100.0
    cairoContext.set_font_matrix(cairo.Matrix(refSize, 0, 0, refSize * verticalScale, 0, 0))
    fontExtents = cairoContext.font_extents()
    hashExtents = cairoContext.text_extents("#")
    mExtents = cairoContext.text_extents("M")

    widthRatio = max(fontExtents[3], mExtents.width, hashExtents.width) / refSize * 1.08
    heightRatio = max(hashExtents.height, mExtents.height) / refSize * 1.18

    margin = 0
    availWidth = max(1, areaWidth - 2 * margin)
    availHeight = max(1, areaHeight - 2 * margin)

    fontSize = max(1.0, min(availWidth / (cols * widthRatio), availHeight / (rows * heightRatio)))
    cellWidth = fontSize * widthRatio
    cellHeight = fontSize * heightRatio

    gridLeft = areaLeft + (areaWidth - cols * cellWidth) / 2
    gridTop = areaTop + (areaHeight - rows * cellHeight) / 2

    cairoContext.set_font_matrix(cairo.Matrix(fontSize, 0, 0, fontSize * verticalScale, 0, 0))
    cairoContext.set_source_rgb(*parseColour("#FFFFFF"))

    extentsCache = {}

    for rowIndex in range(rows):
        row = data.display[rowIndex]
        cellCentreY = gridTop + (rowIndex + 0.5) * cellHeight
        for columnIndex in range(cols):
            character = row[columnIndex]
            extents = extentsCache.get(character)
            if extents is None:
                extents = cairoContext.text_extents(character)
                extentsCache[character] = extents

            cellCentreX = gridLeft + (columnIndex + 0.5) * cellWidth

            cairoContext.move_to(
                cellCentreX - (extents.width / 2 + extents.x_bearing),
                cellCentreY - (extents.height / 2 + extents.y_bearing)
            )

            cairoContext.show_text(character)


def createWindow(data, backgroundColour="#000000"):
    '''
    Creates the window the display gets rendered to
    '''

    window = Gtk.Window()
    window.set_title(WINDOW_TITLE)
    window.set_role(WINDOW_TITLE)
    window.set_app_paintable(True)
    window.set_decorated(False)
    window.set_accept_focus(False)
    window.set_focus_on_map(False)

    display = Gdk.Display.get_default()
    monitor = display.get_primary_monitor() or display.get_monitor(0)
    geometry = monitor.get_geometry()

    useLayerShell = GtkLayerShell is not None and GtkLayerShell.is_supported()

    if useLayerShell:
        GtkLayerShell.init_for_window(window)
        GtkLayerShell.set_monitor(window, monitor)
        GtkLayerShell.set_layer(window, GtkLayerShell.Layer.BACKGROUND)
        GtkLayerShell.set_exclusive_zone(window, -1)
        GtkLayerShell.set_keyboard_mode(window, GtkLayerShell.KeyboardMode.NONE)

        for edge in (GtkLayerShell.Edge.TOP, GtkLayerShell.Edge.BOTTOM, GtkLayerShell.Edge.LEFT, GtkLayerShell.Edge.RIGHT):
            GtkLayerShell.set_anchor(window, edge, True)
    else:
        window.set_type_hint(Gdk.WindowTypeHint.DESKTOP)
        window.set_skip_taskbar_hint(True)
        window.set_skip_pager_hint(True)
        window.set_keep_below(True)
        window.stick()
        window.set_default_size(geometry.width, geometry.height)
        window.resize(geometry.width, geometry.height)
        window.move(geometry.x, geometry.y)

        if "Wayland" in type(display).__name__:
            print(
                "Warning: Running on Wayland without layer-shell support; "
                "desktop hints will be ignored unless run via XWayland "
                "(GDK_BACKEND=x11 with DISPLAY set) or a GNOME Shell extension."
            )

    drawingArea = Gtk.DrawingArea()

    def onDraw(widget, cairoContext):
        width = widget.get_allocated_width()
        height = widget.get_allocated_height()
        usableArea = getUsableArea(widget, width, height)
        putToDisplay(data, cairoContext, width, height, backgroundColour, usableArea=usableArea)

    drawingArea.connect("draw", onDraw)

    window.add(drawingArea)
    window.show_all()

    if not useLayerShell:
        window.move(geometry.x, geometry.y)

    return window, drawingArea


def getUsableArea(widget, screenWidth, screenHeight):
    display = widget.get_display()
    gdkWindow = widget.get_window()
    monitor = None
    if gdkWindow is not None:
        monitor = display.get_monitor_at_window(gdkWindow)
    if monitor is None:
        monitor = display.get_primary_monitor() or display.get_monitor(0)

    geometry = monitor.get_geometry()
    workarea = monitor.get_workarea()

    if gdkWindow is not None and "Wayland" not in type(display).__name__:
        _, winX, winY = gdkWindow.get_origin()
    else:
        winX, winY = geometry.x, geometry.y

    areaLeft = max(0, workarea.x - winX)
    areaTop = max(0, workarea.y - winY)
    areaRight = min(screenWidth, workarea.x + workarea.width - winX)
    areaBottom = min(screenHeight, workarea.y + workarea.height - winY)

    return areaLeft, areaTop, max(1, areaRight - areaLeft), max(1, areaBottom - areaTop)

