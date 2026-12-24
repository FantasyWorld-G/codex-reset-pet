"""Read rendered public posts using an isolated, ordinary Edge session."""
import argparse
import json
from pathlib import Path
import time

PROFILE_URL = 'https://x.com/thsottiaux'
POSTS_SCRIPT = r"""articles => articles.flatMap(article => {
  const time = article.querySelector("a[href*='/status/'] time");
  const href = time?.closest('a')?.getAttribute('href') ||
    article.querySelector("a[href*='/status/']")?.getAttribute('href');
  const match = href?.match(/^\/thsottiaux\/status\/(\d{16,20})$/i);
  if (!match) return [];
  const text = article.querySelector("[data-testid='tweetText'], div[dir='auto'].whitespace-pre-wrap");
  const card = article.querySelector("[data-testid='card.wrapper']");
  return [{id: match[1], body: text?.innerText || card?.innerText || ''}];
})"""


def read_rendered_post(page, timeout=20, interactive=False):
    deadline = time.monotonic()+timeout
    while time.monotonic()<deadline:
        if '/i/flow/login' in page.url:
            if not interactive:
                raise ValueError('请先登录取帖浏览器')
            page.wait_for_timeout(250)
            continue
        if page.locator("iframe[src*='captcha'], iframe[src*='challenge']").count():
            if not interactive:
                raise ValueError('浏览器需要手动验证')
            page.wait_for_timeout(250)
            continue
        rows = page.locator('article').evaluate_all(POSTS_SCRIPT)
        if rows:
            post = max(rows,key=lambda row:int(row['id']))
            post.update(captured_at=time.time(),source='browser')
            return post
        page.wait_for_timeout(250)
    raise ValueError('浏览器未显示公开帖子')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--profile',required=True)
    parser.add_argument('--login',action='store_true')
    args = parser.parse_args()
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as playwright:
            context = playwright.chromium.launch_persistent_context(
                str(Path(args.profile).resolve()), channel='msedge',headless=False,
                timeout=15000)
            try:
                page = context.pages[0] if context.pages else context.new_page()
                response = page.goto(PROFILE_URL,wait_until='domcontentloaded',timeout=20000)
                if response and response.status>=400:
                    raise ValueError(f'X 拒绝访问（HTTP {response.status}）')
                result = read_rendered_post(page,180 if args.login else 20,interactive=args.login)
            finally:
                context.close()
        print(json.dumps(result,ensure_ascii=True),flush=True)
    except Exception as error:
        if isinstance(error,ValueError):
            message = str(error)
        elif isinstance(error,ImportError):
            message = '请安装浏览器取帖组件'
        elif 'net::' in str(error):
            message = '取帖浏览器连接失败'
        elif 'Timeout' in type(error).__name__:
            message = '取帖浏览器连接超时'
        else:
            message = '取帖浏览器启动失败'
        print(json.dumps({'error':message},ensure_ascii=True),flush=True)
        return 1
    return 0


if __name__=='__main__':
    raise SystemExit(main())
