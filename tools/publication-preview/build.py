"""Build a private, self-contained release preview from explicitly selected inputs."""
import argparse
import base64
import hashlib
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(obj, required, optional=()):
    require(isinstance(obj, dict), "Expected an object")
    require(set(required) <= obj.keys() <= set(required) | set(optional),
            f"Check fields. Required {required}, optional {optional}, found {list(obj)}")


def text(value):
    require(isinstance(value, str) and value.strip() and '\x00' not in value, "Expected nonempty text")
    return value


def image(path):
    data = path.read_bytes()
    signatures = [(b'\x89PNG\r\n\x1a\n', 'png'), (b'\xff\xd8\xff', 'jpeg'), (b'GIF8', 'gif')]
    for signature, fmt in signatures:
        if data.startswith(signature):
            return f'data:image/{fmt};base64,' + base64.b64encode(data).decode('ascii')
    raise ValueError(f"Expected PNG, JPEG or GIF at {path}")


def markdown(source):
    # Pass Markdown as data, never as a PowerShell expression or a command-line argument.
    script = ("$ErrorActionPreference='Stop'; [Console]::InputEncoding=[Text.UTF8Encoding]::new($false); "
              "[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false); "
              "[Console]::Write((ConvertFrom-Markdown -InputObject ([Console]::In.ReadToEnd())).Html)")
    # On Windows, text-mode stdin would expand existing CRLF to CRCRLF.
    # Normalize only the renderer input. The copyable page keeps its original text.
    source = source.replace('\r\n', '\n')
    run = subprocess.run(['pwsh', '-NoProfile', '-NonInteractive', '-Command', script],
                         input=source, encoding='utf-8', capture_output=True, timeout=45)
    require(run.returncode == 0, f"Markdown rendering failed. Check PowerShell 7. {run.stderr}")
    return run.stdout


class Page(HTMLParser):
    """Rebuild a small, passive subset of rendered Markdown. No implicit image reads."""
    allowed = set('p h1 h2 h3 h4 h5 h6 strong em b i del code pre ul ol li blockquote '
                  'table thead tbody th td tr a span sub sup kbd'.split())

    def __init__(self, images):
        super().__init__()
        self.images = images
        self.links = set()
        self.parts = []
        self.notes = set()

    def handle_data(self, data):
        self.parts.append(escape(data))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'img':
            src = attrs.get('src')
            if src in self.images:
                self.parts.append(f'<img src="{self.images[src]}" alt="{escape(attrs.get("alt") or "")}">')
            else:
                self.notes.add(f'Image needs a local mapping: {src}')
                self.parts.append('<em>Image unavailable in this preview</em>')
        elif tag in ('hr', 'br'):
            self.parts.append(f'<{tag}>')
        elif tag in self.allowed:
            extra = ''
            if tag == 'a':
                url = attrs.get('href') or ''
                if urlsplit(url).scheme in ('https', 'http') and urlsplit(url).hostname:
                    self.links.add(url)
                    extra = f' href="{escape(url)}" target="_blank" rel="noopener noreferrer"'
                else:
                    self.notes.add('Relative and non-web links are displayed as text.')
            if tag == 'span' and re.fullmatch(r'color:\s*#d6a100;?', attrs.get('style') or '', re.I):
                extra = ' class="disclaimer"'
            self.parts.append(f'<{tag}{extra}>')
        else:
            self.notes.add(f'Unsupported markup omitted: {tag}')

    def handle_endtag(self, tag):
        if tag in self.allowed:
            self.parts.append(f'</{tag}>')


def gallery(base, spec):
    fields(spec, ['folder', 'scope', 'items'], ['instructions'])
    require(spec['scope'] in ('replace', 'partial', 'new'), 'Expected replace, partial or new gallery')
    folder = (base / text(spec['folder'])).resolve(strict=True)
    items = spec['items']
    require(isinstance(items, list) and items, "Empty gallery. Omit it when there are no uploads.")
    files = sorted(folder.iterdir(), key=lambda p: p.name)
    require(len(files) == len(items), 'Gallery contents differ from the upload list')
    featured = 0
    for i, (file, item) in enumerate(zip(files, items), 1):
        fields(item, ['file', 'title', 'description'], ['featured'])
        require(file.name == item['file'] and file.name.startswith(f'{i:02d}-') and file.is_file()
                and not file.is_symlink() and file.suffix.lower() in ('.png', '.jpg', '.jpeg', '.gif'),
                f'Unexpected file or order at {i:02d}: {file.name}')
        require(len(text(item['title'])) <= 128 and len(text(item['description'])) <= 256,
                f'Caption too long for {file.name}')
        require(type(item.get('featured', False)) is bool, 'Expected true or false for featured')
        featured += item.get('featured', False)
        item['src'] = image(file)
    require(featured <= 1, 'Only one image can be featured')
    if 'instructions' in spec:
        text(spec['instructions'])
    spec['folder'] = str(folder)
    return folder


