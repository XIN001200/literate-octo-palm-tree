# -*- coding: utf-8 -*-
"""信息类型识别：数字 / 时间 / 地点 / 全部（仅用 Python 标准库）。

命令行调用: python extract.py --json <mode>   (stdin 传入待识别文字)
stdout 先输出真实的 print() 内容，再以 <<<JSON>>> 输出结构化结果。
"""
import contextlib
import io
import json
import re
import sys

MODES = {"number", "time", "place", "all"}
MODE_LABELS = {"number": "数字", "time": "时间", "place": "地点", "all": "全部信息"}
MARKER = "<<<JSON>>>"

# ---------- 数字 ----------
ARABIC_NUM_RE = re.compile(r"(?<![\d.])[+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?%?")
CN_NUM_RE = re.compile(r"[零〇一二两三四五六七八九十百千万亿]{2,}")

# ---------- 时间（长表达式优先） ----------
TIME_PATTERNS = [
    (re.compile(
        r"(?:(?:19|20)\d{2}\s*年\s*)?(?:[一二三四五六七八九十]{1,3}|1[0-2]|0?[1-9])\s*月\s*"
        r"(?:[一二三四五六七八九十]{1,3}|[0-2]?\d|3[01])\s*[日号]"
        r"(?:\s*(?:上午|下午|晚上|凌晨|中午|清晨)?\s*(?:[01]?\d|2[0-3])\s*[:点时]\s*[0-5]?\d\s*(?:分)?(?:\s*[:点]\s*[0-5]?\d\s*秒?)?)?"
    ), "日期时间"),
    (re.compile(
        r"(?:19|20)\d{2}\s*[-/.]\s*(?:1[0-2]|0?[1-9])\s*[-/.]\s*(?:[12]\d|3[01]|0?[1-9])"
        r"(?:\s*[T\s]\s*(?:[01]?\d|2[0-3]):[0-5]\d(?::[0-5]\d)?)?"
    ), "日期时间"),
    (re.compile(r"(?:(?:19|20)\d{2}\s*年\s*)?(?:1[0-2]|0?[1-9])\s*月\s*(?:[12]\d|3[01]|0?[1-9])\s*[日号]"), "日期"),
    (re.compile(r"(?:19|20)\d{2}\s*年?"), "年份"),
    (re.compile(r"(?:上午|下午|晚上|凌晨|中午|清晨)?\s*(?:[01]?\d|2[0-3])\s*[:点时]\s*[0-5]?\d\s*(?:分)?(?:\s*[:点]\s*[0-5]?\d\s*秒?)?"), "时刻"),
    (re.compile(r"(?:上午|下午|晚上|凌晨|中午|清晨)\s*(?:[01]?\d|2[0-3])\s*点(?:半|整|一刻)?"), "时刻"),
    (re.compile(r"(?:今天|明天|后天|昨天|前天|本周[一二三四五六日天]?|下周[一二三四五六日天]?|上周[一二三四五六日天]?|星期[一二三四五六日天]|周[一二三四五六日天]|本周末|周末|本月|上月|下月|今年|明年|去年)"), "相对时间"),
]

# ---------- 地点 ----------
PROVINCES = {
    "北京市", "上海市", "天津市", "重庆市", "河北省", "山西省", "辽宁省", "吉林省", "黑龙江省",
    "江苏省", "浙江省", "安徽省", "福建省", "江西省", "山东省", "河南省", "湖北省", "湖南省",
    "广东省", "海南省", "四川省", "贵州省", "云南省", "陕西省", "甘肃省", "青海省", "台湾省",
    "内蒙古自治区", "广西壮族自治区", "西藏自治区", "宁夏回族自治区", "新疆维吾尔自治区",
    "中国香港特别行政区", "中国澳门特别行政区", "中国香港", "中国澳门", "中国台湾",
    "香港", "澳门", "台湾",
}
PROVINCE_LABEL = {"香港": "中国香港", "澳门": "中国澳门", "台湾": "中国台湾"}

