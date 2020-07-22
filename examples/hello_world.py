from redis import Redis
from simplemq import SimpleMQ

conn = Redis()
q = SimpleMQ(conn, "example_queue")
q.enqueue("Hello, World!")
message = q.dequeue()
print(message)
