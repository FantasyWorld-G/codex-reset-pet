"""Read the latest visible public Tibo post from a rendered browser page."""
from datetime import datetime
import json
import re
from pathlib import Path
import os
import subprocess
import sys
import textwrap
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from check_reset import CN


HANDLE = 'thsottiaux'
PROFILE_URL = f'https://x.com/{HANDLE}'
TRANSLATE_URL = 'https://translate.googleapis.com/translate_a/single'
class BrowserReadError(ValueError):
    pass


def fetch_latest_post(cancel=None, path=None):
    if cancel is not None and cancel.is_set():
        raise ValueError('已取消')
    if path is None:
        raise BrowserReadError('未配置取帖浏览器')
    python = Path(sys.executable)
    if python.name.lower()=='pythonw.exe':
        python = python.with_name('python.exe')
    command = [str(python),'-X','utf8',str(Path(__file__).with_name('tibo_browser.py')),
               '--profile',str(Path(path).parent/'tibo-browser-profile')]
    flags = subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0
    process = subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                               text=True,encoding='utf-8',creationflags=flags)
    deadline = time.monotonic()+60
    try:
        while True:
            if cancel is not None and cancel.is_set():
                raise BrowserReadError('已取消')
            if time.monotonic()>=deadline:
                raise BrowserReadError('取帖浏览器连接超时')
            try:
                output,_ = process.communicate(timeout=.2)
                break
            except subprocess.TimeoutExpired:
                continue
        try:
            result = json.loads(output)
        except ValueError:
            raise BrowserReadError('取帖浏览器返回异常') from None
        if not isinstance(result,dict):
            raise BrowserReadError('取帖浏览器返回异常')
        if process.returncode or 'error' in result:
            raise BrowserReadError(result.get('error','取帖失败'))
        if (post_time(result.get('id'),time.time()) is None
                or not isinstance(result.get('body'),str)):
            raise BrowserReadError('浏览器帖子格式无效')
        return result
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.communicate(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()
                process.communicate()


def translate_post(body, cancel=None):
    """Translate the public post text on demand using Google's web endpoint."""
    translated = []
    for part in textwrap.wrap(body, width=4500, replace_whitespace=False, expand_tabs=False):
        if cancel is not None and cancel.is_set():
            raise ValueError('已取消')
        form = urlencode({'client':'gtx','sl':'auto','tl':'zh-CN','dt':'t','q':part})
        request = Request(TRANSLATE_URL, data=form.encode('ascii'),
                          headers={'User-Agent':'Mozilla/5.0','Accept':'application/json'})
        with urlopen(request, timeout=8) as response:
            raw = response.read(512_001)
        if len(raw) > 512_000:
            raise ValueError('翻译响应过大')
        data = json.loads(raw)
        if not isinstance(data,list) or not data or not isinstance(data[0],list):
            raise ValueError('翻译响应格式无效')
        text = ''.join(row[0] for row in data[0]
                       if isinstance(row,list) and row and isinstance(row[0],str))
        if not text.strip():
            raise ValueError('翻译结果为空')
        translated.append(text)
    if not translated:
        raise ValueError('帖子正文为空')
    return '\n'.join(translated)


def post_time(post_id, now):
    if not isinstance(post_id, str) or not re.fullmatch(r'[0-9]{16,20}', post_id):
        return None
    # The X Snowflake ID includes the creation time in its upper bits.
    created = ((int(post_id) >> 22) + 1288834974657) / 1000
    return created if created <= now + 60 else None


def post_view(post, now, error=''):
    view = {'title':'Tibo 最新帖子', 'date':f'@{HANDLE}',
            'body':'等待获取 X 帖子', 'status':'', 'url':'', 'has_text':False}
    if error:
        view.update(body='暂时无法读取 X 主页，可点击「刷新帖子」重试。', status=error)
    if not isinstance(post, dict):
        return view
    post_id, body = post.get('id'), post.get('body')
    created = post_time(post_id, now)
    if created is None or not isinstance(body, str):
        return view
    captured = post.get('captured_at')
    stale = isinstance(captured, (int,float)) and now - captured > 600
    view.update(date=datetime.fromtimestamp(created,CN).strftime('%m/%d %H:%M') + f' · @{HANDLE}',
                body=body or '这条帖子没有可显示的正文，请查看原帖。',
                status=f'{error} · 显示缓存' if error else '显示缓存' if stale else '',
                url=f'{PROFILE_URL}/status/{post_id}', has_text=bool(body.strip()))
    return view
