# -*- coding: utf-8 -*-
"""按用户提供的截图还原的 Python 文字查找程序。

直接运行:  python finder.py
Web 调用:  python finder.py --json   (stdin 传入 文字\n查找词\n)
          stdout 先输出原样 print 内容，再以 <<<JSON>>> 输出结构化结果供前端渲染。
"""
import contextlib
import io
import json
import sys


def main():
    json_mode = "--json" in sys.argv
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        # ====== 以下为用户截图中的原始功能代码 ======
        user_input = input("请输入文字: ")
        if not user_input:
            print("您没有输入任何文字！")
        else:
            user = user_input
            note1 = input("请输入要查找的字: ")
            n = user.count(note1)  # 统计出现次数
            print(f"文中出现{note1}的次数为: {n}")
            if n >= 1:
                start = 0
                number = []
                trace = []
                while True:  # 借助循环查找所有出现的位置，弥补find方法只能查找首次出现位置的问题
                    nume = user.find(note1, start)  # 是否是第一个位置
                    if nume == -1:  # 如果没有找到
                        trace.append({"step": len(trace) + 1, "start": start, "nume": -1, "break": True})
                        break  # 跳出循环
                    number.append(nume + 1)  # 将位置添加到列表中
                    trace.append({
                        "step": len(trace) + 1,
                        "start": start,
                        "nume": nume,
                        "added": nume + 1,
                        "next_start": nume + 1,
                    })
                    start = nume + 1  # 更新开始位置(避免死循环)
                print(f"{note1}在文中的位置为: {number}")  # 输出类型为"列表"
            else:
                print(f"文中没有'{note1}'")
                number = []
                trace = []
        # ====== 原始功能代码结束 ======

    console = buf.getvalue()
    sys.stdout.write(console)

    if json_mode:
        if not user_input:
            result = {
                "status": "empty_input",
                "text": "",
                "keyword": "",
                "count": 0,
                "positions": [],
                "trace": [],
                "overlap_diff": False,
            }
        else:
            result = {
                "status": "found" if n >= 1 else "not_found",
                "text": user,
                "keyword": note1,
                "count": n,
                "positions": number,
                "trace": trace,
                "overlap_diff": n != len(number),
            }
        print("<<<JSON>>>" + json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