CITIES = {
    "北京", "上海", "广州", "深圳", "天津", "重庆", "成都", "杭州", "南京", "武汉", "西安",
    "苏州", "长沙", "郑州", "青岛", "沈阳", "大连", "厦门", "宁波", "无锡", "合肥", "福州",
    "济南", "哈尔滨", "长春", "石家庄", "太原", "昆明", "贵阳", "南宁", "海口", "兰州",
    "西宁", "银川", "乌鲁木齐", "呼和浩特", "拉萨", "南昌", "温州", "珠海", "佛山", "东莞",
    "中山", "惠州", "泉州", "常州", "南通", "徐州", "烟台", "潍坊", "洛阳", "襄阳", "宜昌",
    "桂林", "三亚", "丽江", "大理", "张家界", "黄山", "敦煌", "香港", "澳门", "台北", "高雄",
    "东京", "纽约", "伦敦", "巴黎", "新加坡", "首尔", "曼谷", "悉尼", "柏林", "莫斯科",
}

# 常见后缀 → 分类标签
SUFFIX_LABELS = [
    ("特别行政区", "行政区划"), ("自治区", "行政区划"), ("省", "行政区划"), ("市", "行政区划"),
    ("火车站", "交通枢纽"), ("高铁站", "交通枢纽"), ("机场", "交通枢纽"), ("码头", "交通枢纽"),
    ("港口", "交通枢纽"), ("地铁站", "交通枢纽"), ("站", "交通枢纽"), ("大桥", "交通枢纽"),
    ("隧道", "交通枢纽"),
    ("大道", "道路街巷"), ("街道", "道路街巷"), ("路", "道路街巷"), ("街", "道路街巷"), ("巷", "道路街巷"),
    ("风景区", "景区"), ("景区", "景区"), ("公园", "景区"), ("广场", "地标建筑"),
    ("大学", "机构场所"), ("学院", "机构场所"), ("医院", "机构场所"), ("博物馆", "机构场所"),
    ("图书馆", "机构场所"), ("体育馆", "机构场所"), ("大厦", "地标建筑"), ("酒店", "机构场所"),
    ("宾馆", "机构场所"),
    ("开发区", "行政区划"), ("新区", "行政区划"), ("区", "区县乡镇"), ("县", "区县乡镇"),
    ("镇", "区县乡镇"), ("乡", "区县乡镇"), ("村", "区县乡镇"),
]
_SUFFIX_ALT = "|".join(s for s, _ in SUFFIX_LABELS)
# 前缀避免抓到代词、虚词、标点与空白
_STOP = "这那哪某每各本该我你他她们的是有在为被把从向往对给让使又也都更最不没无非可会要将已曾正和与及或个些种条座处片家所间栋幢批位名坐乘搭到去经途往赴抵离住位旁附近等约共由自于之其此彼按据依凭用叫使令派请带领送运载停靠泊"
_NOT_PREFIX = "[^" + _STOP + r"\s，。、；：！？（）()\[\]" + '""' + r"“”‘’0-9]"
_PLACE_RE = re.compile(_NOT_PREFIX + r"{1,10}(?:" + _SUFFIX_ALT + r")")
# 若长匹配吞进了动作词，从最后一个动作词之后截取真正的地点名
_PLACE_CUTS = ("途经", "前往", "到达", "离开", "位于", "住在", "经过", "坐高铁", "坐", "乘", "从", "到", "去", "经", "往", "赴", "抵", "离", "住")
_CITY_DICT_RE = re.compile("|".join(re.escape(x) for x in sorted(PROVINCES | CITIES, key=len, reverse=True)))


def _label_for_suffix(text):
    for suf, label in SUFFIX_LABELS:
        if text.endswith(suf):
            return label
    return "地点"


