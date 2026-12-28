"""Shared rendering helpers for v4.24 benchmark sections."""
from pathlib import Path
import html, json, statistics
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'content/benchmarks/data'
PALETTE=['#a3fb68','#eabb63','#e69586','#c9e58f','#dba5ca','#f0d58a']
INK='#e9eddf'; MUTED='#a5afa1'; BG='#181c18'; GRID='#343d32'; LINE='#65735c'
esc=lambda x:html.escape(str(x))

def fmt(x,nd=1):
    if x is None: return '—'
    if isinstance(x,str): return x
    return f'{x:,.{nd}f}'

def secs(ms):
    if ms is None: return '—'
    return f'{ms/1000:,.3f}'

def mib_from_kib(x):
    return None if x is None else x/1024.0

def mib_from_bytes(x):
    return None if x is None else x/1048576.0

def pct(x):
    return '—' if x is None else f'{x:+.1f}%'

def table(caption,headers,rows,first_header=True):
    th=''.join('<th scope="col">'+esc(h)+'</th>' for h in headers)
    body=''.join('<tr>'+''.join(('<th scope="row">' if i==0 else '<td>')+str(c)+('</th>' if i==0 else '</td>') for i,c in enumerate(r))+'</tr>' for r in rows)
    return f'<div class="table-scroll" tabindex="0" role="region" aria-label="{esc(caption)}"><table><caption>{esc(caption)}</caption><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>'

def section(id,kicker,title,body):
    return f'<section class="report" id="{id}"><p class="eyebrow">{esc(kicker)}</p><h2>{title}</h2>{body}</section>'

def inject_page(slug, html_text, prefix='v424-special'):
    p=ROOT/f'content/benchmarks/{slug}/index.html'; s=p.read_text()
    a=s.find(f'<!-- {prefix}-start -->'); b=s.find(f'<!-- {prefix}-end -->')
    if a!=-1 and b!=-1: s=s[:a]+s[b+len(f'<!-- {prefix}-end -->'):]
    wrapped=f'<!-- {prefix}-start -->{html_text}<!-- {prefix}-end -->'
    for marker in ('<!-- v423-special-start -->','<!-- v422-special-start -->'):
        if marker in s:
            s=s.replace(marker,wrapped+marker,1); break
    else:
        if '</main>' in s: s=s.replace('</main>',wrapped+'</main>',1)
        else: s+=wrapped
    p.write_text(s)

def save_chart(slug,name,draw,width=10.5,height=4.6):
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'figure.facecolor':BG,'axes.facecolor':BG,'axes.edgecolor':LINE,'axes.labelcolor':INK,
        'xtick.color':MUTED,'ytick.color':MUTED,'text.color':INK,'grid.color':GRID,'font.family':'DejaVu Sans',
        'font.size':11,'svg.fonttype':'none'})
    fig,ax=plt.subplots(figsize=(width,height))
    fig.subplots_adjust(left=.14,right=.97,top=.80,bottom=.22)
    draw(fig,ax)
    ax.spines[['top','right']].set_visible(False)
    fig.canvas.draw()
    r=fig.canvas.get_renderer(); fw,fh=fig.canvas.get_width_height()
    leg=ax.get_legend()
    if leg is not None:
        lb=leg.get_window_extent(r); ab=ax.get_window_extent(r)
        if lb.overlaps(ab): raise RuntimeError(f'legend overlaps plot axes in {slug}/{name}: {lb} vs {ab}')
        if lb.x0 < -1 or lb.x1 > fw+1 or lb.y1 > fh+1 or lb.y0 < -1:
            raise RuntimeError(f'legend outside figure in {slug}/{name}: {lb} figure {fw}x{fh}')
    for item in list(ax.texts)+list(ax.get_xticklabels())+list(ax.get_yticklabels())+[ax.xaxis.label,ax.yaxis.label]+(list(leg.get_texts()) if leg is not None else []):
        if not item.get_visible() or not item.get_text(): continue
        bb=item.get_window_extent(r)
        if bb.x1 < 0 or bb.x0 > fw or bb.y1 < 0 or bb.y0 > fh: continue
        if bb.x0 < -2 or bb.x1 > fw+2 or bb.y0 < -2 or bb.y1 > fh+2:
            raise RuntimeError(f'text clipped outside figure in {slug}/{name}: {item.get_text()!r} {bb} figure {fw}x{fh}')
        if leg is not None and item not in leg.get_texts() and bb.overlaps(leg.get_window_extent(r)):
            raise RuntimeError(f'text overlaps legend in {slug}/{name}: {item.get_text()!r}')
    assets=ROOT/f'public/benchmarks/{slug}/assets'; assets.mkdir(parents=True,exist_ok=True)
    for ext in ('svg','png'): fig.savefig(assets/f'{name}.{ext}',dpi=170)
    plt.close(fig)
    return f'public/benchmarks/{slug}/assets/{name}.svg'

def figure(slug,name,title,caption,alt):
    return f'<figure tabindex="0" role="region" aria-label="{esc(title)} chart"><div class="plot-scroll chart-scroll" role="region" tabindex="0" aria-label="{esc(title)} chart scroll"><img src="@path(\'public/benchmarks/{slug}/assets/{name}.svg\')" alt="{esc(alt)}"></div><figcaption>{esc(caption)} <a href="@path(\'public/benchmarks/{slug}/assets/{name}.svg\')">SVG</a> / <a href="@path(\'public/benchmarks/{slug}/assets/{name}.png\')">PNG</a></figcaption></figure>'
