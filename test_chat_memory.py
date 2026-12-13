import unittest
from chat_memory import SessionMemory


class TestSessionMemory(unittest.TestCase):

    def test_sliding_window_keeps_latest_turns(self):
        """测试1：窗口上限2轮，只保留最新4条消息"""

        mem = SessionMemory(max_turns=2)

        mem.add_turn("u1", "问1", "答1")
        mem.add_turn("u1", "问2", "答2")
        mem.add_turn("u1", "问3", "答3")

        msgs = mem.get_messages("u1")

        self.assertEqual(len(msgs), 4)
        self.assertEqual(msgs[0]["content"], "问2")
        self.assertEqual(msgs[-1]["content"], "答3")

    def test_multi_user_isolation(self):
        """测试2：不同用户会话隔离"""

        mem = SessionMemory(max_turns=3)

        mem.add_turn("zhangsan", "张三问", "张三答")
        mem.add_turn("lisi", "李四问", "李四答")

        mem.clear("zhangsan")

        # 张三的记录应该被清空
        self.assertEqual(len(mem.get_messages("zhangsan")), 0)

        # 李四的记录必须完整保留
        self.assertEqual(len(mem.get_messages("lisi")), 2)

        self.assertEqual(
            mem.get_messages("lisi")[0]["content"], "李四问"
        )


if __name__ == "__main__":
    unittest.main()