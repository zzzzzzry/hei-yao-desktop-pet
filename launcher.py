# -*- coding: utf-8 -*-
"""
启动器 - 捕获所有错误写入日志，方便排查启动失败问题
"""
import sys
import os
import traceback

# 把所有错误重定向到日志文件
log_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'crash.log')

try:
    # 确保能导入模块
    base_dir = os.path.dirname(os.path.abspath(__file__))
    if base_dir not in sys.path:
        sys.path.insert(0, base_dir)

    # 替换 stdout/stderr 防止 pythonw 下 None 报错
    if sys.stdout is None:
        sys.stdout = open(os.devnull, 'w')
    if sys.stderr is None:
        sys.stderr = open(log_path, 'w')

    from main import main
    main()

except Exception as e:
    # 写入崩溃日志
    with open(log_path, 'w', encoding='utf-8') as f:
        f.write("=== 桌宠启动失败 ===\n")
        f.write(f"Error: {e}\n\n")
        traceback.print_exc(file=f)
    raise
