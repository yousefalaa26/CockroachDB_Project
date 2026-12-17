
import concurrent.futures
import requests
import uuid


BASE_URL = "http://127.0.0.1:8000"

USER_ID = "3e302fb4-92db-4d1a-ace0-425308d7e84a"

NUMBER_OF_ACCOUNTS = 20


def create_account(index):
    unique_number = f"TEST-{uuid.uuid4().hex[:12]}"

    response = requests.post(
        f"{BASE_URL}/accounts/",
        json={
            "user_id": USER_ID,
            "account_number": unique_number,
            "currency": "EGP",
            "opening_balance": 100
        }
    )

    response.raise_for_status()
    return response.json()


if __name__ == "__main__":

    print("Starting concurrent account insertions...")

    with concurrent.futures.ThreadPoolExecutor(
        max_workers=20
    ) as executor:

        results = list(
            executor.map(
                create_account,
                range(NUMBER_OF_ACCOUNTS)
            )
        )

    account_ids = [
        account["account_id"]
        for account in results
    ]

    account_numbers = [
        account["account_number"]
        for account in results
    ]

    print("Successful insertions:", len(results))
    print("Unique account IDs:", len(set(account_ids)))
    print("Unique account numbers:", len(set(account_numbers)))

    if (
        len(results) == NUMBER_OF_ACCOUNTS
        and len(set(account_ids)) == NUMBER_OF_ACCOUNTS
        and len(set(account_numbers)) == NUMBER_OF_ACCOUNTS
    ):
        print("TEST PASSED")
    else:
        print("TEST FAILED")
