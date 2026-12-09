"""VinS Realized · Report dei giri e degli aggiornamenti come pagina HTML (v1.99.1, 08/12/2026). Pagina 9903 /report-giri[/<file>].
Tabelle filtrabili e ordinabili, testo scuro su sfondo chiaro."""
import os, re, glob, html
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'studi', 'report-giri')
CSS = """<style>body{font:14px -apple-system,sans-serif;color:#1f2937;background:#fff;margin:18px}table{border-collapse:collapse;margin:8px 0;font-size:13px}
th,td{border:1px solid #d1d5db;padding:3px 7px;text-align:left}th{background:#f3f4f6;cursor:pointer;position:sticky;top:0}tr:nth-child(even) td{background:#fafafa}
h1{font-size:20px}h2{font-size:16px;margin-top:22px}input{padding:4px;width:260px}a{color:#1d4ed8}</style>"""
JS = """<script>document.querySelectorAll('table').forEach(t=>{t.querySelectorAll('th').forEach((h,i)=>h.onclick=()=>{const b=t.tBodies[0],r=[...b.rows],d=h.dataset.d=h.dataset.d=='1'?'-1':'1';
r.sort((x,y)=>{const a=x.cells[i].innerText,c=y.cells[i].innerText,n=parseFloat(a)-parseFloat(c);return (isNaN(n)?a.localeCompare(c):n)*d});r.forEach(x=>b.appendChild(x))})});
function f(q){q=q.toLowerCase();document.querySelectorAll('tbody tr').forEach(r=>r.style.display=r.innerText.toLowerCase().includes(q)?'':'none');
document.querySelectorAll('h3').forEach(h=>{let s=h.nextElementSibling,v=h.innerText.toLowerCase().includes(q);h.style.display=v?'':'none';if(s&&s.tagName=='UL')s.style.display=v?'':'none'})}</script>"""


def inl(s):
    s = html.escape(s)
    s = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', s)
    return re.sub(r'`(.+?)`', r'<code>\1</code>', s)


def md(t):
    out, tab, lst = [], None, False
    for l in t.splitlines() + ['']:
        if l.startswith('|'):
            c = [x.strip() for x in l.strip().strip('|').split('|')]
            if all(re.fullmatch(r':?-+:?', x) for x in c): continue
            if tab is None: tab = ['<table><thead><tr>' + ''.join(f'<th>{inl(x)}</th>' for x in c) + '</tr></thead><tbody>']
            else: tab.append('<tr>' + ''.join(f'<td>{inl(x)}</td>' for x in c) + '</tr>')
            continue
        if tab is not None: out.append(''.join(tab) + '</tbody></table>'); tab = None
        if l.startswith('- '):
            if not lst: out.append('<ul>'); lst = True
            out.append(f'<li>{inl(l[2:])}</li>'); continue
        if lst: out.append('</ul>'); lst = False
        m = re.match(r'(#+) (.*)', l)
        if m: out.append(f'<h{len(m.group(1))}>{inl(m.group(2))}</h{len(m.group(1))}>')
        elif l.strip(): out.append(f'<p>{inl(l)}</p>')
    return '\n'.join(out)


def pagina(nome=None):
    fs = sorted(glob.glob(os.path.join(DIR, '*.md')), key=os.path.getmtime, reverse=True)
    if not nome:
        li = ''.join(f'<li><a href="/report-giri/{html.escape(os.path.basename(f))}">{html.escape(os.path.basename(f)[:-3])}</a></li>' for f in fs[:200])
        return f'<!doctype html><meta charset=utf-8><title>Report dei giri</title>{CSS}<h1>📑 Report dei giri e degli aggiornamenti</h1><ul>{li}</ul>'
    f = os.path.join(DIR, os.path.basename(nome))
    if not os.path.exists(f): return None
    return (f'<!doctype html><meta charset=utf-8><title>{html.escape(nome)}</title>{CSS}<p><a href="/report-giri">← tutti i report</a> · '
            f'<input placeholder="filtra (Comune, provincia, esito…)" oninput="f(this.value)"></p>' + md(open(f).read()) + JS)
