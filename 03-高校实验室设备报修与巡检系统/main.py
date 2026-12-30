# -*- coding: utf-8 -*-
"""通用应用启动入口：python main.py [端口]"""
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
if BASE not in sys.path:
    sys.path.insert(0, BASE)

from app.server import main

if __name__ == "__main__":
    main()
