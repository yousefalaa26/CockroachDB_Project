
import concurrent.futures
import requests


BASE_URL = "http://127.0.0.1:8000"

ACCOUNT_ID = "b36a433c-0721-4399-97d9-f39ec679e53c"

NUMBER_OF_DEPOSITS = 20
DEPOSIT_AMOUNT = 10


def make_deposit():
    response = requests.post(
        f"{BASE_URL}/accounts/deposit",
        json={
            "account_id": ACCOUNT_ID,
            "amount": DEPOSIT_AMOUNT
        }
    )

    response.raise_for_status()
    return response.json()


def get_balance():
    response = requests.get(
        f"{BASE_URL}/accounts/{ACCOUNT_ID}/balance"
    )

    response.raise_for_status()
    return float(response.json()["balance"])


if __name__ == "__main__":

    initial_balance = get_balance()

    print("Initial balance:", initial_balance)
    print("Starting concurrent deposits...")

    with concurrent.futures.ThreadPoolExecutor(
        max_workers=20
    ) as executor:

        results = list(
            executor.map(
                lambda _: make_deposit(),
                range(NUMBER_OF_DEPOSITS)
            )
        )

    final_balance = get_balance()

    expected_balance = (
        initial_balance +
        NUMBER_OF_DEPOSITS * DEPOSIT_AMOUNT
    )

    print("Successful deposits:", len(results))
    print("Final balance:", final_balance)
    print("Expected balance:", expected_balance)

    if final_balance == expected_balance:
        print("TEST PASSED")
    else:
        print("TEST FAILED")
