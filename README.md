# Sectioned Toolbox

A small Krita Python plugin that provides a replacement toolbox docker with visible section headings.

## Install from GitHub

1. Clone or download this repository.
2. Copy the `sectioned_toolbox` folder into Krita's Python plugin directory:

```text
~/.local/share/krita/pykrita/
```

If you use Flatpak Krita, the path is usually:

```text
~/.var/app/org.kde.krita/data/krita/pykrita/
```

3. Make sure `sectioned_toolbox.desktop` is in that same `pykrita` directory, alongside the `sectioned_toolbox` folder.
4. Start Krita, or restart it if it is already open.
5. In Krita, go to `Settings -> Configure Krita -> Python Plugin Manager` and enable `Sectioned Toolbox`.
6. Open the docker from `Settings -> Dockers -> Sectioned Toolbox`.

## Update

Replace the installed `sectioned_toolbox` folder with the latest version from GitHub, then restart Krita.
