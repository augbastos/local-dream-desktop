# Changelog

## 0.3.0 — December 2026

- The page finds the phone by itself, on the same Wi-Fi or on the cable, and connects it
  with one click. Typing the IP address is only needed on networks that block the search.

- A phone already reached by adb is connected even with host mode off: the program opens
  host mode on it.

- On Windows the page opens in a window of its own, in your default browser when that is
  Edge, Chrome or Brave and in Edge otherwise. Elsewhere it opens in a browser tab.

- Closing the page now stops the program too. It kept running until **Quit** was used. An
  image that is being made is finished and saved first.

- **Cancel** frees the page at once, also while the phone is still being reached.

- **Refresh** beside Model updates every phone that answers. Another phone or the USB
  connection with a problem kept the old list on screen.

- One faulty USB device no longer stops other phones from being added.

- With two phones, opening the page while the last one used is off no longer replaces
  its negative prompt, seed and settings with the defaults of the other. If it comes
  back before you change anything, the page returns to it.

- A full disk, or a folder that cannot be written to, is reported as a problem saving on
  this computer, not as a problem with the phone or the settings.

- The command in the installed assistant skill also works in Git Bash on Windows.

## 0.2.0 — December 2026

- **Cancel** stops the image being made and frees the page, even when the phone no
  longer answers. If the phone has left the network, that can take some seconds.

- Reloading or reopening the page keeps the prompt, the negative prompt and the
  settings. With two tabs open, the last one changed is kept.

- Starting this version while an older one still runs says so and how to quit it.

- The page accepts large photos: it makes one above 6 MiB or 16 megapixels smaller
  before it is sent.

- Minimum Python is now 3.11 and Pillow 13 is required. Pillow 13 carries the
  fixes for the open Pillow security advisories and needs Python 3.11 or newer.

- A short Wi-Fi drop no longer resets the settings, erases a painted mask or moves the
  page to another phone.

- Image-to-image accepts WebP sources and keeps photos upright; before, the app
  received them as they were and could not read WebP or the rotation.

- A detailed photo with a mask is no longer refused as larger than 6 MiB.

- A picture opened from the history stays open while another one is being made,
  and a file dropped beside the button no longer replaces the page.

- A stuck adb or a faulty USB device no longer takes phones on Wi-Fi offline, and a
  USB phone whose Wi-Fi is off can be added.

- A connection made in the background no longer closes the open picture. A picture
  without its JSON file opens without blank details, and unnamed form fields now have
  screen-reader names.

- An unusable `local.json` prints a warning, and one saved by Notepad with a
  byte-order mark is read. The error for a missing `--image` file names it, and
  the one for an unknown `--model` says how to list the models.

- Removing a phone or switching its connection after a failed image no longer shows that
  failure again, and the buttons that ask before quitting keep the keyboard focus.

## 0.1.0 — October 2026

First public release candidate.

- Browser companion for Local Dream host mode over Wi-Fi or USB, with multiple
  phone records, model refresh and explicit restoration of removed USB phones.

- Text-to-image, image-to-image, an inpainting mask brush and reference editing
  for compatible models; image history and PNGs with matching JSON settings.

- Model-aware settings, memory advisories and failure diagnosis with manual
  recovery actions; connection-loss handling without automatic generation retries.

- Windows portable packaging, a console CLI with JSON output, an optional
  assistant skill and a page Quit action that can wait for the current image.

- Loopback-only desktop server, request and image validation, five interface
  languages, source launchers and documented compatibility limits.
