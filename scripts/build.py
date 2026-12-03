import re, html, json, os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

def inline(s):
    parts = re.split(r'(`[^`]*`)', s)
    out = []
    for p in parts:
        if p.startswith('`') and p.endswith('`') and len(p) > 1:
            out.append('<code>%s</code>' % html.escape(p[1:-1]))
            continue
        p = html.escape(p, quote=False)
        p = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', p)
        p = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', p)
        out.append(p)
    return ''.join(out)

cfg = json.loads((ROOT / 'site.json').read_text(encoding='utf-8'))
lines = (ROOT / 'content' / 'manual.md').read_text(encoding='utf-8').split('\n')
body, toc = [], []
i = ch = shots = 0
open_sec = False

def close_sec():
    global open_sec
    if open_sec:
        body.append('</section>')
        open_sec = False

while i < len(lines):
    l = lines[i]
    if l.startswith('# '):
        close_sec()
        ch += 1
        title = l[2:]
        body.append('<h2 class="chapter" id="ch%d">%s</h2>' % (ch, html.escape(title)))
        toc.append({'id': 'ch%d' % ch, 'title': title, 'secs': []})
    elif l.startswith('## '):
        close_sec()
        title = l[3:]
        sid = 's' + title.split()[0].replace('.', '-')
        toc[-1]['secs'].append((sid, title))
        body.append('<section id="%s" data-ch="ch%d"><h3>%s<button class="copy" data-id="%s" type="button">複製連結</button></h3>' % (sid, ch, html.escape(title), sid))
        open_sec = True
    elif l.startswith('|'):
        rows = []
        while i < len(lines) and lines[i].startswith('|'):
            rows.append([c.strip().replace('\\|', '|') for c in re.split(r'(?<!\\)\|', lines[i].strip()[1:-1])])
            i += 1
        t = '<div class="tw"><table><thead><tr>' + ''.join('<th>%s</th>' % inline(c) for c in rows[0]) + '</tr></thead><tbody>'
        for r in rows[2:]:
            t += '<tr>' + ''.join('<td>%s</td>' % inline(c) for c in r) + '</tr>'
        body.append(t + '</tbody></table></div>')
        continue
    elif re.match(r'\d+\. ', l):
        start = int(l.split('.')[0])
        items = []
        while i < len(lines) and re.match(r'\d+\. ', lines[i]):
            items.append('<li>%s</li>' % inline(lines[i].split('. ', 1)[1]))
            i += 1
        body.append('<ol start="%d">%s</ol>' % (start, ''.join(items)))
        continue
    elif l.startswith('- '):
        items = []
        while i < len(lines) and lines[i].startswith('- '):
            items.append('<li>%s</li>' % inline(lines[i][2:]))
            i += 1
        body.append('<ul>%s</ul>' % ''.join(items))
        continue
    elif l.startswith('!['):
        m = re.match(r'!\[(.*)\]\((images/[\w.-]+)\)$', l)
        body.append('<figure><img src="%s" alt="%s" style="max-width:100%%"><figcaption>%s</figcaption></figure>' % (m[2], html.escape(m[1]), html.escape(m[1])))
    elif l.startswith('> '):
        shots += 1
        body.append('<figure class="shot"><span>待補截圖</span><figcaption>%s</figcaption></figure>' % inline(l[2:]))
    elif l.strip():
        body.append('<p>%s</p>' % inline(l))
    i += 1
close_sec()

nav = ''
for c in toc:
    nav += '<details data-ch="%s"><summary><a href="#%s">%s</a></summary><ul>' % (c['id'], c['id'], c['title'])
    nav += ''.join('<li data-sec="%s"><a href="#%s">%s</a></li>' % (s, s, t) for s, t in c['secs'])
    nav += '</ul></details>'

count = sum(len(c['secs']) for c in toc)
if ch < cfg['min_chapters'] or count < cfg['min_sections']:
    sys.exit('章節數不足（%d 章、%d 節），停止建置' % (ch, count))
if any('第十三章' in c['title'] or '客服限定' in c['title'] for c in toc):
    sys.exit('偵測到客服限定章節，停止建置')
page = (ROOT / 'template.html').read_text(encoding='utf-8').replace('{{NAV}}', nav).replace('{{BODY}}', '\n'.join(body))
values = {'SYSTEM_URL': cfg['system_url'], 'ORG': cfg['org'], 'PHONE': cfg['phone'], 'HOURS': cfg['hours'], 'EMAIL': cfg['email'],
          'VERSION': os.environ.get('VERSION') or '未編號', 'DATE': os.environ.get('DATE') or ''}
for k, v in values.items():
    page = page.replace('{{%s}}' % k, html.escape(v))
(ROOT / 'dist').mkdir(exist_ok=True)
(ROOT / 'dist' / 'index.html').write_text(page, encoding='utf-8')
if (ROOT / 'content' / 'images').exists():
    import shutil
    shutil.copytree(ROOT / 'content' / 'images', ROOT / 'dist' / 'images', dirs_exist_ok=True)
print('chapters', ch, 'sections', count, 'shots', shots)
