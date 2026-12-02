# Outfit Customizer by Vyom — version 2.0

A Python / CustomTkinter desktop app for organizing a digital closet, creating outfit
combinations, and planning what to wear. The original student-team project won first
place at a university hackathon; this repository now includes the rebuilt application source.

## App screenshots

Screenshots of the running version 2.0 desktop app with demo outfits.
Click an image to see it at full size.

[![Outfit Customizer home screen](docs/screenshots/home.png)](docs/screenshots/home.png)

| Choose clothing | Customize a look |
|---|---|
| [![Closet with clothing categories and a live outfit preview](docs/screenshots/closet.png)](docs/screenshots/closet.png) | [![Wardrobe with a locked shirt and controls for changing other pieces](docs/screenshots/wardrobe.png)](docs/screenshots/wardrobe.png) |

| Saved outfits | Plan for an occasion |
|---|---|
| [![Three saved outfits with controls to wear or delete them](docs/screenshots/saved-outfits.png)](docs/screenshots/saved-outfits.png) | [![Outfit planner with description, date, time, occasion, and weather controls](docs/screenshots/planner.png)](docs/screenshots/planner.png) |

[See an example of three generated dinner outfit recommendations](docs/screenshots/planner-results.jpg).

## New in this version

- **Upload → matching illustration:** Upload a clothing photo and sample its main and accent
  colors. Choose its shape (including hoodies and jackets), a solid/striped/checked pattern,
  and any color adjustments. The live preview uses the same illustration renderer as the
  starter clothing. Save the result straight into your closet.
- **Outfit planner:** Describe an occasion, such as “Dinner tomorrow at 7 pm, smart casual,
  no hat.” Get up to three distinct combinations using clothing you actually own, with
  explanations, clothing gaps, and support for your locked pieces.
- **Dated outfit plans:** Choose **Save plan** under a suggestion to associate it with a
  particular date and time. Reopen it from **Your outfit plans** on the planner screen.
- **No-hat looks:** Choose **No hat** in the Closet. The planner also omits hats for most
  smart/formal looks unless requested or locked.

### Update from version 1

Close the app before updating. Back up your existing **data/wardrobe.db**, then replace the
code files with this version. Keep your existing **data** folder and **.venv** folder.
If extracting into a separate folder, copy your previous **data** folder into the new
`Outfit-Customizer` folder. Open **START_WINDOWS.bat** again. Existing clothing and saved
outfits are preserved; the new planning tables are added automatically.

### Photo illustration details

In **Closet → Upload / add clothing**, upload a PNG/JPG/WebP photo. Choose the correct
category and clothing shape, then adjust the preview. Photos with one garment against a
plain background give the best color samples. Transparent PNGs work too.

This is a local, template-based illustration conversion: it samples the photo's palette
and uses your chosen shape/pattern. It simplifies logos, exact tailoring, complex prints,
and fabric details. It does not automatically recognize the type of garment. Your original
photo is retained in the database; **Keep original photo** is also available as a display option.
Nothing is uploaded to a server, and no API key is required.

### Describe your plans

Open **Outfit planner** and enter a description. Supported examples:

```text
Formal interview on Monday at 9 am, no hat
Dinner tomorrow at 7 pm, smart casual, avoid red
Campus on Friday afternoon, cold weather, purple hoodie
Workout tomorrow morning, warm weather, no jeans
```

The Date, Time, Occasion, and Weather fields let you set details explicitly. Dates use
`YYYY-MM-DD`; times use 24-hour `HH:MM`. Leave date/time blank to use the description
(or today at 09:00 if unspecified). Specific fields override the corresponding detail in
your description. Turn off **Keep my locked wardrobe pieces** to let the planner choose
every piece. If you change the details after generating, generate again before saving.

Suggestions use offline style rules and the style/weather tags you assign to clothing.
They support common occasion, color, garment, date, and time terms; the controls are useful
for more specific requests. Weather is a user-selected preference, not a live forecast.
Outfit plans are stored inside the app; saving a plan does not create a system reminder.

---

## Project history

This version rebuilds the original hackathon application's workflow from its screenshots
and description after the original zyBooks source was lost. It includes a refreshed interface,
original illustrated garments, custom photo imports, and an occasion-based outfit planner.
The historical demo and screenshots below show the earlier prototype's appearance.

## Start on Windows

1. Select **Code → Download ZIP** on GitHub and extract the entire ZIP into a normal folder,
   or clone this repository.
