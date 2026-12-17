
from locust import HttpUser, task, between

class BankingUser(HttpUser):
    wait_time = between(1, 2)

    @task(3)
    def check_database(self):
        self.client.get("/health/db", name="/health/db")

    @task(2)
    def check_account_balance(self):
        self.client.get(
            "/accounts/630e7891-8de1-452f-958d-271f02123d9d/balance",
            name="/accounts/{id}/balance"
        )

    @task(1)
    def check_api_health(self):
        self.client.get("/health", name="/health")
