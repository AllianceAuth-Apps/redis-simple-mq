from redis import Redis

from simple_mq import SimpleMQ

q = SimpleMQ(Redis(), name="my-queue")
q.enqueue("Hello, World!")
print(q.dequeue())  # Hello, World!