def _find_number(text):
    out = []
    for m in ARABIC_NUM_RE.finditer(text):
        raw = m.group()
        if raw.startswith("+") or raw.startswith("-"):
            label = "负数" if raw[0] == "-" else "正数"
        elif "%" in raw:
            label = "百分比"
        elif "." in raw:
            label = "小数"
        elif "," in raw:
            label = "千分位数字"
        else:
            label = "整数"
        out.append((m.start(), m.end(), "数字", label))
    for m in CN_NUM_RE.finditer(text):
        out.append((m.start(), m.end(), "数字", "中文数字"))
    return out


def _find_time(text):
    out = []
    for regex, label in TIME_PATTERNS:
        for m in regex.finditer(text):
            raw = m.group().strip()
            s = m.start() + (len(m.group()) - len(m.group().lstrip()))
            e = s + len(raw)
            out.append((s, e, "时间", label))
    return out


def _find_place(text):
    out = []
    for m in _CITY_DICT_RE.finditer(text):
        raw = m.group()
        label = PROVINCE_LABEL.get(raw, "省级行政区" if raw in PROVINCES else "城市")
        out.append((m.start(), m.end(), "地点", label))
    for m in _PLACE_RE.finditer(text):
        raw = m.group()
        for cut in _PLACE_CUTS:
            idx = raw.rfind(cut)
            if idx >= 0 and idx + len(cut) < len(raw):
                raw = raw[idx + len(cut):]
        if len(raw) < 3:
            continue
        s = m.end() - len(raw)
        out.append((s, m.end(), "地点", _label_for_suffix(raw)))
    return out


def _dedupe(spans):
    """长匹配优先、非重叠去重，并按在文中的先后顺序返回。"""
    accepted = []
    for s, e, cat, label in sorted(spans, key=lambda x: (-(x[1] - x[0]), x[0])):
        if any(not (e <= a or s >= b) for a, b, _ in accepted):
            continue
        accepted.append((s, e, (s, e, cat, label)))
    return [x[2] for x in sorted(accepted, key=lambda x: x[0])]


def main():
    mode = next((a for a in sys.argv[1:] if a in MODES), "all")
    raw_text = sys.stdin.read()
    text = raw_text.rstrip("\r\n")

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        if not text:
            print("您没有输入任何文字！")
            result = {
                "status": "empty_input", "mode": mode, "text": "", "keyword": "",
                "count": 0, "positions": [], "matches": [], "trace": [],
                "trace_head": [], "overlap_diff": False,
            }
        else:
            print(f"请输入文字: {text[:60]}")
            spans = []
            if mode in ("number", "all"):
                spans += _find_number(text)
            if mode in ("time", "all"):
                spans += _find_time(text)
            if mode in ("place", "all"):
                spans += _find_place(text)
            spans = _dedupe(spans)
            matches = [{
                "text": text[s:e], "start": s + 1, "end": e,
                "category": cat, "label": label, "mode": mode,
            } for s, e, cat, label in spans]
            count = len(matches)
            positions = [m["start"] for m in matches]
            label = MODE_LABELS[mode]
            if count:
                print(f"文中识别到「{label}」共 {count} 处：")
                for i, m in enumerate(matches, 1):
                    print(f"  {i}. {m['text']} → 位置 {m['start']}-{m['end']}（{m['category']}·{m['label']}）")
                print(f"{label}在文中的位置为: {positions}")
            else:
                print(f"文中没有识别到{label}。")
            result = {
                "status": "found" if count else "not_found",
                "mode": mode, "text": text, "keyword": "", "count": count,
                "positions": positions, "matches": matches,
                "trace_head": ["轮次", "类别", "细分类型", "识别结果", "起始位置", "结束位置"],
                "trace": [{
                    "step": i, "cells": [i, m["category"], m["label"], m["text"], m["start"], m["end"]],
                } for i, m in enumerate(matches, 1)],
                "overlap_diff": False,
            }

    console = buf.getvalue()
    sys.stdout.write(console)
    print(MARKER + json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
