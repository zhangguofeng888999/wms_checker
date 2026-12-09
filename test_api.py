# test_api.py —— FastAPI 后端接口自动化测试
import unittest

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


if __name__ == "__main__":
    unittest.main()
