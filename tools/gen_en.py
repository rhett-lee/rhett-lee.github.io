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

_FAQ_START = '  <!-- FAQ-JSONLD:START -->'
_FAQ_END = '  <!-- FAQ-JSONLD:END -->'
_FAQ_JSONLD_EN = '''  <script type="application/ld+json">
    {
      "@context": "https://schema.org",
      "@type": "FAQPage",
      "mainEntity": [
        {
          "@type": "Question",
          "name": "How long does the first build take and what do I need?",
          "acceptedAnswer": { "@type": "Answer", "text": "The first build compiles Skia from source and downloads CEF, typically taking 10-60 minutes; reserve 10 GB+ of disk and 8 GB+ of RAM. Dependencies are cached next to the repo so later incremental builds skip them. Use --deps-root to store them on another drive." }
        },
        {
          "@type": "Question",
          "name": "What if Windows has no python3 command?",
          "acceptedAnswer": { "@type": "Answer", "text": "Replace python3 with py -3 or a Python 3 python. Skia's build scripts still call python3, so copy python.exe to python3.exe and disable the Python execution aliases in Windows Settings." }
        },
        {
          "@type": "Question",
          "name": "How do I keep Windows 7 compatibility?",
          "acceptedAnswer": { "@type": "Answer", "text": "The library itself supports Windows 7+. The default CEF 156 requires Windows 10+, so build with --cef-version 109 when you need web controls on Windows 7. On VS2017 / VS2019, switch to the develop-cpp17 branch." }
        },
        {
          "@type": "Question",
          "name": "Is CEF mandatory?",
          "acceptedAnswer": { "@type": "Answer", "text": "No. Add --no-cef to skip downloading, compiling and shipping CEF when you don't need web content, which cuts first-build time significantly. On Windows you can also use the lighter WebView2 control; FreeBSD and MinGW do not support CEF." }
        },
        {
          "@type": "Question",
          "name": "No text on Linux or X11 not found?",
          "acceptedAnswer": { "@type": "Answer", "text": "Linux needs fontconfig, CJK fonts and X11/OpenGL/EGL development packages. Missing packages usually show up as Could not find X11 / Freetype during CMake configure, or as blank text at runtime. See build/docs/environment.en.md for per-distro commands." }
        },
        {
          "@type": "Question",
          "name": "How do I start my own app? Is there a visual designer?",
          "acceptedAnswer": { "@type": "Answer", "text": "Start from examples/basic, or follow docs/FirstApp.en.md step by step. For a real project, pack the SDK and follow docs/Release-Deployment.en.md to wire it into CMake or MSVC, or integrate via vcpkg / Conan / NuGet (see docs/Package-Manager-Usage.en.md). There is no visual designer; UIs are written in XML + C++. Use the XmlPreview example for live preview, or the built-in AI skills to generate UI code from natural language." }
        },
        {
          "@type": "Question",
          "name": "How is it different from Qt, Dear ImGui or Electron?",
          "acceptedAnswer": { "@type": "Answer", "text": "nim_duilib describes UIs in XML and renders them with Skia, with no extra framework runtime, making it a good fit for chat, utility and admin desktop clients. Qt is broader and more mature but heavier to ship; Dear ImGui is immediate-mode and better for debug panels and tool windows; Electron uses web tech, ships large but is quick for frontend teams. See the comparison table on this page for details." }
        },
        {
          "@type": "Question",
          "name": "How do I migrate an existing duilib project?",
          "acceptedAnswer": { "@type": "Answer", "text": "Most XML layouts and control attributes stay compatible; the work is mainly in the rendering and platform layer. Get the window and main layout running with the same XML, then walk through docs/Differences.en.md to replace APIs, and finally adapt custom-drawn controls and resource paths. On VS2017 / VS2019, switch to the develop-cpp17 branch." }
        },
        {
          "@type": "Question",
          "name": "Can it target WebAssembly or run in a browser?",
          "acceptedAnswer": { "@type": "Answer", "text": "No. nim_duilib targets native desktop windows and relies on Skia's native backends plus OS windowing, IME and drag-and-drop; there is no WebAssembly target. When you need web content, embed a CEF or WebView2 control and host that part of the UI as a web page." }
        },
        {
          "@type": "Question",
          "name": "How are high DPI and mixed-DPI monitors handled?",
          "acceptedAnswer": { "@type": "Answer", "text": "The framework is DPI-aware: layouts use logical pixels and are scaled to physical pixels, so one XML works at 100%/150%/200%. On Windows you can also set the scale per window. Provide 1x / 2x image assets to avoid upscaled blur." }
        },
        {
          "@type": "Question",
          "name": "Are there vcpkg / Conan / AUR packages?",
          "acceptedAnswer": { "@type": "Answer", "text": "The repository ships recipes for vcpkg (overlay port, packaging/vcpkg/), Conan 2 (packaging/conan/) and NuGet (packaging/nuget/, Windows / MSVC), plus FetchContent / CPM integration; see docs/Package-Manager-Usage.en.md. They are not published to the official vcpkg registry, ConanCenter or nuget.org yet, and there is no AUR package. Without a package manager, grab the SDK archive from Releases. Note that packages do not include CEF, and the consumer runtime library must match the library (/MT by default)." }
        }
      ]
    }
  </script>
'''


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

    start = text.find(_FAQ_START)
    end = text.find(_FAQ_END)
    if start < 0 or end < 0 or end < start:
        sys.stderr.write('[ERROR] index.html 中找不到 FAQ JSON-LD 标记\n')
        return 1
    text = text[:start] + _FAQ_START + '\n' + _FAQ_JSONLD_EN + _FAQ_END + text[end + len(_FAQ_END):]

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
