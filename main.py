# main.py —— wms_checker 统一命令行入口
import argparse
from generate_notice import generate_urgent_notice


def main():
    # 1. 创建命令行参数解析器（给程序装上操作面板）
    parser = argparse.ArgumentParser(description="仓储入库异常核对与 AI 催办单生成工具")

    # 2. 定义两个可配置旋钮（命令行参数，带默认值）
    parser.add_argument("--errors", default="error_report.json", help="异常报告 JSON 文件路径")
    parser.add_argument("--output", default="urgent_notice.md", help="输出的催办单 Markdown 路径")

    # 3. 解析用户在终端输入的参数
    args = parser.parse_args()

    # 4. 把参数传给业务函数干活（这行有 1 处暗坑，请核对上面的参数名并修复）
    generate_urgent_notice(args.errors, args.output)


if __name__ == "__main__":
    main()