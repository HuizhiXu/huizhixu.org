"""Validate generated multilingual search URLs and fingerprinted local assets."""
import json
import argparse
import csv
import io
import subprocess
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse, urljoin


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.index = None
        self.styles = []
        self.years = []
        self.entries = []
        self.scripts = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get('id') == 'site-search':
            self.index = attrs['data-index-url']
        if tag == 'link' and attrs.get('rel') == 'stylesheet':
            self.styles.append(attrs['href'])
        if tag == 'time' and attrs.get('class') == 'posts-date':
            self.years.append(attrs['datetime'][:4])
        if tag == 'a' and attrs.get('class') == 'posts-title':
            self.entries.append(attrs['href'])
        if tag == 'script' and 'search-bundle' in attrs.get('src', ''):
            self.scripts.append(attrs['src'])


def check_manifest(root, manifest):
    state = json.loads(Path(manifest).read_text())
    if not state.get('complete'):
        raise ValueError('Export did not complete')
    output = subprocess.check_output(['hugo', 'list', 'published'], text=True)
    pages = {row['path']: row['permalink'] for row in csv.DictReader(io.StringIO(output))}
    for entry in state['pages']:
        if entry['path'] not in pages:
            raise ValueError(f"导出文章未进入发布列表，请检查 draft、未来日期和 expiryDate: {entry['path']}")
        path = Path(root) / unquote(urlparse(pages[entry['path']]).path.lstrip('/'))
        if not ((path / 'index.html').is_file() or path.is_file()):
            raise ValueError(f"导出文章缺少构建产物: {path}")


def check(root):
    root = Path(root)
    for language in ('', 'en', 'de'):
        page = Page()
        page.feed((root / language / 'index.html').read_text())
        assert page.index, f'Missing search URL: {language}'
        base_url = f'/{language}/' if language else '/'
        def local(url):
            return root / unquote(urlparse(urljoin(base_url, url)).path.lstrip('/'))
        index = local(page.index)
        data = json.loads(index.read_text())
        assert isinstance(data, list), index
        for item in data:
            assert all(key in item for key in ('title', 'contents', 'summary', 'permalink')), item
            path = root / unquote(urlparse(item['permalink']).path.lstrip('/'))
            assert (path / 'index.html').exists() or path.is_file(), path
        assert any('/custom.' in url for url in page.styles), 'Custom CSS needs a fingerprint'
        assert page.scripts, 'Missing search bundle'
        expected = {
            local(item['permalink']) for item in data
            if urlparse(item['permalink']).path.startswith((base_url + 'know_how/', base_url + 'life/'))
        }
        assert len(page.entries) == len(expected) == len(page.years), 'Missing or repeated archive entries'
        assert {local(url) for url in page.entries} == expected, 'Unexpected homepage links'
        assert page.years == sorted(page.years, reverse=True), 'Homepage years out of order'
        print(f'{language or "chs"}: search {len(data)} pages, archive {len(page.entries)} posts; OK')
    for path in root.rglob('*.html'):
        page = Page()
        page.feed(path.read_text())
        if page.index:
            url = urljoin('/' + str(path.relative_to(root)), page.index)
            target = root / unquote(urlparse(url).path.lstrip('/'))
            assert target.is_file(), (path, page.index)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('root', nargs='?', default='public')
    parser.add_argument('--manifest', type=Path)
    args = parser.parse_args()
    check(args.root)
    if args.manifest:
        check_manifest(args.root, args.manifest)
