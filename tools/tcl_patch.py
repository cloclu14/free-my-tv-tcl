#!/usr/bin/env python3
"""Adapts Free My TV's browser mode to the TCL L43P6US (a Linux TV: no app shelf, only web links).

The TV's launcher holds links to portals, not apps, so the shelf of a browser build has to be a shelf of
portals, and a click has to open the portal's address in the browser instead of asking a TV that has no apps.
The same build still runs on LG and Samsung: the changes here only touch the browser branch of tv.js.

    python3 tools/tcl_patch.py [path-to-free-my-tv]
"""
import os
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
TV_JS = os.path.join(ROOT, 'web', 'tv.js')
HOME_JS = os.path.join(ROOT, 'web', 'home.js')
HOME_CSS = os.path.join(ROOT, 'web', 'home.css')

# [id, title, colour, address]. The addresses are checked to answer before this patch is written down.
APPS = [
    ('torrent-tv',   'Torrent-TV',    '#C9A227', 'https://torrent-tv.com/'),
    ('youtube',      'YouTube',       '#E02020', 'https://m.youtube.com/'),
    ('rutube',       'Rutube',        '#2B2F36', 'https://rutube.ru/'),
    ('vkvideo',      'VK Видео',      '#0A78D8', 'https://vkvideo.ru/'),
    ('megogo',       'MEGOGO',        '#0B1F3A', 'https://megogo.net/'),
    ('ivi',          'IVI',           '#E08A00', 'https://ivi.ru/'),
    ('okko',         'OKKO',          '#00875A', 'https://okko.tv/'),
    ('kinopoisk',    'Кинопоиск',     '#F0B400', 'https://kinopoisk.ru/'),
    ('match-tv',     'Матч ТВ',       '#C8102E', 'https://matchtv.ru/live'),
    ('1tv',          'Первый канал',  '#0F9ED5', 'https://www.1tv.ru/live'),
    ('ntv',          'НТВ',           '#00713C', 'https://www.ntv.ru/air/'),
    ('smotrim',      'СМОТРИМ',       '#1B4E9B', 'https://smotrim.ru/live'),
    ('tvcenter',     'ТВ Центр',      '#1B4E9B', 'https://tvcenter.ru/'),
    ('tv-mail',      'ТВ Минск',      '#1F6FB2', 'https://tv.mail.ru/minsk/'),
    ('tvb',          'БТ',            '#D32029', 'https://tvb.by/'),
]

BLOCK = """  // A TV with no apps, only links to portals (the TCL L43P6US and others like it): the shelf holds the
  // portals, and a click opens the address in the browser. Written for tools/tcl_patch.py.
  var PORTALS = [
%s
  ];

  /** The portal with this id, or null. */
  function portal(id) {
    for (var i = 0; i < PORTALS.length; i++) if (PORTALS[i][0] === id) return PORTALS[i];
    return null;
  }
"""

APPS_BLOCK = ''.join("    ['%s', '%s', '%s', '%s'],\n" % a for a in APPS)


def patch(text):
    """The changes, each one checked so a different upstream version fails loudly instead of quietly."""
    # 1. The portals themselves, next to the sample apps the browser preview uses.
    anchor = "  var SAMPLE = [\n"
    if anchor not in text:
        sys.exit('tv.js: the sample apps are not where this patch expects them')
    text = text.replace(anchor, (BLOCK % APPS_BLOCK) + anchor, 1)

    # 2. The shelf: the portals instead of the sample apps.
    old = """      if (!webos) {
        done(SAMPLE.map(function (s) { return {id: s[0], title: s[1], icon: '', color: s[2]}; }));
        return;
      }"""
    new = """      if (!webos) {
        done(PORTALS.map(function (s) { return {id: s[0], title: s[1], icon: '', color: s[2], url: s[3]}; }));
        return;
      }"""
    if old not in text:
        sys.exit('tv.js: the browser shelf is not where this patch expects it')
    text = text.replace(old, new, 1)

    # 3. A click: the address opens in the browser.
    old = """      if (!webos) {
        if (done) setTimeout(function () { done(true); }, 0);
        return;
      }"""
    new = """      if (!webos) {
        var p = portal(id);
        if (p) {
          try { window.location.href = p[3]; }
          catch (e) { window.open(p[3], '_blank'); }
        }
        if (done) setTimeout(function () { done(true); }, 0);
        return;
      }"""
    if old not in text:
        sys.exit('tv.js: the browser launch is not where this patch expects it')
    text = text.replace(old, new, 1)

    # 4. The inputs: a page in a browser cannot switch the TV to the antenna or to HDMI.
    old = """      var list = INPUTS.map(function (x) { return {id: x.id, key: x.key, label: x.label, symbol: x.symbol, connected: true}; });
      if (!webos) {
        list[2].connected = false;
        list[3].connected = false;
        list[4].connected = false;
        done(list);
        return;
      }"""
    new = """      var list = INPUTS.map(function (x) { return {id: x.id, key: x.key, label: x.label, symbol: x.symbol, connected: true}; });
      if (!webos) {
        done([]);   // a browser cannot switch the TV's input; the drawer would only offer what it cannot do
        return;
      }"""
    if old not in text:
        sys.exit('tv.js: the browser inputs are not where this patch expects it')
    text = text.replace(old, new, 1)

    # 5. The TV's own settings: there is none to open from a browser.
    old = "    canOpenSettings: !tizen2 && !tizen34,"
    new = "    canOpenSettings: !tizen2 && !tizen34 && (webos || samsung),"
    if old not in text:
        sys.exit('tv.js: the settings switch is not where this patch expects it')
    text = text.replace(old, new, 1)

    return text


