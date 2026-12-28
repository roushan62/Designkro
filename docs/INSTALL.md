# Installation and setup

Designkro is a Claude Code skill with a Python engine. The engine needs Python
3.9+ and the standard library. Nothing else is required to produce a deck, a ZIP
or a 3D preview.

---

## 1. Install the skill

### Option A — Claude Code plugin marketplace (recommended)

```bash
/plugin marketplace add roushan62/Designkro
/plugin install designkro@designkro
```

Restart Claude Code. The skill appears as `designkro-office-studio` in `/skills`.

### Option B — Manual copy (personal skill)

```bash
git clone https://github.com/roushan62/Designkro.git
cp -r Designkro/plugins/designkro/skills/designkro-office-studio \
      ~/.claude/skills/designkro-office-studio
```

### Option C — Project skill

```bash
cp -r Designkro/plugins/designkro/skills/designkro-office-studio \
      /path/to/your-project/.claude/skills/designkro-office-studio
```

A project skill is committed with the repo, so the whole team gets it.

### Option D — Cross-agent installers

```bash
npx -y skills add roushan62/Designkro --skill designkro-office-studio
```

```bash
gh skill install roushan62/Designkro designkro-office-studio
```

---

## 2. Verify

```bash
python3 ~/.claude/skills/designkro-office-studio/scripts/dk.py --version
python3 ~/.claude/skills/designkro-office-studio/scripts/dk.py --help
```

In Claude Code:

```
/skills
```

You should see `designkro-office-studio` with the description about turning a 2D
layout into a client proposal.

---

## 3. Requirements

| Requirement | Needed for | Notes |
| --- | --- | --- |
| Python 3.9+ | Everything | The engine uses only the standard library. |
| `Pillow` (optional) | Converting PNG renders to JPEG, resizing | `pip install Pillow`. The pipeline does not need it. |
| `LibreOffice` (optional) | Converting the PPTX to PDF for review | `soffice --headless --convert-to pdf`. |
| SketchUp (optional) | Generating the `.skp` from `build_model.rb` | Pro or Studio. SketchUp Make cannot save `.skp`. |
| Internet (optional) | The browser 3D preview loads three.js from a CDN | Bundle three.js locally for offline use. |
| An image renderer (optional) | Producing the actual renders | Midjourney, Gemini, OpenAI, ComfyUI, a render farm or a manual workflow. |

### Windows

- Use `py -3` if `python3` is not on PATH.
- If you see `UnicodeEncodeError`, set `PYTHONUTF8=1` or run `chcp 65001`.
- The skill folder lives at `%USERPROFILE%\.claude\skills\`.
- Path separators in commands: use `/` or `\` consistently; the engine accepts
  both.

### macOS and Linux

- `python3` is usually available. If not, install Python 3.9+ from python.org or
  your package manager.
- `cp -r` copies the whole skill folder, including `assets/` and
  `references/`.

---

## 4. First project

```bash
DK=~/.claude/skills/designkro-office-studio/scripts/dk.py

python3 $DK init --project ./acme-hq \
      --client Acme --project-name "Bengaluru HQ" \
      --area 2800 --people 90 --city Bengaluru \
      --style warm-minimal
```

This creates:

```
acme-hq/
  brief.yaml     project and client details
  client.yaml    brand, people, tone
  areas.csv      area schedule template
  boq.csv        BOQ template
