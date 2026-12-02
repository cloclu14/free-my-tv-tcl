#!/usr/bin/env python3
"""Folds the built web app into one HTML file, for hosting where a folder of files cannot go.

The TV's browser opens one address. Everything the page needs - the stylesheet, the scripts, the font, the
symbols - goes inside it, so that one file is the whole app and any static host can serve it.

    python3 tools/bundle.py out/webos build/free-my-tv.html
"""
import base64
import os
import re
import sys

SRC = sys.argv[1] if len(sys.argv) > 1 else 'out/webos'
DST = sys.argv[2] if len(sys.argv) > 2 else 'build/free-my-tv.html'

SCRIPTS = ['config.js', 'coins.js', 'i18n.js', 'strings.js', 'tv.js', 'zones.js', 'data.js', 'home.js']


def data_uri(path, mime):
    with open(path, 'rb') as f:
        return 'data:%s;base64,%s' % (mime, base64.b64encode(f.read()).decode('ascii'))


def main():
    with open(os.path.join(SRC, 'index.html'), encoding='utf-8') as f:
        html = f.read()

    # The stylesheet, with the font inside it.
    with open(os.path.join(SRC, 'home.css'), encoding='utf-8') as f:
        css = f.read()
    font = data_uri(os.path.join(SRC, 'fonts', 'Inter-Regular.woff2'), 'font/woff2')
    css = re.sub(r"url\('fonts/[^']+'\)", "url('%s')" % font, css)
    css = re.sub(r"url\('fonts/[^']*\.ttf'\)", "url('%s')" % font, css)

    # The scripts, in the order the page loads them.
    scripts = []
    for name in SCRIPTS:
        with open(os.path.join(SRC, name), encoding='utf-8') as f:
            scripts.append('<script>\n%s\n</script>' % f.read().rstrip())

    # The symbols the page draws with a mask: their names become data URIs.
    symbols = {}
    sym_dir = os.path.join(SRC, 'symbols')
    for name in sorted(os.listdir(sym_dir)):
        if name.endswith('.png'):
            symbols[name[:-4]] = data_uri(os.path.join(sym_dir, name), 'image/png')

    html = html.replace('<link rel="stylesheet" href="home.css">', '<style>\n%s\n</style>' % css.rstrip())

    # The scripts, each in its own tag, in place of the ones the page links.
    html = re.sub(r'<script src="[^"]+"></script>', '', html)
    html = html.replace('</body>', '\n'.join(scripts) + '\n</body>')

    # The symbols: the page asks for them by name.
    html = html.replace("'url(symbols/' + name + '.png)'", "__symbolUrl(name)")
    helper = ('<script>window.__symbolUrl = function (name) { return %s; };</script>'
              % repr(symbols))
    html = html.replace('<script>', helper + '\n<script>', 1)

    os.makedirs(os.path.dirname(DST) or '.', exist_ok=True)
    with open(DST, 'w', encoding='utf-8', newline='\n') as f:
        f.write(html)
    print('Wrote %s (%.1f MB, %d symbols inside).' % (DST, os.path.getsize(DST) / 1048576.0, len(symbols)))


if __name__ == '__main__':
    main()
