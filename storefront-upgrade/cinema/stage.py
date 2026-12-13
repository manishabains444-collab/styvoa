"""Change the V43 home page only. Keep original room comparison, tour and forms."""
from pathlib import Path
import shutil
import sys

src = Path(__file__).parent
root = Path(sys.argv[1])
page = root / 'index.html'
html = page.read_text()
start = html.index('<section class="studio-hero"')
view = html.index('<div class="studio-view">', start)
panel = html.index('<div class="studio-design-panel">', view)
end = html.index('</section>', panel)
hero = (src / 'hero.html').read_text()
html = (html[:start] + hero + '<section class="studio-hero" id="styvoa-classy-hero" aria-label="Compare room views" hidden>'
        + html[view:panel].replace('fetchpriority="high"', 'loading="lazy"') + html[end:])
html = html.replace('<link rel="preload" as="image" href="/images/styvoa-white-sky-room.webp" fetchpriority="high">', '')
html = html.replace('<head>', '<head><meta name="sty-cinema" content="44">', 1)
html = html.replace('<meta charset="utf-8">', '<meta charset="utf-8"><style>' + (src / 'hero.css').read_text() + '</style>', 1)
html = html.replace('</body>', '<script defer src="/room-hero-v44.js"></script></body>', 1)
for key in ['room-film','tour-open','studio-model','sty-source-whatsapp','design-request','room-title']:
    if html.count('id="'+key+'"') != 1:
        raise ValueError('Missing or duplicate ' + key)
for mode in ['mobile','wide']:
    for ext in ['webp','mp4']:
        shutil.copy(src / f'room-{mode}-v44.{ext}', root)
shutil.copy(src / 'hero.js', root / 'room-hero-v44.js')
page.write_text(html)
