"""Render local promotional cards with actual user-supplied screenshots."""
import argparse
import base64
import html
import json
import mimetypes
import shutil
from pathlib import Path


def render_card(card, root, index):
    def escape(value):
        return html.escape(str(value), quote=True)
    shot = ''
    if card.get('screenshot'):
        source = (root / card['screenshot']).resolve()
        if source.suffix.lower() not in {'.png', '.jpg', '.jpeg', '.webp'}:
            raise ValueError('Screenshot must be a PNG, JPG or WebP')
        encoded = base64.b64encode(source.read_bytes()).decode('ascii')
        mime = mimetypes.guess_type(source.name)[0]
        shot = '<img class="screenshot" alt="真实产品截图" src="data:' + mime + ';base64,' + encoded + '">'
    else:
        # The agent must provide real material or use this as an explicit typography card.
        shot = '<div class="type-card">' + escape(card.get('highlight', '')) + '</div>'
    return '''<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<style>
*{box-sizing:border-box}body{margin:0;background:#eee;font-family:"Noto Sans CJK SC","PingFang SC","Microsoft YaHei",sans-serif}
.card{width:1080px;height:1440px;padding:76px;background:#fff8ed;color:#18283c;position:relative;overflow:hidden}
.kicker{font-size:26px;font-weight:700;letter-spacing:3px;color:#9a3c2c}
h1{font-size:76px;line-height:1.2;letter-spacing:-2px;margin:28px 0 22px;max-height:290px;overflow:hidden;white-space:pre-line}
.subtitle{font-size:32px;line-height:1.5;max-height:100px;overflow:hidden;color:#465468}
.frame{height:770px;margin-top:38px;background:#fff;border:2px solid #e9dcc6;border-radius:34px;padding:20px;display:flex;align-items:center;justify-content:center;overflow:hidden}
.screenshot{width:100%;height:100%;object-fit:contain;border-radius:18px}
.type-card{font-size:65px;line-height:1.55;white-space:pre-line;overflow-wrap:anywhere;padding:44px;color:#24473f}
.footer{position:absolute;left:76px;bottom:46px;right:76px;display:flex;justify-content:space-between;font-size:24px;color:#566174}
</style><main class="card"><div class="kicker">''' + escape(card.get('label', '使用场景')) + '''</div><h1>''' + escape(card['headline']) + '''</h1><div class="subtitle">''' + escape(card.get('subtitle', '')) + '''</div><div class="frame">''' + shot + '''</div><div class="footer"><span>''' + escape(card.get('footer', '')) + '</span><span>' + str(index) + '</span></div></main></html>'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('spec', type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--shot', action='store_true', help='Requires installed Playwright and Chromium')
    parser.add_argument('--browser-executable', type=Path, help='Use an existing compatible Chromium executable')
    args = parser.parse_args()
    spec = json.loads(args.spec.read_text(encoding='utf-8'))
    cards = spec['cards']
    if not isinstance(cards, list) or not 1 <= len(cards) <= 18:
        parser.error('Provide 1 to 18 cards')
    if args.output.exists():
        parser.error('Output exists. Use a new directory.')
    args.output.mkdir(parents=True)
    paths = []
    for i, card in enumerate(cards, 1):
        if not card.get('headline') or len(card['headline']) > 32:
            parser.error('Each headline needs 1 to 32 characters. Inspect rendered layout too.')
        path = args.output / f'{i:02d}.html'
        path.write_text(render_card(card, args.spec.resolve().parent, i), encoding='utf-8')
        paths.append(path.resolve())
    if args.shot:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as playwright:
            executable = args.browser_executable
            if executable is None and not Path(playwright.chromium.executable_path).is_file():
                executable = shutil.which('chromium') or shutil.which('chromium-browser') or shutil.which('google-chrome')
            browser = playwright.chromium.launch(headless=True, executable_path=str(executable) if executable else None)
            page = browser.new_page(viewport={'width': 1080, 'height': 1440}, device_scale_factor=1)
            try:
                for path in paths:
                    # Self-contained HTML with embedded images needs no file URL access.
                    page.set_content(path.read_text(encoding='utf-8'), wait_until='load')
                    page.evaluate('document.fonts.ready')
                    page.locator('.card').screenshot(path=str(path.with_suffix('.png')))
            finally:
                browser.close()
    print(json.dumps({'html': [str(p) for p in paths], 'png_exported': args.shot}))


if __name__ == '__main__':
    main()
