# Omarchy Radio Wallpaper

An Omarchy shell plugin that changes your desktop wallpaper to match the Omarchy Radio track that is playing. It puts your own wallpaper back when playback pauses or stops. All 33 tracks have their own wallpaper, and the plugin ships all of them.

![The 33 wallpapers](preview.jpg)

## Requirements

- Omarchy 4.6 or later (Quattro).
- `python3`, which Omarchy installs by default.
- A music player that publishes MPRIS track metadata, such as [cliamp](https://github.com/bjarneo/cliamp) playing Omarchy Radio.

The plugin makes no network requests. It reads track metadata from local MPRIS players and switches wallpapers with `omarchy theme bg set`.

## Install

```bash
omarchy plugin add https://github.com/JamesMoriartyDecripto/omarchy-radio-wallpaper --enable
```

The picture icon appears on the right of the bar. Start an Omarchy Radio track and the wallpaper follows it.

## Use

- **Left-click** the icon to see the current track, its wallpaper and the sync status.
- **Right-click** the icon, or choose **Pause automatic changes**, to stop following playback. Do the same again to resume. Pausing lasts until the shell restarts.
- **Open wallpapers folder** opens the folder with the images, so you can also set them by hand.
- From a terminal: `omarchy-shell radioWallpaper status`, `pause`, `resume` or `refresh`.

## How it handles your wallpaper

- Before it applies a track wallpaper, the plugin remembers the wallpaper you had. When playback pauses or stops, or an unknown track plays, it restores that wallpaper.
- If you pick a different wallpaper yourself while a track plays, your choice stays. The plugin changes it again only when the next track starts.
- If the wallpaper you had is gone, it falls back to the first wallpaper of your current theme.
- It matches tracks by title and artist or by the Omarchy Radio track URL, so playlist order and shuffle do not matter. When several players are playing, cliamp wins.
- It keeps its state in `~/.local/state/omarchy-radio-wallpaper/`.

## Configuration

To use your own images, set `OMARCHY_RADIO_WALLPAPERS` in your Omarchy session environment to a folder (an absolute path, or one relative to your home folder). Name the files as in [Tracks.js](Tracks.js).

## Update

```bash
omarchy plugin update io.github.jamesmoriartydecripto.radio-wallpaper
```

## Remove

```bash
omarchy plugin remove io.github.jamesmoriartydecripto.radio-wallpaper
```

When the plugin stops, it restores your wallpaper. To delete its saved state as well, run `rm -rf ~/.local/state/omarchy-radio-wallpaper`.

## Development

```bash
omarchy plugin validate .
omarchy agent look plugin .
python3 -m unittest discover -s tests
```

The interface is in English and Italian. To add a language, add a file to `i18n/`.

## License

The code is under the [MIT License](LICENSE). The wallpapers in `wallpapers/` and `preview.jpg` are under [CC BY 4.0](wallpapers/LICENSE.md). The track titles and artist names belong to the Omarchy Radio artists.
