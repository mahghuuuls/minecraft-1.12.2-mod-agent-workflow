# Local publication preview

Use [Release Presentation](../../stages/8-release-presentation.md#interactive-publication-preview) for timing and ownership. The agent prepares a private JSON file and runs the generator. The owner opens the resulting HTML in a browser. No server, sign-in, package installation or network connection is needed to view it.

## Generate a snapshot

Use Python 3.11 or later. Rendering a Markdown page also uses PowerShell 7 (`pwsh` on PATH) and its built-in `ConvertFrom-Markdown`. No Python packages or online renderer are used.

```powershell
py -3 -I -B tools/publication-preview/build.py workspace/artwork/reviews/1.0.1/review.json workspace/artwork/reviews/1.0.1/review-01.html
```

Both command paths are relative to the working directory. Paths inside the JSON are relative to that JSON file unless absolute. Use a fresh output name each time. The tool refuses to overwrite files. HTML contains the supplied text, images and selected local paths. Keep it private, outside the mod repository and the screenshot upload folder. Do not put credentials or internal notes into the specification.

## Input

Only `stage`, `title` and `version` are required for review. Omit unassigned sections. This illustration assumes the spec lives at the location above and the referenced files exist.

```json
{
  "stage": "review",
  "title": "Example Mod",
  "version": "1.0.1",
  "summary": "Choose where your survival indicators appear.",
  "listing": {
    "Main category": "Utility & QoL",
    "License": "MIT"
  },
  "page": "../../../project/examplemod/MOD-PAGE.md",
  "guides": {
    "https://example.org/pack-rules": "../../../project/examplemod/PACK-RULES.md"
  },
  "images": {
    "https://example.org/editor.png": "../../../project/examplemod/docs/editor.png"
  },
  "icon": "../../branding/icon.png",
  "gallery": {
    "scope": "partial",
    "instructions": "Replace the old editor screenshot. Keep the existing featured image.",
    "folder": "../../screenshots/1.0.1",
    "items": [
      {
        "file": "01-editor.png",
        "title": "Moving a row",
        "description": "The selected row has a yellow outline.",
        "featured": false
      }
    ]
  },
  "changelog": "Rows now stay aligned while you change the text size.",
  "settings": {
    "Release type": "Release",
    "Minecraft": "1.12.2",
    "Loader": "Forge",
    "Environment": "Client",
    "Relations": "No required dependencies"
  },
  "checks": ["Check the colored disclosure, bullet spacing and embedded image in the platform editor."]
}
```

- `listing` and `settings` map labels to exact copyable strings. Include applicable fields such as source and issue URLs. `changelog` holds platform text, separate from repository notes. Use `demo` only for sample data.
- `page` reads UTF-8 Markdown. The Copy Markdown button uses the original text, including links, without a byte order mark. The preview displays basic formatting and the workflow disclaimer. Unsupported tags and unmatched image references generate notices. Relative links are inert. HTTP and HTTPS links open only on a click. Map each rendered image source explicitly to a reviewed PNG, JPEG or GIF. The generator never follows a URL or a filesystem path from the Markdown.
- `gallery.scope` is `new`, `replace` or `partial`. Supply items in sorted upload order, beginning with `01-`. At most one item can be featured. The generator checks folder contents, sequence and CurseForge caption lengths. Use the arrow keys or thumbnails to compare shots. Click a shot to inspect the original size. If the browser blocks clipboard access, the preview selects the field for manual copying.
- For a final `handoff`, add either a `fileNote` describing owner packaging or an `artifact` object with `path` (the normal player JAR under `build/libs/`) and `sha256` (the exact expected digest from the release handoff). A mismatch stops generation. Only the path, filename, size and digest are stored. The tool does not inspect JAR contents or revalidate a later change to the file.

### Local guide previews

Optionally map exact public links in the mod page to reviewed local Markdown files with `guides`. Omit this field when no guides are linked. Each URL must occur on the page. The preview embeds a sanitized copy of each guide, so it works before a push and offline. Click a marked link, then **Back to mod page** or Escape. Copy Markdown retains the public URLs and original line endings. Only mapped page links open local previews. Links inside guides do not cause other files to be read.

## Tests

```powershell
py -3 -I -B -m unittest discover -s tools/publication-preview -v
```

For browser checks, open a generated example offline at narrow and wide widths. Compare copied values with the sources, switch between Markdown and rendered views, change screenshots, inspect the featured choice, and check the release file status. Repeat with clipboard permission denied. Confirm that the upload folder still contains only its intended images.
