# chat_memory.py —— 多用户隔离的滑动窗口对话记忆管理器（0 Token，内含 1 处切片暗坑，请找出并修复）


class SessionMemory:
    """按 session_id 隔离不同用户的聊天记录，并只保留最近 max_turns 轮防 Token 爆炸"""

    def __init__(self, max_turns=3):
        self.max_turns = max_turns
        self._store = {}  # 结构：{"user_001": [{"role": "user", "content": ...}, ...]}

    def add_turn(self, session_id, user_msg, assistant_msg):
        """存入一轮完整对话（用户问 + AI答），并自动裁剪超出窗口的旧历史"""
        history = self._store.setdefault(session_id, [])
        history.append({"role": "user", "content": user_msg})
        history.append({"role": "assistant", "content": assistant_msg})

        max_messages = self.max_turns * 2
        if len(history) > max_messages:
            self._store[session_id] = history[len(history) - max_messages:]

    def get_messages(self, session_id):
        """取出某用户当前记忆窗口内的历史消息副本"""
        return list(self._store.get(session_id, []))

    def clear(self, session_id):
        """清空指定用户的历史记忆"""
        self._store.pop(session_id, None)


if __name__ == "__main__":
    mem = SessionMemory(max_turns=2)
    mem.add_turn("zhangsan", "第1问：华东包装错了哪几笔？", "第1答：错了A001和A003两笔。")
    mem.add_turn("zhangsan", "第2问：重复SKU几小时回复？", "第2答：2小时内回复。")
    mem.add_turn("zhangsan", "第3问：那普通格式错误呢？", "第3答：24小时内整改。")

    print("=== 张三当前记忆窗口（应只保留最新的第2、3轮，共4条消息） ===")
    for m in mem.get_messages("zhangsan"):
        print(f"  [{m['role']}] {m['content']}")