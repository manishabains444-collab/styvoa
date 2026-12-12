from pathlib import Path
import sys

root = Path(sys.argv[1])
css = Path(__file__).with_name('cards.css').read_text()
for name in ('index','shop','product'):
    path = root / (name+'.html')
    html = path.read_text()
    if 'id="sty-cards41"' in html:
        continue
    if name == 'shop':
        html = html.replace('Showing saved catalog. Updating prices and stock…','')
        html = html.replace('Checking live stock…','')
        html = html.replace('/sty-stock-v39.js','/sty-stock-v41.js')
    marker = '<style id="sty-layer-order">'
    if html.count(marker)!=1:
        raise ValueError('Expected Styvoa layout on '+name)
    path.write_text(html.replace(marker,'<style id="sty-cards41">'+css+'</style>'+marker))
js=(root/'sty-stock-v39.js').read_text()
js=js.replace("Showing saved catalog. Open a product to check current price and stock.","Open a product to see its current price.")
js=js.replace("const typed = search.value;", """const typed = search.value;
    const heading = instantShop.querySelector('h1')?.textContent;
    const category = new URLSearchParams(location.search).get('department');""")
js=js.replace('if (typed) draw();',"""if (typed) draw();
    if (category && heading && typed.toLowerCase() === category.toLowerCase()) {
      const title = app.querySelector('h1');
      title.textContent = heading;
      next.addEventListener('input',()=>{title.textContent='Explore our products'}, {once:true});
    }""")
(root/'sty-stock-v41.js').write_text(js)
