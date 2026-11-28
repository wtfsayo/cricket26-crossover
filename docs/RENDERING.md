# Rendering and performance fixes

Getting into a match is one problem. Getting a match that looks right is another. With CrossOver 26.3's defaults, Cricket 26 draws black grass or flickering rectangular blocks across the field, depending on the graphics backend. This page records what each backend did and the fix that worked: replacing CrossOver's bundled DXMT v0.72 with DXMT v0.80.

## Where this was tested

| Component | Version |
| --- | --- |
| Mac | M4 Max (32-core GPU), 36 GB, macOS 27.2 |
| CrossOver | 26.3, Windows 10 x64 bottle |
| Game | A second Cricket 26 PC installation in its own bottle, title-screen version `1.0.3315` |

The Store build in [the method](METHOD.md) runs the same engine through the same DXMT path. I have not re-run this fix on that build, so treat it as the first thing to try there, not a verified result.

## What each backend did

CrossOver picks a backend per bottle: **Graphics** in the bottle settings, or `"CX_GRAPHICS_BACKEND"` under `[EnvironmentVariables]` in `cxbottle.conf` (`d3dmetal`, `dxmt`, `dxvk` or `wine`). With no value set, CrossOver chose D3DMetal for this game.

| Backend | Result |
| --- | --- |
| D3DMetal (CrossOver's automatic choice) | Near-field grass drew as black strands over the bottom half of the screen. Player sleeves and forearms showed blocky square patches on the team-selection screen. |
| DXMT v0.72 (bundled with CrossOver 26.3) | Grass was fixed. Rectangular, stair-stepped dark blocks covered the outfield, the pitch and the stadium roof, and changed shape from frame to frame. Player kits flickered in square blocks for one frame at a time. |
| DXVK (on MoltenVK) | Black screen, then a crash. The game builds mipmaps for a 3D texture, which MoltenVK cannot do: `vkCreateImageView(): 2D views on 3D images can only be used as color attachments`, followed by `DxvkMetaMipGenRenderPass: Failed to create target image view`. Not usable on a Mac. |
| **DXMT v0.80** | Clean field, roof and kits. Played without visible artifacts. |

A 5 minute 23 second screen recording under DXMT v0.72 showed the scale of it. In 34% of frames, part of the image changed for exactly one frame and then returned to the previous frame. The worst area was the centre of the screen, where the pitch and players are. The game ran at about 18 fps, with stalls close to one second.

## Settings that did not fix the blocks

I spent several launches on in-game settings before trying a newer DXMT. None of these removed the blocks under DXMT v0.72, so skip them:

| Change in `config.json` | Result |
| --- | --- |
| `shadows` 5 → 2 → 1 | Blocks unchanged |
| `shadows` 0 | Black screen. The settings menu never writes 0; use 1 as the lowest. |
| `fog` 1 → 0 | Blocks unchanged, including on the stadium roof |
| `grass` 1 → 0 and `lighting` 1 → 0 | Worse: the whole field became a checkerboard of light and dark rectangles |
| `WINEMSYNC` / `WINEESYNC` off | No effect; leave CrossOver's default |

Since the blocks survived every quality setting, the fault had to be in how the translation layer ran one of the game's passes, not in the settings.

## Why DXMT v0.80

Two items in the [v0.80 release notes](https://github.com/3Shain/dxmt/releases/tag/v0.80) matched:

- *Resource Synchronization based on `MTLFence` and intrapass barriers.* Square blocks that last one frame look like a pass reading a texture before the previous pass finishes writing it.
- *Tiebreak: Official game of the ATP and WTA: fixed broken lighting.* Tiebreak is a Big Ant Studios game on the same engine as Cricket 26.

I did not bisect v0.73 to v0.80, so I can't say which change fixed it. v0.80 worked; v0.72 did not.

DXMT also logs `CreateSamplerState: Unsupported border color (0.5, 0, 0, 0)` for this game, under both versions. Metal has only three border colours, so DXMT substitutes opaque white. It shows up in the log but did not cause visible errors once v0.80 was installed.

## Install DXMT v0.80 into CrossOver

CrossOver loads DXMT only from its own `lib/dxmt` folder inside the app; the bottle cannot point anywhere else. Copying CrossOver.app and patching the copy does not work either: macOS reports the modified copy as "damaged" and refuses to open it, even after ad-hoc re-signing. So the files are replaced in place, after a backup.

Quit the game and every other CrossOver program first; the script refuses to run while a `wineserver` is alive.

```sh
python3 scripts/install_dxmt.py
```

The script:

1. Downloads `dxmt-v0.80-builtin.tar.gz` from the DXMT release, or uses `--tarball PATH`.
2. Checks it against SHA-256 `8f260e36b5739e68f3bad613381441385c4dc7b85b78ba8de653d5a6a264529d`.
3. Copies CrossOver's current DXMT to `~/Library/Application Support/cricket26-crossover/dxmt-crossover-backup`. If that backup already holds a different DXMT, it stops instead of overwriting it.
4. Replaces the eleven DXMT files one at a time and checks them against the release.

Run it again after every CrossOver update, which puts the bundled version back. It does nothing when v0.80 is already installed. To go back to CrossOver's version:

```sh
python3 scripts/install_dxmt.py --restore
```

macOS did not flag CrossOver as damaged after the in-place replacement, and the game loaded the new `winemetal.so` (SHA-256 starting `3d50d7f3`). If a future macOS release does refuse to open the modified app, `--restore` or reinstalling CrossOver undoes it.

## Launch twice after switching backend

After changing the bottle's graphics backend, the first launch sometimes stayed on a black screen or misbehaved. Quitting and launching again worked every time. Expect some stutter in the first match on a new backend while it compiles shaders; later matches were smoother.

## Performance settings

On the M4 Max, the slow first runs never pushed the hardware hard. GPU use sat at 27–48%, the game used under two of fourteen CPU cores, and memory stayed above 50% free. Under Rosetta and DXMT, the cost is per draw call, mostly on one thread. The settings that cut draw calls (crowds, cloth, characters) helped more than resolution would have.

The game reads `config.json` at startup and rewrites it on exit, so edit it only while the game is closed:

```text
<bottle>/drive_c/users/crossover/Saved Games/Cricket 26/config.json
```

| Setting | Default it had | Used |
| --- | --- | --- |
| `crowdQuality` / `crowdCapacity` | 3 / 3 | 1 / 1 |
| `clothQuality` | 3 | 1 |
| `characters` / `frontendcharacters` | 2 / 2 | 1 / 1 |
| `shadows` | 5 | 2 |
| `ao` | 2 | 0 |
| `light_flares` / `dof` | 2 / 1 | 0 / 0 |
| `lighting` / `sky` / `bloom` | 2 / 2 / 2 | 1 / 1 / 1 |
| `grass`, `fog`, resolution, `antialiasing`, `fpsCap` 60 | unchanged | unchanged |

Peak memory dropped from 5.7 GB to 4.4 GB. I did not measure frame rate after the v0.80 change; it played smoothly enough that I stopped measuring. Try raising settings again on v0.80 before assuming you need these.

## Diagnosing a new artifact

These steps found the fix:

- Confirm which backend actually loaded. `lsof -p <game pid>` shows `lib/dxmt/x86_64-unix/winemetal.so` for DXMT and `lib/dxvk/x86_64-windows/d3d11.dll` for DXVK. For D3DMetal, `vmmap <pid>` shows `D3DMetal.framework`.
- Read CrossOver's launch log for backend warnings: `wine --bottle NAME --cx-log FILE ...`, or redirect stderr. DXMT and DXVK print their warnings there.
- Record the screen with ⌘⇧5 and compare consecutive frames. A region that changes for exactly one frame and then returns is a synchronization fault in the translation layer, not a slow frame. A capture with the game fullscreen in its own Space only works if the game is in front when recording starts.
