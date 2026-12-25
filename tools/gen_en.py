#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""由 index.html 生成 /en/index.html（英文首屏页面）。

背景：站点是纯静态页面，中英文内容靠 `i18n-cn` / `i18n-en` 两份 span 做前端切换。
为了让搜索引擎拿到独立的英文 URL（配合 hreflang），需要一个内容相同、
但 `<html lang>`、标题、描述与 OG/Twitter 元信息为英文的 /en/index.html。

维护方式：**只改根目录 index.html**，然后运行本脚本重新生成：

    python3 tools/gen_en.py

脚本对已知的头部字符串做精确替换，并给 css/js/assets 的相对路径加 `../` 前缀；
替换目标缺失时直接报错，避免 index.html 结构变化后静默生成错误页面。
"""

from __future__ import annotations

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'index.html')
DST_DIR = os.path.join(ROOT, 'en')
DST = os.path.join(DST_DIR, 'index.html')

SITE = 'https://rhett-lee.github.io'

# (中文原文, 英文替换)；按顺序精确替换，缺失即报错
REPLACEMENTS = [
    ('<html lang="zh-CN" data-theme="dark" data-lang="cn" data-alt-href="/en/">',
     '<html lang="en" data-theme="dark" data-lang="en" data-default-lang="en" data-alt-href="../">'),
    ('<title>nim_duilib - 跨平台 C++ 桌面 UI 框架</title>',
     '<title>nim_duilib - Cross-platform C++ Desktop UI Framework</title>'),
    ('content="nim_duilib 是一款基于 C++20 的跨平台桌面 UI 框架：XML 驱动布局 + Skia 渲染，支持 Windows、Linux、macOS 与 FreeBSD。">',
     'content="nim_duilib is a C++20 cross-platform desktop UI framework with XML-driven layouts and Skia rendering for Windows, Linux, macOS and FreeBSD.">'),
    ('content="nim_duilib, duilib, C++20, 跨平台, 桌面 UI 框架, Skia, XML 布局, CEF, WebView2, SDL3">',
     'content="nim_duilib, duilib, C++20, cross-platform, desktop UI framework, Skia, XML layout, CEF, WebView2, SDL3">'),
    ('<link rel="canonical" href="%s/">' % SITE,
     '<link rel="canonical" href="%s/en/">' % SITE),
    ('<meta property="og:title" content="nim_duilib - 跨平台 C++ 桌面 UI 框架">',
     '<meta property="og:title" content="nim_duilib - Cross-platform C++ Desktop UI Framework">'),
    ('<meta property="og:description" content="XML 布局 + Skia 渲染的 C++20 桌面 UI 框架，50+ 新增控件与容器，支持 Windows、Linux、macOS 与 FreeBSD。">',
     '<meta property="og:description" content="C++20 desktop UI framework with XML layouts and Skia rendering, 50+ added controls and containers, for Windows, Linux, macOS and FreeBSD.">'),
    ('<meta property="og:url" content="%s/">' % SITE,
     '<meta property="og:url" content="%s/en/">' % SITE),
    ('<meta property="og:image:alt" content="nim_duilib 控件与界面预览">',
     '<meta property="og:image:alt" content="nim_duilib controls and UI preview">'),
    ('<meta property="og:locale" content="zh_CN">',
     '<meta property="og:locale" content="en_US">'),
    ('<meta property="og:locale:alternate" content="en_US">',
     '<meta property="og:locale:alternate" content="zh_CN">'),
    ('<meta name="twitter:title" content="nim_duilib - 跨平台 C++ 桌面 UI 框架">',
     '<meta name="twitter:title" content="nim_duilib - Cross-platform C++ Desktop UI Framework">'),
    ('<meta name="twitter:description" content="XML 布局 + Skia 渲染的 C++20 桌面 UI 框架，支持 Windows、Linux、macOS 与 FreeBSD。">',
     '<meta name="twitter:description" content="C++20 desktop UI framework with XML layouts and Skia rendering for Windows, Linux, macOS and FreeBSD.">'),
    ('"description": "基于 duilib 演进的跨平台 C++20 桌面 UI 框架：XML 驱动布局 + Skia 渲染，支持 Windows、Linux、macOS 与 FreeBSD。"',
     '"description": "Cross-platform C++20 desktop UI framework evolved from duilib: XML-driven layouts with Skia rendering for Windows, Linux, macOS and FreeBSD."'),
    ('"url": "%s/"' % SITE,
     '"url": "%s/en/"' % SITE),
]

# 只给这些前缀的相对路径加 `../`
_ASSET_PREFIXES = ('assets/', 'css/', 'js/')
_ATTR_RE = re.compile(r'(\s(?:href|src)=")([^"]*)(")')


def rewrite_assets(text: str) -> str:
    def repl(match: re.Match) -> str:
        value = match.group(2)
        if value.startswith(_ASSET_PREFIXES):
            value = '../' + value
        return match.group(1) + value + match.group(3)

    return _ATTR_RE.sub(repl, text)


def main() -> int:
    with open(SRC, 'r', encoding='utf-8', newline='') as fp:
        text = fp.read()

    for source, target in REPLACEMENTS:
        if source not in text:
            sys.stderr.write('[ERROR] index.html 中找不到待替换内容：%s\n' % source[:80])
            return 1
        text = text.replace(source, target, 1)

    text = rewrite_assets(text)
    text = text.replace('<!DOCTYPE html>',
                        '<!DOCTYPE html>\n<!-- 本文件由 tools/gen_en.py 生成；请修改根目录 index.html 后重新生成 -->',
                        1)

    os.makedirs(DST_DIR, exist_ok=True)
    with open(DST, 'w', encoding='utf-8', newline='') as fp:
        fp.write(text)
    print('[OK] 已生成 %s' % os.path.relpath(DST, ROOT))
    return 0


if __name__ == '__main__':
    sys.exit(main())
