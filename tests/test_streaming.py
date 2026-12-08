import io
import unittest

import smart
import streaming

class StreamingTests(unittest.TestCase):
    def test_openai_compatible_stream(self):
        response = io.BytesIO(b'data: {"choices":[{"delta":{"content":"Hello"}}]}\n\ndata: {"choices":[{"delta":{"content":" world"},"finish_reason":"stop"}]}\n\ndata: [DONE]\n')
        deltas = []
        self.assertEqual(streaming.consume(response, False, deltas.append), "Hello world")
        self.assertEqual(deltas, ["Hello", " world"])

    def test_anthropic_stream(self):
        response = io.BytesIO(b'data: {"type":"content_block_delta","delta":{"type":"text_delta","text":"Hello"}}\n\ndata: {"type":"message_stop"}\n')
        self.assertEqual(streaming.consume(response, True, lambda _: None), "Hello")

    def test_incomplete_stream_rejected(self):
        response = io.BytesIO(b'data: {"choices":[{"delta":{"content":"Partial"}}]}\n')
        with self.assertRaises(smart.Unavailable):
            streaming.consume(response, False, lambda _: None)

    def test_length_or_error_rejected(self):
        for raw in [b'data: {"choices":[{"delta":{"content":"Partial"},"finish_reason":"length"}]}\n',
                    b'data: {"error":{"message":"provider error"}}\n']:
            with self.assertRaises(smart.Unavailable):
                streaming.consume(io.BytesIO(raw), False, lambda _: None)

if __name__ == "__main__":
    unittest.main()
