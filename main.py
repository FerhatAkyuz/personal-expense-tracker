"""
Personal Expense Tracker - giriş noktası.

Kullanım:
    python main.py --help
    python main.py demo            # 12 aylık örnek veri üret ve yükle
    python main.py report          # Grafikler + analiz raporu
    python main.py add 250 Market -d "Migros"
    python main.py summary
"""
import sys

from src.cli import main

if __name__ == "__main__":
    sys.exit(main())
