# 界面文字：代码里一律写英文，按语言查表。语言跟随 Blender 界面语言；Blender 是英文时跟随 macOS 系统语言。
# 环境变量 PS_LANG 可强制指定（zh_HANS / zh_HANT / ja / ko / de / fr / es / en）。
import json
import os
import subprocess

import bpy

from .strings import PREFIXES, TR

LANGS = ('zh_HANS', 'zh_HANT', 'ja', 'ko', 'de', 'fr', 'es')


def pref_file():
    return os.path.join(bpy.utils.user_resource('CONFIG'), 'photo_studio.json')


def save_lang(lang):
    try:
        with open(pref_file(), 'w', encoding='utf-8') as f:
            json.dump({'lang': lang}, f)
    except Exception:
        pass


def _norm(code):
    c = (code or '').replace('-', '_').lower()
    if c.startswith('zh'):
        return 'zh_HANT' if ('hant' in c or c.endswith('_tw') or c.endswith('_hk')) else 'zh_HANS'
    for k in ('ja', 'ko', 'de', 'fr', 'es'):
        if c.startswith(k):
            return k
    return 'en'


def _detect():
    env = os.environ.get('PS_LANG')
    if env:
        return _norm(env)
    try:  # 插件偏好设置里手动选的语言（导入时偏好类还没注册，所以另存在一个小文件里）
        with open(pref_file(), encoding='utf-8') as f:
            pref = json.load(f).get('lang', 'AUTO')
        if pref and pref != 'AUTO':
            return _norm(pref)
    except Exception:
        pass
    try:
        loc = bpy.app.translations.locale
    except Exception:
        loc = 'en_US'
    lang = _norm(loc)
    if lang != 'en':
        return lang
    try:
        out = subprocess.run(['defaults', 'read', '-g', 'AppleLanguages'],
                             capture_output=True, text=True, timeout=2).stdout
        first = [s.strip(' ",') for s in out.splitlines() if s.strip(' ",()')]
        if first:
            return _norm(first[0])
    except Exception:
        pass
    return 'en'


LANG = _detect()


def T(s):
    if LANG == 'en':
        return s
    row = TR.get(s)
    if row and LANG in row:
        return row[LANG]
    for pre in PREFIXES:  # “Softbox 60×90” 这类：只翻前面的词
        if s.startswith(pre + ' '):
            t = TR[pre].get(LANG)
            if t:
                return t + s[len(pre):]
    return s
