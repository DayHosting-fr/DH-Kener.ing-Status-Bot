import os, sys

os.environ.setdefault("DH_DB", "sqlite")
os.environ.setdefault("DH_NO_DISCORD", "1")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
