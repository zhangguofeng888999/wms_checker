# eval_rag.py —— RAG 自动化评测脚本（量化评估 Hit@2 检索命中率与阈值边界）
from rag_search import search_sop

# 6 道标准评测集：4 道库内真题 + 2 道库外拒答陷阱题
EVAL_DATASET = [
    {"question": "东西摔坏赔800块找谁批？", "in_scope": True, "expected_keyword": "双签审批"},
    {"question": "发现重复条码怎么处理，多久联系厂家？", "in_scope": True, "expected_keyword": "2小时"},
    {"question": "高优先级异常供应商最晚几小时回复？", "in_scope": True, "expected_keyword": "4小时"},
    {"question": "外部AI断网欠费了还能算账吗？", "in_scope": True, "expected_keyword": "--no-ai"},
    {"question": "仓库保安夜班餐补多少钱？", "in_scope": False, "expected_keyword": ""},
    {"question": "公司今年年终奖发几个月工资？", "in_scope": False, "expected_keyword": ""},
]


def run_eval(top_k=2, min_score=0.25):
    in_scope_total = 0
    in_scope_hits = 0
    out_scope_total = 0
    out_scope_blocked = 0
    total_tokens = 0

    print(f"=== 开始运行 RAG 自动化评测（top_k={top_k}, min_score={min_score}）===\n")

    for idx, case in enumerate(EVAL_DATASET, start=1):
        q = case["question"]
        hits, tokens = search_sop(q, top_k=top_k)
        total_tokens += tokens
        best_score = hits[0][0]

        if case["in_scope"]:
            in_scope_total += 1
            # 把 Top-2 检索出的原文拼在一起，检查是否包含目标关键词（此处有 1 处暗坑：只看了第 2 名，漏了第 1 名！）
            combined_text = hits[0][1]["text"]
            passed = (best_score >= min_score) and (case["expected_keyword"] in combined_text)
            if passed:
                in_scope_hits += 1
            tag = "PASS" if passed else "FAIL"
            print(f"[{tag}] 库内题#{idx}｜最高分 {best_score:.4f}｜期望词 '{case['expected_keyword']}'｜{q}")
        else:
            out_scope_total += 1
            # 库外题应该被阈值拦住（最高分低于 min_score 才算拦住）
            blocked = best_score < min_score
            if blocked:
                out_scope_blocked += 1
            tag = "PASS" if blocked else "LEAK(漏放)"
            print(f"[{tag}] 库外题#{idx}｜最高分 {best_score:.4f}｜{q}")

    print("\n=== 评测汇总 ===")
    print(f"库内检索命中率 (Hit@{top_k})：{in_scope_hits}/{in_scope_total} ({in_scope_hits / in_scope_total * 100:.1f}%)")
    print(f"库外阈值拦截率：{out_scope_blocked}/{out_scope_total} ({out_scope_blocked / out_scope_total * 100:.1f}%)")
    print(f"本次评测总计消耗 Embedding：{total_tokens} tokens")


if __name__ == "__main__":
    run_eval(top_k=2, min_score=0.25)