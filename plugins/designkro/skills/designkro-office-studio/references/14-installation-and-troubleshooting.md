# 14 — Installation and troubleshooting

Designkro is a Claude Code skill. It runs on Python 3.9+ with the standard
library only. No packages are required for the core pipeline.

---

## 1. Install

### Option A — Claude Code plugin marketplace (recommended)

```bash
/plugin marketplace add roushan62/Designkro
/plugin install designkro@designkro
```

Restart Claude Code. The skill appears as `designkro-office-studio`.

### Option B — Manual copy (personal skill)

```bash
git clone https://github.com/roushan62/Designkro.git
cp -r Designkro/plugins/designkro/skills/designkro-office-studio \
      ~/.claude/skills/designkro-office-studio
```

On Windows, use `%USERPROFILE%\.claude\skills\`.

### Option C — Project skill

```bash
cp -r Designkro/plugins/designkro/skills/designkro-office-studio \
      /path/to/your-project/.claude/skills/designkro-office-studio
```

Project skills are committed with the repo and follow the project.

### Option D — Cross-agent installer

```bash
npx -y skills add roushan62/Designkro --skill designkro-office-studio
```

or, with GitHub CLI 2.90+:

```bash
gh skill install roushan62/Designkro designkro-office-studio
```

### Verify

```bash
python3 ~/.claude/skills/designkro-office-studio/scripts/dk.py --version
python3 ~/.claude/skills/designkro-office-studio/scripts/dk.py --help
```

In Claude Code, type `/skills` and confirm `designkro-office-studio` is listed.

---

## 2. Requirements

| Requirement | Needed for | Notes |
| --- | --- | --- |
| Python 3.9+ | Everything | Uses only the standard library. |
| `Pillow` (optional) | Converting PNG to JPEG, resizing | `pip install Pillow`; not required by the pipeline. |
| `LibreOffice` (optional) | Converting the PPTX to PDF for review | Not required to build the deck. |
| SketchUp (optional) | Generating the `.skp` from `build_model.rb` | Pro or Studio; Make may not export `.skp`. |
| Internet (optional) | The browser 3D preview (three.js CDN) | Bundle three.js locally for offline. |
| An image renderer (optional) | Producing the renders | Midjourney, Gemini, OpenAI, ComfyUI, a render farm. |

---

## 3. Troubleshooting

### `ModuleNotFoundError: No module named 'dklib'`

You are running `dk.py` from the wrong directory. Run it with its full path, or
`cd` into the skill's `scripts` folder. The script adds its own folder to
`sys.path`, so the full path always works.

### `error: 'project' is not empty`

`dk init` refuses to overwrite. Use `--force`, or choose a new folder.

### `YamlSubsetError: could not parse line N`

The YAML reader supports a subset. Check for:
- tabs instead of two spaces;
- a value containing a colon followed by a space (quote it);
- a multi-line string without `|`;
- a list item with a nested map that is not indented consistently.

Fix the line, or convert the file to JSON (`.json` is always supported).

### `FileNotFoundError: areas.csv`

The project folder does not have an area schedule. Run `dk init`, copy your
`areas.csv` in, or run `dk ingest --areas your-file.csv`.

### `KeyError: 'unknown style ...'`

Use one of the keys in `assets/style-library/styles.json`. Run
`python3 dk.py concept --project . --style warm-minimal`.

### The PPTX will not open

Designkro writes OOXML directly. If PowerPoint reports a repair:
1. Check the file size; a 0 KB file means the build failed.
2. Open it in LibreOffice or Google Slides to see whether the content is there.
3. Check that every image path exists and is a PNG/JPEG.
4. Re-run `dk assemble`; the deck is rebuilt from scratch.

If the problem persists, open `proposal.html` — it has the same story and works
in any browser.

### The deck has no images

`discover_images` looks in `renders/images/` for files named by shot id or zone
id. Rename your renders to `Z01-HERO.png`, `Z03-DETAIL.png`, etc., or add a
`renders/plan.json` that maps them.

### The 3D preview is blank

- Open the browser console. If you see a CORS or import error, the CDN is
  blocked. Download three.js locally and update the import map.
- If the model is empty, `plan.json` has no rooms. Check the file.
- If the camera is inside a wall, press "Plan view" or reload.

### The SketchUp script errors

- Run it in SketchUp's Ruby Console, not in a terminal.
- Check that `plan.json` has at least one room with a polygon.
- If `add_face` fails, a polygon is self-intersecting. Fix the polygon order
  (clockwise or counter-clockwise, no crossing edges).
- If the model is tiny or huge, check the units: `model.json` is in metres.

### `UnicodeEncodeError` on Windows

Set `PYTHONUTF8=1` or `chcp 65001` before running. The pipeline writes UTF-8.

### Permission denied

The project folder is read-only. Choose a writable folder, or run
`chmod -R u+w`.

### Images are huge

The example uses 1920 × 1080 JPEGs. If your renderer outputs 8K PNGs, convert
them with Pillow:

```python
from PIL import Image
im = Image.open("render.png").convert("RGB")
im.resize((1920, 1080), Image.LANCZOS).save("render.jpg", quality=86, optimize=True)
```

### The gate fails on `IMAGE_PRIORITY_MISSING`

You are at `stage: issue` and some priority-1 spaces have no hero render. Either
render them, or — if the deck is genuinely a concept review — set
`stage: concept` in `brief.yaml` so the finding becomes the honest
`IMAGE_PRIORITY_PARTIAL` warning, and label the missing spaces visual in
production in the deck and the ZIP readme. Do not silence the check with
`--allow-no-images` for a client issue.

---

## 4. Upgrade

```bash
cd Designkro
git pull
```

If you installed manually, re-copy the skill folder. Your project folders are
untouched; the pipeline reads and writes the same file names.

---

## 5. Uninstall

```bash
rm -rf ~/.claude/skills/designkro-office-studio
```

Or, for a plugin:

```bash
/plugin uninstall designkro@designkro
```

---

## 6. Support checklist

- [ ] `dk.py --version` prints `Designkro 1.0.0`.
- [ ] `dk.py --help` lists all commands.
- [ ] `dk.py areas --project <example>` runs.
- [ ] `dk.py assemble --project <example>` builds the deck.
- [ ] The deck opens in PowerPoint, Keynote or Google Slides.
- [ ] The 3D preview opens in a browser.
