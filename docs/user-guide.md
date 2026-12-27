# Local Dream Desktop user guide

Make images on your Android phone from your computer.
Your phone runs the models; your computer saves the pictures and their settings.
This is an unofficial companion, not affiliated with
[Local Dream](https://github.com/xororz/local-dream).

## Download

**Windows:** download the portable ZIP from [Releases](../../../releases), extract
the whole folder, then double-click **Local Dream Desktop.exe**. No Python
installation is needed. Keep the extracted files together.

SmartScreen may warn because the app is unsigned. If you trust the download,
choose **More info → Run anyway**.

**Linux:** [run from source](#run-from-source); no download is published. CI builds and
smoke-tests a portable package (start, page, quit, CLI), but it has not been tried with a
real phone.

**macOS:** run from source; no tested package. The package described in
[Release packaging](../packaging/README.md) is an **UNTESTED, unsigned candidate**:
a one-directory `tar.gz` with a shell launcher, without signing or notarization.

Gatekeeper may block it. After verifying the archive and trusting its origin,
you may remove the quarantine attribute from the extracted folder:

```sh
xattr -dr com.apple.quarantine LocalDreamDesktop
```

Then run the shell launcher. No macOS CI job is enabled.

## Before you start

- Install [Local Dream](https://github.com/xororz/local-dream) with host mode (Device link) on a supported Android phone.
- Download a model inside the phone app.
- Put the phone and computer on the same Wi-Fi, **or** connect them with a USB cable.

## Connect

### Wi-Fi

1. Put the phone and computer on the same Wi-Fi.
2. On the phone, open **Local Dream → ⋮ More → Device link → Enter host mode**.
3. The desktop page finds the phone within seconds. Select **Connect** beside its name.

No extra software is needed for this connection. Later, entering host mode on the phone
is enough: this computer reconnects by itself.

If the phone does not show up, open **Phone not showing up?** and type the IP shown on
the phone. Some networks (guest Wi-Fi, some VPNs) do not let devices see each other.

If the network gave the phone a new address, it shows up as a new phone: connect it and
remove the old entry.

A phone already connected to this computer by wireless debugging shows up even with host
mode off: **Connect** opens host mode for you, if the phone is unlocked.

### USB

1. Install [Android Platform-Tools](https://developer.android.com/tools/releases/platform-tools)
   and put `adb` on your PATH.
2. Enable **USB debugging** in the phone's developer options.
3. Plug in the cable and allow this computer on the phone.
4. The phone shows up in the page. Select **Connect**: it opens host mode for you, if the
   phone is unlocked.

After the first time, plugging in the cable is enough. **Find it**, under **Phone not
showing up?**, searches again and can restore a phone you removed. USB has automated tests only and has not
been tested on real hardware.

Keep host mode running while generating. Use **Refresh** beside Model after
downloading or removing models on the phone.

## Generate

Pick a model, write a prompt and select **Generate**.

- **Image-to-image:** add a picture to guide the result on a compatible model.
- **Mask brush:** paint the part of your source image you want to change.
- **Reference editing:** supply one to three pictures with FLUX.2 Klein or Qwen Image 2.1;
  see [compatibility](#compatibility) below.

Large photos are fine: the page makes them smaller before sending them.

**Cancel** stops the image being made. The phone is expected to stop at the end of the
step it is on (not yet tried on a real phone). Nothing is saved, unless the finished
image had already arrived.

The prompt, the negative prompt and the settings are still there after you reload or
reopen the page. They stay in the browser that shows the page. Pictures you added and painted masks are not
restored.

## Quit

Close the window, or the browser tab. The program stops about 10 seconds later. An image
that is being made is finished and saved first, and the program stops after it.

**Quit Local Dream Desktop** in the page does the same at once. If an image is running,
choose **Quit after this image** to let it finish saving. For macOS / Linux source runs,
**Ctrl+C** in the launcher's terminal also stops it. A program started with `--no-browser`
keeps running until you quit it.

## Where images are saved

Images go to **~/LocalDreamDesktop**, in folders by day, with JSON settings beside
each PNG. To change the folder, create `local.json` beside the executable
(beside `sdgen.py` for source runs), with an `out` setting, for example:

```json
{"out": "~/Pictures/LocalDream"}
```

On Windows, write the folder with `/` or `\\` (`"D:/Pictures"`). A single `\` starts
a JSON escape, so it can break the file or change the path. An invalid file is ignored and images go to the default folder: run
`python sdgen.py devices` (`ldd devices` in the package) to see the warning.

Set `LDPC_CONFIG` to another configuration file path to override the default
`local.json` location. Configuration is never read from the package's internal
resource folder. Restart the desktop app after changing this file.

## Troubleshooting

| Message or symptom | What to do |
|---|---|
| “Nothing answered at that address” | Check the phone's IP and enter host mode again. |
| “Couldn't reach” / timeout | Check that both devices are on the same Wi-Fi and that the network allows them to communicate. |
| “ADB is unavailable” / “USB debugging not authorized” | Install Platform-Tools, check PATH and the cable, then tap **Allow** on the phone. Wi-Fi by IP works without adb. |
| “No model on the phone yet” | Download one in Local Dream, then select **Refresh** beside Model. |
| “The model failed to load” | Check the model in the phone app or choose another model. |
| Low memory / “Local Dream closed” | Close other phone apps, try a smaller supported size or fewer references, then reopen host mode and retry. A lost connection alone does not prove low memory. |
| “Connection lost” in the page | Start Local Dream Desktop again and reopen its page. Check the current job before retrying; generation is not automatically resent. |
| “Port 47865 is unavailable” or “Another version of Local Dream Desktop is still running” | An older Local Dream Desktop keeps running after its tab is closed: open `http://127.0.0.1:47865/`, select **Quit Local Dream Desktop**, then launch again. Otherwise close the application that uses the port; check `studio.log` in the output folder if startup still fails. |

## Compatibility

**TESTED** means a real-device run, not support for every phone. The official-app
runs below used one Windows 11 PC and official Local Dream **3.0.0-alpha.5** on
one phone.

The packaged Windows build was extracted to a folder with spaces;
connection was over Wi-Fi, with adb not installed or unreachable.

| Status | Coverage |
|---|---|
| TESTED | Wi-Fi connection, entering host mode through the phone app, text-to-image and an inpainting mask on an SD1.5 NPU model with the official app. |
| TESTED | Packaged Windows build: first-run page and Wi-Fi onboarding; wrong IP shows “Couldn't reach that address in time…”; connection by IP. |
| TESTED | Packaged Windows build: text-to-image saved with its JSON; inpainting changes pixels inside the mask while leaving the outside approximately unchanged; history survives a page reload. |
| TESTED | Packaged Windows build: closing the phone app shows manual host-mode steps with no adb action offered; reopening host mode reconnects automatically within seconds. Quit through `/api/quit` stops the desktop app. |
| UNTESTED WITH THE OFFICIAL APP | FLUX.2 Klein reference editing with two references, and Z-Image Turbo inpainting masks. |
| AUTOMATED ONLY | USB forwarding and reconnection (not tested on real hardware), multiple phones, CLI JSON contract, quit while busy and failure diagnosis. |
| AUTOMATED ONLY | Finding a phone in host mode on the network, and **Connect** beside a phone that was found. |
| AUTOMATED ONLY | Linux package build and packaged smoke test (start, page, quit, CLI) on a CI Ubuntu runner. |
| UNTESTED | macOS source and package; Linux with a real phone. |
| UNTESTED | Qwen Image 2.1, SDXL, Anima, USB with Wi-Fi off on real hardware, and app versions other than 3.0.0-alpha.5. |
| UNSUPPORTED | Running models on the PC, iOS, and phones or chips unsupported by Local Dream itself. The phone app requires recent Snapdragon chips for DiT models. |

## Security

The official phone app's host mode has **no authentication**. Use a trusted
network or USB, and never expose its ports to the internet. The desktop server
binds to **127.0.0.1 only**. Turn off USB debugging when you no longer need it.

## Run from source

Install **Python 3.11+** and open a terminal in the source folder.

**Windows:** install the dependency, then double-click **Local Dream Desktop.cmd**:

```powershell
python -m pip install -r requirements.txt
```

**macOS / Linux:** create a virtual environment, install the dependency and launch:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
sh local-dream-desktop.sh
```

The shell launcher automatically uses `.venv`. It opens **http://127.0.0.1:47865/**;
continue with [Connect](#connect) and [Generate](#generate).
You can also run `python local_dream_desktop.py` on Windows or
`.venv/bin/python local_dream_desktop.py` on macOS / Linux.

## CLI

For scripts or coding assistants, the CLI supports `--json`:

```sh
python sdgen.py devices --json
python sdgen.py gen "A quiet forest at sunrise" --json
```

On macOS / Linux, use `.venv/bin/python` from the install step.
In the Windows package, use `ldd.exe --cli devices --json` instead.
The optional assistant skill and other developer details are documented in
[How it works](how-it-works.md). See also [Engineering notes](ENGINEERING.md)
and the [changelog](../CHANGELOG.md).

License and acknowledgments are in the [README](../README.md#license).