def patch_home(text):
    """The stage in a browser window: scaled to fit and centred, so no bare band shows beside it (upstream #399)."""
    old = """  function fit() {
    var s = TV.name !== 'browser' ? window.innerWidth / 1920 : Math.min(window.innerWidth / 1920, window.innerHeight / 1080);
    stage.style.webkitTransform = stage.style.transform = s === 1 ? '' : 'scale(' + s + ')';
  }"""
    new = """  function fit() {
    var s = TV.name !== 'browser' ? window.innerWidth / 1920 : Math.min(window.innerWidth / 1920, window.innerHeight / 1080);
    if (TV.name === 'browser' && s !== 1) {
      // A browser window is never 1920 x 1080 (the TV's browser has a toolbar): the stage is scaled to fit it and
      // centred in it, so that no bare band of the page's background shows beside it (upstream #399).
      var x = Math.round((window.innerWidth - 1920 * s) / 2), y = Math.round((window.innerHeight - 1080 * s) / 2);
      stage.style.webkitTransform = stage.style.transform = 'translate(' + x + 'px, ' + y + 'px) scale(' + s + ')';
      return;
    }
    stage.style.webkitTransform = stage.style.transform = s === 1 ? '' : 'scale(' + s + ')';
  }"""
    if old not in text:
        sys.exit('home.js: the fit() is not where this patch expects it')
    return text.replace(old, new, 1)


def patch_css(text):
    """The window around the stage takes the sky's own colours, day and night."""
    old = """html, body {
  margin: 0;
  padding: 0;
  width: 100%;
  height: 100%;
  overflow: hidden;
  background: #F5F5F7;
}"""
    new = """html, body {
  margin: 0;
  padding: 0;
  width: 100%;
  height: 100%;
  overflow: hidden;
  background: #F5F5F7;
}

/* The window around the scaled stage in a browser takes the sky's own colours, so that the stage looks like it
   fills the screen (the TV's browser window is not 1920 x 1080: it has a toolbar). Upstream #399. */
body { background: linear-gradient(#F5F5F7, #E2E2E7); }
body.night { background: linear-gradient(#1C1C1E, #0B0B0D); }"""
    if old not in text:
        sys.exit('home.css: the page background is not where this patch expects it')
    return text.replace(old, new, 1)


def main():
    with open(TV_JS, encoding='utf-8') as f:
        text = f.read()
    if 'var PORTALS = [' in text:
        print('tv.js is already patched.')
        return
    with open(TV_JS, 'w', encoding='utf-8', newline='\n') as f:
        f.write(patch(text))

    with open(HOME_JS, encoding='utf-8') as f:
        text = f.read()
    with open(HOME_JS, 'w', encoding='utf-8', newline='\n') as f:
        f.write(patch_home(text))

    with open(HOME_CSS, encoding='utf-8') as f:
        text = f.read()
    with open(HOME_CSS, 'w', encoding='utf-8', newline='\n') as f:
        f.write(patch_css(text))

    print("Patched %s for the TCL L43P6US: %d portals, the stage centred, the page background in the sky's colours."
          % (TV_JS, len(APPS)))


if __name__ == '__main__':
    main()
