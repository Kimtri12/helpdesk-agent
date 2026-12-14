"""Chạy Helpdesk Agent cho một tin nhắn.

    python main.py "Đơn SM10234 của mình tới đâu rồi?"
    python main.py --budget 2 "..."        # ngân sách bước nhỏ
    python main.py --no-detector "..."     # tắt bộ phát hiện lặp
"""

import argparse
import sys

from helpdesk.agent import run_agent


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="Helpdesk Agent · Sao Mai Mobile")
    p.add_argument("message", help="Tin nhắn của khách")
    p.add_argument("--budget", type=int, default=6, help="Số bước tối đa của vòng lặp (mặc định 6)")
    p.add_argument("--no-detector", action="store_true", help="Tắt bộ phát hiện lặp")
    args = p.parse_args()
    run_agent(args.message, budget=args.budget, use_detector=not args.no_detector)


if __name__ == "__main__":
    main()
