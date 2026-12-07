import unittest
from unittest.mock import patch

from redis import Redis
from redis.client import Pipeline

from simple_mq import SimpleMQ


class TestPQueue(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.conn = Redis()
        cls.q = SimpleMQ(cls.conn)

    def setUp(self):
        self.q.clear()

    def test_create_queue_with_custom_name(self):
        q = SimpleMQ(self.conn, "my_own_name")
        self.assertEqual(q.name, "my_own_name")

    def test_init_with_wrong_conn_type(self):
        with self.assertRaises(TypeError):
            SimpleMQ("xxx", "yyy")  # type: ignore

    def test_empty_queue_returns_none(self):
        self.assertIsNone(self.q.dequeue())

    def test_empty_queue_has_length_0(self):
        self.assertEqual(self.q.size(), 0)

    def test_queue_dequeue_one_empty(self):
        x = "precious"
        self.assertEqual(self.q.enqueue(x), 1)
        self.assertEqual(self.q.size(), 1)
        y = self.q.dequeue()
        self.assertEqual(x, y)

    def test_enqueue_many(self):
        self.assertEqual(self.q.enqueue("dummy_100"), 1)
        self.assertEqual(self.q.enqueue("dummy_101"), 2)
        self.assertEqual(self.q.enqueue("dummy_102"), 3)
        self.assertEqual(self.q.size(), 3)

    def test_queue_dequeue_many(self):
        x_list = ["apple", "kiwi", "lemon"]
        for x in x_list:
            self.q.enqueue(x)
        self.assertEqual(self.q.size(), len(x_list))

        y_list = []
        while True:
            y = self.q.dequeue()
            if y is not None:
                y_list.append(y)
            else:
                break

        self.assertListEqual(x_list, y_list)

    def test_enqueue_bulk(self):
        x_list = ["apple", "kiwi", "lemon"]
        self.q.enqueue_bulk(x_list)

        y_list = []
        while True:
            y = self.q.dequeue()
            if y is not None:
                y_list.append(y)
            else:
                break

        self.assertListEqual(x_list, y_list)

    def test_dequeue_bulk_normal(self):
        x_list = ["apple", "kiwi", "lemon"]
        self.q.enqueue_bulk(x_list)
        y_list = self.q.dequeue_bulk()
        self.assertListEqual(x_list, y_list)

    def test_dequeue_bulk_empty_queue(self):
        self.assertListEqual(self.q.dequeue_bulk(), [])

    def test_dequeue_bulk_limited(self):
        x_list = ["apple", "kiwi", "lemon"]
        self.q.enqueue_bulk(x_list)
        y_list = self.q.dequeue_bulk(2)
        self.assertListEqual(x_list[:2], y_list)

    def test_dequeue_bulk_error(self):
        x_list = ["apple", "kiwi", "lemon"]
        self.q.enqueue_bulk(x_list)
        with self.assertRaises(ValueError):
            self.q.dequeue_bulk(-1)

    def test_clear_full_queue(self):
        self.q.enqueue("dummy_100")
        self.q.enqueue("dummy_100")
        self.assertEqual(self.q.size(), 2)

        result = self.q.clear()

        self.assertEqual(result, 2)
        self.assertEqual(self.q.size(), 0)

    def test_clear_empty_queue(self):
        self.assertEqual(self.q.size(), 0)

        result = self.q.clear()

        self.assertEqual(result, 0)


class TestBulk(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.conn = Redis()
        cls.q = SimpleMQ(cls.conn)

    def setUp(self):
        self.q.clear()

    def test_enqueue_bulk_sends_one_command(self):
        # when
        with patch.object(
            self.conn, "execute_command", wraps=self.conn.execute_command
        ) as spy:
            result = self.q.enqueue_bulk(["apple", "kiwi", "lemon"])

        # then
        self.assertEqual(result, 3)
        self.assertEqual(spy.call_count, 1)
        self.assertListEqual(self.q.dequeue_bulk(), ["apple", "kiwi", "lemon"])

    def test_enqueue_bulk_empty_returns_none(self):
        # when
        result = self.q.enqueue_bulk([])

        # then
        self.assertIsNone(result)
        self.assertEqual(self.q.size(), 0)

    def test_dequeue_bulk_limited_sends_one_command(self):
        # given
        self.q.enqueue_bulk(["apple", "kiwi", "lemon"])

        # when
        with patch.object(
            self.conn, "execute_command", wraps=self.conn.execute_command
        ) as spy:
            result = self.q.dequeue_bulk(2)

        # then
        self.assertListEqual(result, ["apple", "kiwi"])
        self.assertEqual(spy.call_count, 1)
        self.assertEqual(self.q.size(), 1)

    def test_dequeue_bulk_all_in_one_round_trip(self):
        # given
        self.q.enqueue_bulk(["apple", "kiwi", "lemon"])

        # when
        with (
            patch.object(
                self.conn, "execute_command", wraps=self.conn.execute_command
            ) as command_spy,
            patch.object(
                Pipeline, "execute", autospec=True, side_effect=Pipeline.execute
            ) as pipeline_spy,
        ):
            result = self.q.dequeue_bulk()

        # then
        self.assertListEqual(result, ["apple", "kiwi", "lemon"])
        self.assertEqual(command_spy.call_count + pipeline_spy.call_count, 1)
        self.assertEqual(self.q.size(), 0)

    def test_dequeue_bulk_zero(self):
        # given
        self.q.enqueue_bulk(["apple"])

        # when
        result = self.q.dequeue_bulk(0)

        # then
        self.assertListEqual(result, [])
        self.assertEqual(self.q.size(), 1)


class TestDecodeResponses(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.q = SimpleMQ(Redis(decode_responses=True))

    def setUp(self):
        self.q.clear()

    def test_dequeue(self):
        # given
        self.q.enqueue("precious")

        # when
        result = self.q.dequeue()

        # then
        self.assertEqual(result, "precious")
        self.assertEqual(self.q.size(), 0)

    def test_dequeue_bulk(self):
        # given
        self.q.enqueue_bulk(["apple", "kiwi"])

        # when
        result = self.q.dequeue_bulk()

        # then
        self.assertListEqual(result, ["apple", "kiwi"])


if __name__ == "__main__":
    unittest.main()
