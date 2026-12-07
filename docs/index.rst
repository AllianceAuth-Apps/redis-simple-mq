===============
redis-simple-mq
===============

A simple, lightweight message queue for Redis.

`GitHub <https://github.com/AllianceAuth-Apps/redis-simple-mq>`_ · `Discord <https://discord.gg/zmh52wnfvM>`_

Quick start
===========

.. code-block:: sh

    pip install redis-simple-mq

Requires Redis 6.2 or later.

.. code-block:: python

    from redis import Redis
    from simple_mq import SimpleMQ

    q = SimpleMQ(Redis(), name="my-queue")
    q.enqueue("Hello, World!")
    print(q.dequeue())  # Hello, World!

See the :doc:`api` for all methods.

.. toctree::
   :maxdepth: 3

   api
