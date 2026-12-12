# test_api.py —— FastAPI 后端接口自动化测试
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from api_server import app


class TestWMSApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        cls.client.close()

    def test_health_check(self):
        """测试1：探活接口应返回 200，且 status 为 ok"""
        resp = self.client.get("/health")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "ok")

    def test_query_errors(self):
        """测试2：查询供应商异常，返回的 count 应等于明细条数"""
        resp = self.client.get("/errors", params={"supplier": "华东包装"})
        self.assertEqual(resp.status_code, 200)

        data = resp.json()
        self.assertEqual(data["supplier"], "华东包装")
        self.assertEqual(data["count"], len(data["items"]))

    def test_ask_sop_invalid_top_k(self):
        """测试3：top_k 越界时，请求应被拦截并返回 422"""
        resp = self.client.post(
            "/ask-sop",
            json={"question": "货损怎么赔", "top_k": 999},
        )
        self.assertEqual(resp.status_code, 422)
    def test_agent_invalid_max_steps(self):
        """测试4：传入越界参数 max_steps=99 时，Pydantic 应直接返回 422 拦截（0 Token）"""
        resp = self.client.post(
            "/agent",
            json={"question": "查华东包装历史错账", "max_steps": 99},
        )
        self.assertEqual(resp.status_code, 422) 

    @patch("api_server.ask_sop")
    def test_ask_sop_success_mocked(self, mock_ask):
        """测试5：用替身演员模拟 AI 正常返回，0 Token 验证接口返回 200 与正确结构"""
        mock_ask.return_value = {
            "question": "货损800找谁批",
            "answer": "模拟回答：需双签审批 [#3]",
            "blocked": False,
            "best_score": 0.45,
            "sources": [3],
            "embed_tokens": 10,
            "chat_tokens": 100,
        }
        resp = self.client.post("/ask-sop", json={"question": "货损800找谁批"})
        self.assertEqual(resp.status_code, 200)
        self.assertIn("双签审批", resp.json()["answer"])

    # 下面这行 @patch 故意埋了 1 处面试高频暗坑：打在了“定义处”而不是“使用处”，导致替身不生效！
    @patch("api_server.ask_sop")
    def test_ask_sop_upstream_error_returns_503(self, mock_ask):
        """测试6：用替身演员模拟 OpenAI 断网，验证后端能优雅拦截并返回 503"""
        mock_ask.side_effect = RuntimeError("模拟代理节点断线")
        resp = self.client.post("/ask-sop", json={"question": "货损800找谁批"})
        self.assertEqual(resp.status_code, 503)
        self.assertIn("外部 AI 服务暂时不可用", resp.json()["detail"])   

    @patch("api_server.ask_sop_stream")
    def test_ask_sop_stream_mocked(self, mock_stream):
        """测试7：用替身演员模拟 SSE 流式吐字，0 Token 验证响应头与 [DONE] 结束标志"""
        mock_stream.return_value = iter(["第5条", "重点抽检"])
        resp = self.client.post("/ask-sop/stream", json={"question": "测试流式结束"})
        self.assertEqual(resp.status_code, 200)
        self.assertIn("text/event-stream", resp.headers.get("content-type", ""))
        self.assertIn("第5条", resp.text)
        self.assertIn("[DONE]", resp.text)     


if __name__ == "__main__":
    unittest.main()
