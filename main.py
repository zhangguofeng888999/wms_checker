# main.py —— wms_checker 全流程统一命令行入口
import argparse
import os
from check_inbound import check_inbound_csv
from generate_notice import generate_urgent_notice


def main():
    parser = argparse.ArgumentParser(description="仓储入库单自动核对与 AI 异常催办工具")
    parser.add_argument("--input", default="inbound.csv", help="输入入库单 CSV 文件路径")
    parser.add_argument("--errors", default="error_report.json", help="输出的异常报告 JSON 路径")
    parser.add_argument("--output", default="urgent_notice.md", help="输出的催办单 Markdown 路径")
    parser.add_argument("--no-ai", action="store_true", help="只做精准算账核对，不调用大模型（省钱/断网模式）")

    args = parser.parse_args()

    # 前置防御：先检查输入的 CSV 文件是否存在
    if not os.path.exists(args.input):
        print(f"错误：找不到输入文件 '{args.input}'，请检查文件名或路径。")
        return

    # 第一步：确定性 Python 精准算账与查错
    error_count = check_inbound_csv(args.input, args.errors)

    # 如果开启了 --no-ai 模式，算完账直接收工，不花 Token
    if args.no_ai:
        print("已开启 --no-ai 模式，跳过大模型催办单生成。")
        return

    # 第二步：存在异常时调用大模型生成催办单（此处有 1 处逻辑暗坑，请修复）
    if error_count > 0:
        generate_urgent_notice(args.errors, args.output)


if __name__ == "__main__":
    main()