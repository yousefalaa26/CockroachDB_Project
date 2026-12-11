
import concurrent.futures
import requests
import uuid
from decimal import Decimal

BASE_URL = "http://127.0.0.1:8000"

FROM_ACCOUNT = "630e7891-8de1-452f-958d-271f02123d9d"
TO_ACCOUNT = "91213b81-11b9-4440-bed2-fbb248ff00db"
USER_ID = "00000000-0000-4000-8000-000000000001"

NUMBER_OF_TRANSFERS = 20
TRANSFER_AMOUNT = 10


def make_transfer(index):
    response = requests.post(
        f"{BASE_URL}/transactions/transfer",
        json={
            "user_id": USER_ID,
            "from_account_id": FROM_ACCOUNT,
            "to_account_id": TO_ACCOUNT,
            "amount": TRANSFER_AMOUNT,
            "currency": "EGP",
            "description": f"Concurrent test transfer {index}",
            "idempotency_key": f"concurrent-{uuid.uuid4()}"
        },
        timeout=60
    )

    response.raise_for_status()
    return response.json()


def get_balance(account_id):
    response = requests.get(
        f"{BASE_URL}/accounts/{account_id}/balance",
        timeout=30
    )
    response.raise_for_status()
    return Decimal(response.json()["balance"])


if __name__ == "__main__":
    print("Starting concurrent transfers...")

    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as executor:
        results = list(
            executor.map(make_transfer, range(NUMBER_OF_TRANSFERS))
        )

    sender_balance = get_balance(FROM_ACCOUNT)
    receiver_balance = get_balance(TO_ACCOUNT)

    successful = len(results)
    unique_transactions = len({
        result["transaction_id"] for result in results
    })

    print("Successful transfers:", successful)
    print("Unique transactions:", unique_transactions)
    print("Sender balance:", sender_balance)
    print("Receiver balance:", receiver_balance)
    print("Total balance:", sender_balance + receiver_balance)

    if (
        successful == 20
        and unique_transactions == 20
        and sender_balance == Decimal("4300.0000")
        and receiver_balance == Decimal("1700.0000")
        and sender_balance + receiver_balance == Decimal("6000.0000")
    ):
        print("TEST PASSED")
    else:
        print("TEST FAILED")