2. Install **Python 3.10 or newer** from [python.org](https://www.python.org/downloads/) if needed.
   Keep the installer's pip and Tcl/Tk options enabled.
3. Double-click **START_WINDOWS.bat**. The first run creates a local Python environment and
   downloads CustomTkinter and Pillow. Later runs work offline.

Keep all project files together. Running directly inside the ZIP will not work.

## Start manually (Windows, macOS, or Linux)

Open a terminal in this folder:

```text
python -m venv .venv
```

Activate it on Windows:

```text
.venv\Scripts\activate
```

Or on macOS / Linux:

```sh
source .venv/bin/activate
```

Then:

```text
python -m pip install -r requirements.txt
python main.py
```

Some Linux distributions package Tk separately; install your distribution's `python3-tk`
package if Python reports that `tkinter` is missing. A graphical desktop is required.
This reconstruction was tested on Windows with Python 3.13, CustomTkinter 6.0.0, and Pillow 13.0.0.

## Use the app

- **Home:** Continue into the closet or open the wardrobe.
- **Closet:** Select a hat, shirt, pair of pants, and shoes. Each selected piece has an orange border.
  The preview updates immediately. Scroll each category independently to see all six starter pieces.
- **Upload / add clothing:** Import a photo and preview a matching illustrated piece, or build
  one by choosing its shape, colors, and pattern. Set style and weather tags for the planner.
  Originals are copied into the database. The original-photo display option keeps its background.
- **Wardrobe:** Cycle pieces with the arrows. Lock a piece to keep it while **Randomize unlocked**
  changes the others. Unlock it to cycle again. **Reset** restores the first piece in each category
  and clears locks. An explicit selection in the Closet can replace a locked piece.
- **Save outfit:** Enter a unique name, then find it in **Saved outfits**. **Wear this** reopens it
  in the wardrobe. **Delete** removes only the saved combination, after confirmation.
- **Export look as PNG:** Save the current outfit as a 1000 × 1400 image.
- **Shortcuts:** Ctrl+S saves an outfit; Ctrl+R randomizes unlocked pieces and opens the wardrobe.

Your current choices and locks are saved after each change and restored at the next launch.
There is no login, cloud account, server, or API key.

## Back up your work

All custom clothing photos, illustrations, saved outfits, dated plans, and current choices live in **data/wardrobe.db**
beside `main.py`. Close the app and copy that file somewhere safe. To restore, close the app
and replace the file with your backup. Do not delete `data` when updating the code.

Use a different data folder if desired:

```text
python main.py --data-dir "C:\MyWardrobeData"
```

## Code organization

```text
main.py                         Entry point
outfit_customizer/app.py         Desktop screens and actions
outfit_customizer/models.py      Outfit selection, locks, randomization
outfit_customizer/storage.py     SQLite catalog, outfits, and draft persistence
outfit_customizer/catalog.py     Starter categories and 24 clothing pieces
outfit_customizer/artwork.py     Illustrations, photo handling, PNG composition
outfit_customizer/photo_style.py Foreground color sampling from uploads
outfit_customizer/import_ui.py   Photo-to-illustration preview and import
outfit_customizer/planner.py     Description parsing and outfit scoring
outfit_customizer/planner_ui.py  Suggestions and dated outfit plans
outfit_customizer/theme.py       Shared interface colors
outfit_customizer/widgets.py     Scrolling behavior and page-transition handling
tests/test_wardrobe.py           Persistence and selection behavior tests
tests/test_features.py           Imports, planning rules, and upgrade tests
```

Categories are database rows rather than columns, so adding a category does not require a
database migration. The selection screen and wardrobe controls are generated from those rows.
Illustrations for new categories use a generic shape unless you provide a photo or extend the renderer.

Run the tests after installing requirements:

```text
python -m unittest discover -s tests -v
```

## zyBooks

Run this desktop version locally in Python, VS Code, or PyCharm. A zyBooks activity needs a
graphical desktop and permission to install the libraries to run this interface; a console-only
activity cannot display it. No access to your lost zyBooks files is needed by this reconstruction.

## Original hackathon demo

[Watch the original app demo](https://drive.google.com/file/d/1EXmlPoMBV3whtTnDj0fc3KJ9gpmdS0-q/view?usp=sharing)

| Main screen | Closet |
|---|---|
| <img width="380" alt="Original Outfit Customizer main screen" src="https://github.com/user-attachments/assets/bbdca3b6-ff46-45f3-a918-bef0d023194f" /> | <img width="380" alt="Original digital closet view" src="https://github.com/user-attachments/assets/9aad3263-f183-4466-871c-b19c59f505d3" /> |

| Outfit selection | Wardrobe |
|---|---|
| <img width="380" alt="Original outfit selection screen" src="https://github.com/user-attachments/assets/a9352231-b369-4e3f-bbc5-d928f39b5fd3" /> | <img width="380" alt="Original wardrobe screen" src="https://github.com/user-attachments/assets/205097e2-4d1f-4421-92f1-e8152b1a486d" /> |

## Original project credits

Vyom Patel — Lead GUI Developer & Backend Logic.  
Osamah Albayomi — Structural Manager.  
Muhammad Musa Bilal — Web Designer.

The source repository's MIT license is included. The replacement implementation and
illustrations are included under the same license.
