"""Single-process Locust workload: 70% balance, 20% transfers, 10% ledger."""
import json
from collections import deque
from pathlib import Path
from uuid import uuid4
from locust import HttpUser, task, between, events
from locust.exception import StopUser

MANIFEST = Path(__file__).resolve().parent / 'results' / 'accounts.json'
PASSWORD = 'BenchmarkOnly123!'
free_pairs = deque()

@events.test_start.add_listener
def load_accounts(environment, **kwargs):
    free_pairs.clear()
    free_pairs.extend(json.loads(MANIFEST.read_text(encoding='utf-8'))['pairs'])

class WalletUser(HttpUser):
    wait_time = between(0.5, 1.5)

    def on_start(self):
        self.pair = None
        if not free_pairs:
            raise StopUser('Not enough seeded wallet pairs')
        self.pair = free_pairs.popleft()
        self.headers = []
        self.side = 0
        for account in self.pair:
            with self.client.post('/api/v1/auth/login', json={'email':account['email'], 'password':PASSWORD}, name='setup/login', catch_response=True, timeout=15) as response:
                try:
                    if response.status_code != 200:
                        raise ValueError(f'Login status {response.status_code}')
                    token = response.json()['access_token']
                except (ValueError, KeyError, TypeError) as exc:
                    response.failure(str(exc))
                    raise StopUser()
                self.headers.append({'Authorization':f'Bearer {token}'})

    def on_stop(self):
        if self.pair is not None:
            free_pairs.append(self.pair)
            self.pair = None

    @task(7)
    def balance(self):
        wallet = self.pair[self.side]['wallet_id']
        with self.client.get(f'/api/v1/wallets/{wallet}/balance', headers=self.headers[self.side], name='GET balance', catch_response=True, timeout=10) as response:
            if response.status_code != 200:
                response.failure(f'Balance status {response.status_code}')
            else:
                try:
                    from decimal import Decimal
                    assert Decimal(response.json()['balance']) >= 0
                    assert response.json()['wallet_id'] == wallet
                except (ValueError, KeyError, TypeError, ArithmeticError, AssertionError):
                    response.failure('Invalid balance response')

    @task(2)
    def transfer(self):
        sender, receiver = self.pair[self.side], self.pair[1-self.side]
        payload = {'sender_wallet_id':sender['wallet_id'], 'receiver_wallet_id':receiver['wallet_id'], 'currency':'KZT', 'amount':'1.00'}
        headers = {**self.headers[self.side], 'Idempotency-Key':uuid4().hex}
        with self.client.post('/api/v1/transfers', json=payload, headers=headers, name='POST transfer', catch_response=True, timeout=10) as response:
            if response.status_code != 201:
                response.failure(f'Transfer status {response.status_code}')
            else:
                try:
                    assert response.json()['status'] == 'posted'
                    assert response.json()['sender_wallet_id'] == sender['wallet_id']
                    assert response.json()['receiver_wallet_id'] == receiver['wallet_id']
                except (ValueError, KeyError, TypeError, AssertionError):
                    response.failure('Invalid transfer response')
                else:
                    self.side = 1-self.side

    @task(1)
    def ledger(self):
        with self.client.get('/api/v1/ledger/entries', headers=self.headers[self.side], name='GET ledger', catch_response=True, timeout=10) as response:
            if response.status_code != 200:
                response.failure(f'Ledger status {response.status_code}')
            else:
                try:
                    assert isinstance(response.json(), list)
                except (ValueError, AssertionError):
                    response.failure('Invalid ledger response')
