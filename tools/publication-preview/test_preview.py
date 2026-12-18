"""Synthetic publication inputs only. No browser or network needed."""
import base64
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import build as preview

PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk'
                       '+A8AAQUBAScY42YAAAAASUVORK5CYII=')


class Preview(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.spec = self.root / 'review.json'
        self.output = self.root / 'preview.html'
        self.data = dict(stage='review', title='Sample', version='1.0.0')

    def render(self):
        self.spec.write_text(json.dumps(self.data), encoding='utf-8')
        preview.build(self.spec, self.output)
        html = self.output.read_text(encoding='utf-8')
        script = html.split('<script>')[1].split('</script>')[0]
        digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
        self.assertIn("script-src 'sha256-" + digest + "'", html)
        return json.loads(html.split('type="application/json">')[1].split('</script>')[0])

    def test_minimal_review_and_no_overwrite(self):
        self.assertEqual(self.data, self.render())
        with self.assertRaises(FileExistsError):
            self.render()

    def test_no_embedded_scripts_or_implicit_reads(self):
        raw = '## Café\r\n\r\n<script>danger()</script>\r\n'
        (self.root / 'page.md').write_bytes(raw.encode())
        self.data.update(page='page.md', summary='</script><script>danger()</script>')
        html = '<img src="private.png" onerror="danger()"><a href="javascript:danger()">Click</a>'
        with patch.object(preview, 'markdown', return_value=html):
            data = self.render()
        self.assertEqual(raw, data['page'])
        self.assertNotIn('danger()', data['rendered'])
        self.assertNotIn('</script><script>danger()', self.output.read_text(encoding='utf-8'))
        self.assertTrue(data['notes'])

    def test_render_and_map_image(self):
        (self.root / 'image.png').write_bytes(PNG)
        source = '## Café\n\n**Health** and ' + chr(96) + '/hud' + chr(96) + '\n\n![HUD](https://example.org/a.png)'
        (self.root / 'page.md').write_text(source, encoding='utf-8')
        self.data.update(page='page.md', images={'https://example.org/a.png':'image.png'})
        data = self.render()
        self.assertIn('<h2>Café</h2>', data['rendered'])
        self.assertIn('<strong>Health</strong>', data['rendered'])
        self.assertIn('<code>/hud</code>', data['rendered'])
        self.assertIn('data:image/png;base64,', data['rendered'])
        self.assertFalse(data['notes'])

    def test_gallery(self):
        folder = self.root / 'gallery'
        folder.mkdir()
        items = [dict(file=f'0{i}-shot.png', title=f'Shot {i}', description='HUD') for i in (1,2)]
        for item in items:
            (folder / item['file']).write_bytes(PNG)
        self.data['gallery'] = dict(scope='replace', folder='gallery', items=items)
        items.reverse()
        with self.assertRaisesRegex(ValueError, 'order'):
            self.render()
        items.reverse()
        for item in items:
            item['featured'] = True
        with self.assertRaisesRegex(ValueError, 'featured'):
            self.render()
        items[1]['featured'] = False
        items[1]['description'] = 'x'*257
        with self.assertRaisesRegex(ValueError, 'Caption'):
            self.render()
        items[1]['description'] = 'HUD'
        extra = folder / 'captions.txt'
        extra.write_text('private')
        with self.assertRaisesRegex(ValueError, 'contents'):
            self.render()
        extra.unlink()
        self.output = folder / 'preview.html'
        with self.assertRaisesRegex(ValueError, 'outside'):
            self.render()
        self.output = self.root / 'ready.html'
        self.assertEqual(2, len(self.render()['gallery']['items']))

    def test_handoff(self):
        jar = self.root / 'build/libs/mod.jar'
        jar.parent.mkdir(parents=True)
        jar.write_bytes(b'fixture only')
        self.data['artifact'] = dict(path='build/libs/mod.jar', sha256='0'*64)
        with self.assertRaisesRegex(ValueError, 'handoff'):
            self.render()
        self.data['stage'] = 'handoff'
        with self.assertRaisesRegex(ValueError, 'checksum'):
            self.render()
        self.data['artifact']['sha256'] = hashlib.sha256(jar.read_bytes()).hexdigest()
        self.assertEqual(jar.stat().st_size, self.render()['artifact']['size'])
        self.assertNotIn('fixture only', self.output.read_text(encoding='utf-8'))

    def test_owner_managed(self):
        self.data['stage'] = 'handoff'
        with self.assertRaises(ValueError):
            self.render()
        self.data['fileNote'] = 'Owner prepares the file.'
        self.assertNotIn('artifact', self.render())
