"""讀取 Notion 手冊主頁，輸出 content/manual.md。只讀取這一頁，不進入子頁面。"""
import json, os, re, shutil, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IMAGES = ROOT / 'content' / 'images'


def children(block_id):
    out, cursor = [], None
    while True:
        url = 'https://api.notion.com/v1/blocks/%s/children?page_size=100' % block_id
        if cursor:
            url += '&start_cursor=' + cursor
        req = urllib.request.Request(url, headers={
            'Authorization': 'Bearer ' + os.environ['NOTION_TOKEN'],
            'Notion-Version': '2022-06-28'})
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.load(r)
        out += data['results']
        if not data.get('has_more'):
            return out
        cursor = data['next_cursor']


def text(rich):
    s = ''
    for r in rich:
        t = r['plain_text'].replace('\n', ' ')
        a = r.get('annotations', {})
        if a.get('code'):
            t = '`%s`' % t
        if a.get('bold'):
            t = '**%s**' % t
        if r.get('href'):
            t = '[%s](%s)' % (t, r['href'])
        s += t
    return s


def save_image(block):
    img = block['image']
    url = img[img['type']]['url']
    ext = os.path.splitext(url.split('?')[0])[1].lower()
    if ext not in ('.jpg', '.jpeg', '.png', '.gif', '.webp'):
        ext = '.png'
    name = block['id'].replace('-', '') + ext
    IMAGES.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=120) as r:
        (IMAGES / name).write_bytes(r.read())
    return '![%s](images/%s)' % (text(img.get('caption', [])).replace(']', '）'), name)


def convert(blocks, out, state):
    for b in blocks:
        kind = b['type']
        data = b.get(kind, {})
        if kind in ('column_list', 'column'):
            convert(children(b['id']), out, state)
            continue
        if kind == 'heading_1':
            state['started'] = True
        # 第一個章標題之前的前言不帶入；子頁面一律略過
        if not state['started'] or kind in ('table_of_contents', 'child_page', 'child_database', 'divider'):
            continue
        if kind == 'numbered_list_item':
            state['n'] = data.get('list_start_index') or state['n'] + 1
            if out and not re.match(r'\d+\. ', out[-1]):
                out.append('')
            out.append('%d. %s' % (state['n'], text(data['rich_text'])))
        elif kind == 'bulleted_list_item':
            if out and not out[-1].startswith('- '):
                out.append('')
            out.append('- ' + text(data['rich_text']))
        elif kind in ('quote', 'image'):
            line = save_image(b) if kind == 'image' else '> ' + re.sub(r'^(📷\s*)?待補截圖：', '', text(data['rich_text']))
            out += ['', line]
            continue
        else:
            state['n'] = 0
            if kind in ('heading_1', 'heading_2'):
                out += ['', ('# ' if kind == 'heading_1' else '## ') + ''.join(r['plain_text'] for r in data['rich_text'])]
            elif kind == 'table':
                rows = ['| %s |' % ' | '.join(text(c).replace('|', '\\|') for c in r['table_row']['cells']) for r in children(b['id'])]
                rows.insert(1, '|' + ' --- |' * data['table_width'])
                out += [''] + rows
            elif kind in ('paragraph', 'heading_3', 'callout'):
                if data['rich_text']:
                    out += ['', text(data['rich_text'])]
            else:
                sys.exit('不支援的區塊類型：%s，停止發布以免漏掉內容' % kind)
        if b.get('has_children') and kind != 'table':
            sys.exit('區塊內有巢狀內容（%s），停止發布以免漏掉內容' % kind)


def main():
    page_id = json.loads((ROOT / 'site.json').read_text(encoding='utf-8'))['notion_page_id']
    shutil.rmtree(IMAGES, ignore_errors=True)
    out = []
    convert(children(page_id), out, {'started': False, 'n': 0})
    (ROOT / 'content').mkdir(exist_ok=True)
    (ROOT / 'content' / 'manual.md').write_text('\n'.join(out).strip() + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
