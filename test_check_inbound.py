import unittest
from check_inbound import check_item

class TestCheckItem(unittest.TestCase):

    def test_valid_item(self):
        item = {"sku": "A001", "name": "纸箱", "qty": "10", "unit_price": "5.5", "supplier": "华东包装"}
        status, qty, info = check_item(item, set())
        self.assertEqual(status, "ok")
        self.assertEqual(qty, 10)
        self.assertEqual(info, 55.0)

    def test_duplicate_sku(self):
        item = {"sku": "A001", "name": "重复纸箱", "qty": "10", "unit_price": "5.0", "supplier": "华东包装"}
        status, qty, info = check_item(item, {"A001"})
        self.assertEqual(status, "error")
        self.assertEqual(qty, 0)
        self.assertIn("SKU 重复", info)

    def test_invalid_number(self):
        item = {"sku": "A002", "name": "剪刀", "qty": "abc", "unit_price": "12.0", "supplier": "晨光办公"}
        status, qty, _ = check_item(item, set())
        self.assertEqual(status, "error")
        self.assertEqual(qty, 0)

    def test_negative_qty(self):
        item = {"sku": "A005", "name": "笔记本", "qty": "-10", "unit_price": "5.0", "supplier": "得力文具"}
        status, qty, _ = check_item(item, set())
        self.assertEqual(status, "error")
        self.assertEqual(qty, 0)

    def test_zero_price(self):
        item = {"sku": "A006", "name": "铅笔", "qty": "10", "unit_price": "0", "supplier": "得力文具"}
        status, qty, _ = check_item(item, set())
        self.assertEqual(status, "error")
        self.assertEqual(qty, 0)
        
if __name__ == "__main__":
    unittest.main()