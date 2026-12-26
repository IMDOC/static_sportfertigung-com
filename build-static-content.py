#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把共用页脚写进主站页的 HTML 源码（首页、落地页、公司页），搜索引擎不跑脚本也能看到页脚链接。

- 内容唯一来源：assets/footer-config.json。改完配置跑一次本脚本；build_site.py 每次构建也会自动调用。
- 结构与 assets/footer.js 的 createFooter() 一致；footer.js 发现 #site-footer 已存在就只加样式。
- 文章、博客列表、分类、标签、作者页不处理（它们已有指向 /blog 的链接）。
- 可重复运行，内容没变不写文件。
"""
import json
import re
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SKIP = {'404.html', '_shell.html', 'blog.html'}
START, END = '<!-- STATIC_FOOTER_START -->', '<!-- STATIC_FOOTER_END -->'
SLOT = re.compile(r'<div id="footer-container">\s*(?:' + re.escape(START) + r'.*?' + re.escape(END) + r')?\s*</div>', re.S)


def e(text):
    return escape(str(text), quote=False)


def render(cfg, js):
    icon = lambda name: (re.search(r"^\s*" + re.escape(name) + r": '(<svg.*?</svg>)'", js, re.M) or [None, ''])[1]
    proof = re.search(r'<div class="ft-proof".*?(?=\s*<div class="ft-grid">)', js, re.S)[0]
    contact_js = js[js.index('function generateContactHTML'):js.index('function generateCopyrightHTML')]

    def contact_icon(field):
        return re.search(r'\$\{contact\.' + field + r' \?.*?(<svg.*?</svg>)', contact_js, re.S)[1]

    co, ct, cr = cfg['company'], cfg['contact'], cfg['copyright']
    social = ''.join(f'<a href="{escape(s["url"])}" aria-label="{escape(s["label"])}" target="_blank" rel="noopener noreferrer">{icon(s["icon"])}</a>'
                     for s in co.get('socialLinks', []))
    logo = f'<img src="{escape(co["logo"])}" alt="{escape(co["name"])}" class="ft-logo" />' if co.get('logo') else ''
    cols = ''.join(
        f'<div class="ft-column"><h4 class="ft-title">{e(c["title"])}</h4><ul class="ft-links">'
        + ''.join(f'<li><a href="{escape(l["url"])}">{e(l["text"])}</a></li>' for l in c['links'])
        + '</ul></div>\n' for c in cfg['columns'])
    items = ''
    for field in ('email', 'whatsapp', 'phone', 'address', 'hours'):
        v = ct.get(field)
        if not v:
            continue
        compact = re.sub(r'\s+', '', v)
        body = {
            'email': f'<!--email_off--><a href="mailto:{escape(v)}">{e(v)}</a><!--/email_off-->',
            'whatsapp': f'<a href="https://wa.me/{escape(compact)}" target="_blank">{e(v)}</a>',
            'phone': f'<a href="tel:{escape(compact)}">{e(v)}</a>',
        }.get(field, e(v))
        items += f'<li>{contact_icon(field)} {body}</li>\n'
    legal = ''.join(f' | <a href="{escape(l["url"])}">{e(l["text"])}</a>' for l in cr.get('links', []))
    html = f'''<footer id="site-footer" class="ft-footer">
<div class="ft-container">
{proof}
<div class="ft-grid">
<div class="ft-column ft-company">{logo}<p class="ft-desc">{e(co["description"])}</p><div class="ft-social-icons">{social}</div></div>
{cols}<div class="ft-column ft-contact"><h4 class="ft-title">{e(ct["title"])}</h4><ul class="ft-contact-list">
{items}</ul></div>
</div>
<div class="ft-bottom"><p>© {cr["year"]} {e(cr["company"])}. {e(cr["text"])}{legal}</p></div>
</div>
</footer>'''
    return re.sub(r'\n\s*', '\n', html)


def pages():
    for p in sorted(ROOT.glob('*.html')):
        if p.name not in SKIP and not (ROOT / '_posts' / f'{p.stem}.json').exists():
            yield p
    for sub in ('produkte', 'leistungen'):
        yield from sorted((ROOT / sub).glob('*.html'))


def main():
    cfg = json.loads((ROOT / 'assets/footer-config.json').read_text(encoding='utf-8'))
    js = (ROOT / 'assets/footer.js').read_text(encoding='utf-8')
    block = f'<div id="footer-container">{START}\n{render(cfg, js)}\n{END}</div>'
    seen = changed = 0
    for p in pages():
        old = p.read_text(encoding='utf-8')
        new, n = SLOT.subn(lambda m: block, old)
        if n != 1:
            print(f'⚠ {p.relative_to(ROOT)}: 页脚位置 {n} 处，跳过')
            continue
        seen += 1
        if new != old:
            p.write_text(new, encoding='utf-8')
            changed += 1
    print(f'静态页脚：{seen} 页，更新 {changed} 页')


if __name__ == '__main__':
    main()