```

Fill in the files, then:

```bash
python3 $DK areas    --project ./acme-hq
python3 $DK boq      --project ./acme-hq
python3 $DK concept  --project ./acme-hq --style warm-minimal
python3 $DK renders  --project ./acme-hq
python3 $DK assemble --project ./acme-hq
python3 $DK qc       --project ./acme-hq
```

---

## 5. Bringing your own drawing

`dk init` creates an area-schedule template. You can also bring a schedule
generated from your drawing:

```bash
python3 $DK ingest --project ./acme-hq --areas ./drawing-areas.csv
```

The CSV needs at least these columns:

```csv
zone_id,name,type,area_m2,capacity
Z01,Reception,reception,144,0
Z03,Workstation A,workstation,720,30
```

Optional columns: `windows`, `doors`, `adjacent`, `height_m`, `notes`,
`confidence`, `boq_refs`.

For the plan sheet and the 3D model, add `plan.json` with the traced geometry.
See `examples/sample-corporate-office/build_fixture.py` for a worked example of
deriving `areas.csv` and `plan.json` from one source of truth.

---

## 6. Troubleshooting

### `ModuleNotFoundError: No module named 'dklib'`

Run `dk.py` with its full path. The script inserts its own directory into
`sys.path`, so the full path always works.

### `error: 'project' is not empty`

`dk init` refuses to overwrite. Use `--force`, or choose a new folder.

### `YamlSubsetError: could not parse line N`

The YAML reader supports a practical subset. Common causes:

- tabs instead of two spaces;
- a colon followed by a space inside a value (quote it);
- a multi-line string without a block indicator;
- inconsistent indentation in a list of maps.

Convert the file to JSON (`.json` is always supported) if you need full YAML.

### `FileNotFoundError: areas.csv`

The project folder has no area schedule. Run `dk init`, copy your `areas.csv` in,
or run `dk ingest --areas your-file.csv`.

### `KeyError: 'unknown style ...'`

Use one of the keys in `assets/style-library/styles.json`:

```
warm-minimal, industrial-loft, biophilic-contemporary,
heritage-craft, tech-forward, hospitality-lounge,
boutique-brutalist, scandinavian-light, mid-century-modern,
executive-classic, creative-studio, wellness-first
```

### The PPTX will not open

1. Check the file size; a 0 KB file means the build failed.
2. Open it in LibreOffice or Google Slides to see whether the content is there.
3. Check that every image path exists and is a PNG or JPEG.
4. Re-run `dk assemble`; the deck is rebuilt from scratch.

If it still fails, open `out/proposal.html` — the same story in a browser.

### The deck has no images

`assemble` looks in `renders/images/` for files named by shot id or zone id
(`Z01-HERO.png`, `Z03-DETAIL.png`). Rename your renders, or add a
`renders/plan.json` that maps them.

### The 3D preview is blank

- Open the browser console. A CORS or import error means the CDN is blocked.
  Download three.js and `OrbitControls.js` locally and update the import map.
- An empty scene usually means `plan.json` has no rooms.
- If the camera is inside a wall, press Plan view or reload.

### The SketchUp script errors

- Run it in the SketchUp Ruby Console, not a terminal.
- Check that `plan.json` has at least one room with a polygon.
- If `add_face` fails, a polygon is self-intersecting. Fix the vertex order.
- If the model is tiny or huge, check the units: `model.json` is in metres.

### `UnicodeEncodeError` on Windows

Set `PYTHONUTF8=1` or run `chcp 65001`.

### Images are huge

Convert 8K PNGs to 1920 x 1080 JPEGs with Pillow:

```python
from PIL import Image
im = Image.open("render.png").convert("RGB")
im.resize((1920, 1080), Image.LANCZOS).save("render.jpg", quality=86, optimize=True)
```

### The gate fails on `IMAGE_PRIORITY_MISSING`

Render the hero view for every client-facing space, or run the gate with
`--allow-no-images` for a concept-only issue. Do not issue a client deck with
missing hero images unless you label them visual in production.

---

## 7. Upgrade

```bash
cd Designkro
git pull
```

If you installed manually, re-copy the skill folder. Your project folders are
untouched; the pipeline uses the same file names.

---

## 8. Uninstall

```bash
rm -rf ~/.claude/skills/designkro-office-studio
```

Or, for a plugin:

```bash
/plugin uninstall designkro@designkro
```

---

## 9. Checklist

- [ ] `dk.py --version` prints `Designkro 1.0.0`.
- [ ] `dk.py --help` lists all 15 commands.
- [ ] `dk.py areas --project <example>` runs.
- [ ] `dk.py assemble --project <example>` builds the deck.
- [ ] The deck opens in PowerPoint, Keynote or Google Slides.
- [ ] The 3D preview opens in a browser.
- [ ] `/skills` lists `designkro-office-studio`.
