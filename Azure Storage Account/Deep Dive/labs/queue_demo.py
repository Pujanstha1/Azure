"""Lab 8: Queue Storage demo with retries and a poison queue (Entra ID auth, no keys).

Prereqs: export SA=<account name>; az login; role "Storage Queue Data Contributor".
"""
import json
import os
import time

from azure.core.exceptions import ResourceExistsError
from azure.identity import DefaultAzureCredential
from azure.storage.queue import QueueClient

ACCOUNT = os.environ["SA"]
URL = f"https://{ACCOUNT}.queue.core.windows.net"
MAX_ATTEMPTS = 3
VISIBILITY_TIMEOUT = 5  # seconds (default is 30)

cred = DefaultAzureCredential()
orders = QueueClient(URL, queue_name="orders", credential=cred)
poison = QueueClient(URL, queue_name="orders-poison", credential=cred)

for q in (orders, poison):
    try:
        q.create_queue()
    except ResourceExistsError:
        pass

# 1) Producer: 4 good orders + 1 malformed message
for i in range(1, 5):
    orders.send_message(json.dumps({"orderId": i, "item": f"sku-{i}", "qty": i}))
orders.send_message("this-is-not-json")
print("sent 5 messages")


def process(content: str) -> None:
    """Pretend business logic. Must be idempotent (messages can be delivered twice)."""
    order = json.loads(content)  # raises on the malformed message
    print(f"  processed order {order['orderId']}")


# 2) Consumer loop: delete only after success; park poison messages
idle_rounds = 0
while idle_rounds < 2:
    got_any = False
    for msg in orders.receive_messages(messages_per_page=10, visibility_timeout=VISIBILITY_TIMEOUT):
        got_any = True
        print(f"received id={msg.id[:8]} dequeue_count={msg.dequeue_count}")
        try:
            process(msg.content)
            orders.delete_message(msg)
        except Exception as exc:  # noqa: BLE001 - demo
            if msg.dequeue_count >= MAX_ATTEMPTS:
                print(f"  giving up after {msg.dequeue_count} attempts -> poison queue ({exc.__class__.__name__})")
                poison.send_message(msg.content)
                orders.delete_message(msg)
            else:
                print(f"  failed ({exc.__class__.__name__}); will reappear after {VISIBILITY_TIMEOUT}s")
    idle_rounds = 0 if got_any else idle_rounds + 1
    time.sleep(VISIBILITY_TIMEOUT + 1)

print("poison queue length ~", poison.get_queue_properties().approximate_message_count)