def release(base, spec):
    fields(spec, ['path', 'sha256'])
    jar = (base / text(spec['path'])).resolve(strict=True)
    require(jar.parent.parts[-2:] == ('build', 'libs') and jar.name.endswith('.jar')
            and not re.search(r'-(dev|api|sources|javadoc)\.jar$', jar.name, re.I),
            'Expected the normal player JAR under build/libs')
    with jar.open('rb') as stream:
        checksum = hashlib.file_digest(stream, 'sha256').hexdigest()
    require(checksum == text(spec['sha256']).lower(), 'JAR checksum differs from the handoff')
    return dict(path=str(jar), name=jar.name, size=jar.stat().st_size, sha256=checksum)


def build(source, output):
    source = source.resolve(strict=True)
    base = source.parent
    require(output.suffix.lower() == '.html' and not output.is_symlink(), 'Use a local .html output')
    output = output.resolve()
    data = json.loads(source.read_text(encoding='utf-8-sig'))
    fields(data, ['title', 'version', 'stage'],
           ['summary', 'page', 'images', 'guides', 'gallery', 'icon', 'listing', 'changelog',
            'settings', 'artifact', 'fileNote', 'checks'])
    require(data['stage'] in ('review', 'handoff', 'demo'), 'Unknown preview stage')
    for key in ('title', 'version', 'summary', 'changelog', 'fileNote'):
        if key in data:
            text(data[key])
    for key in ('listing', 'settings'):
        values = data.get(key, {})
        require(isinstance(values, dict), f'Expected fields for {key}')
        for label, value in values.items():
            text(label)
            text(value)
    require(isinstance(data.get('checks', []), list), 'Expected a review checklist')
    for check in data.get('checks', []):
        text(check)
    if 'icon' in data:
        data['icon'] = image(base / text(data['icon']))
    if 'gallery' in data:
        folder = gallery(base, data['gallery'])
        require(not output.is_relative_to(folder), 'Keep previews outside the gallery')
    if 'artifact' in data:
        require(data['stage'] == 'handoff', 'Only the final handoff may identify a verified JAR')
        require('fileNote' not in data, 'Use artifact or fileNote, never both')
        data['artifact'] = release(base, data['artifact'])
    elif data['stage'] == 'handoff':
        text(data.get('fileNote'))
    mappings = data.pop('images', {})
    require(isinstance(mappings, dict) and (not mappings or 'page' in data), 'Invalid image mappings')
    guides = data.pop('guides', {})
    require(isinstance(guides, dict) and (not guides or 'page' in data), 'Invalid guide mappings')
    if 'page' in data:
        data['page'] = text((base / text(data['page'])).read_bytes().decode('utf-8-sig'))
        page = Page({text(url): image(base / text(file)) for url, file in mappings.items()})
        page.feed(markdown(data['page']))
        page.close()
        data['rendered'] = ''.join(page.parts)
        if guides:
            data['guides'] = {}
            for url, file in guides.items():
                require(url in page.links, 'Guide URL must match a web link on the mod page')
                path = base / text(file)
                require(path.suffix.lower() == '.md', 'Expected a local Markdown guide')
                guide = Page(page.images)
                guide.feed(markdown(text(path.read_text(encoding='utf-8-sig'))))
                guide.close()
                data['guides'][url] = ''.join(guide.parts)
                page.notes.update(guide.notes)
        data['notes'] = sorted(page.notes)
        for note in data['notes']:
            print(note, file=sys.stderr)
    template = (HERE / 'preview.html').read_text(encoding='utf-8')
    payload = json.dumps(data, ensure_ascii=True).replace('<', r'\u003c')
    script = template.split('<script>')[1].split('</script>')[0].encode()
    script_hash = base64.b64encode(hashlib.sha256(script).digest()).decode()
    template = template.replace('SCRIPT_HASH', script_hash)
    output.parent.mkdir(parents=True, exist_ok=True)
    # Each revision gets its own snapshot. Never overwrite a source or another release.
    with output.open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(template.replace('/*RELEASE_DATA*/', payload))
    print(output)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('spec', type=Path)
    cli.add_argument('output', type=Path)
    args = cli.parse_args()
    try:
        build(args.spec, args.output)
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        cli.error(str(exc))
