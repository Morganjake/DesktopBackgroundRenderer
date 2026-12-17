## Showing the Background in GNOME Overview

GNOME's Activities Overview renders its own static wallpaper layer and hides `DESKTOP`-type windows. To show the live background inside the Overview as well, install the included companion GNOME Shell extension:

```bash
./gnome-extension/install.sh
```

On GNOME Wayland, newly installed extensions are only discovered after a session restart. Log out and log back in once, then run:

```bash
gnome-extensions enable desktop-background-renderer@local
```
