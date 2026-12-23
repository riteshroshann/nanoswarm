```python
# vault.py
BALANCES = {"ada": 120000, "ben": 35000, "cleo": 8000}


def balance(name):
    return BALANCES[name]


def change(name, amount):
    BALANCES[name] += amount
```

```python
# demo_vault.py
import vault

vault.change("cleo", 3000)
print(vault.balance("cleo"))
```

```python
# cashbook.py
import vault

MOVEMENTS = {"ada": [], "ben": [], "cleo": []}


def record(name, amount):
    vault.change(name, amount)
    MOVEMENTS[name].append(amount)


def history(name):
    return MOVEMENTS[name]
```

```python
# demo_cashbook.py
import cashbook
import vault

cashbook.record("ben", 2500)
cashbook.record("ben", -1000)
print(len(cashbook.history("ben")), vault.balance("ben"))
```

```python
# fees.py
def fee(amount):
    return max(amount * 2 // 100, 100)
```

```python
# demo_fees.py
import fees

print(fees.fee(8000))
```

```python
# transfers.py
import cashbook
import fees
import vault


def send(sender, receiver, amount):
    fee = fees.fee(amount)
    if vault.balance(sender) < amount + fee:
        return 0
    cashbook.record(sender, -amount)
    cashbook.record(sender, -fee)
    cashbook.record(receiver, amount)
    return amount + fee
```

```python
# demo_transfers.py
import transfers
import vault

transfers.send("ada", "ben", 10000)
print(vault.balance("ada"), vault.balance("ben"))
```

```python
# autopay.py
import transfers

MONTHLY = [(1, "ada", "cleo", 30000), (10, "ben", "ada", 4500), (20, "cleo", "ben", 12000)]


def run(day):
    return sum(transfers.send(sender, receiver, amount) for due, sender, receiver, amount in MONTHLY if due == day)
```

```python
# demo_autopay.py
import autopay

print(autopay.run(1))
```

```python
# savings.py
import cashbook
import vault


def pay_interest(name):
    interest = vault.balance(name) * 5 // 1000
    cashbook.record(name, interest)
    return interest
```

```python
# demo_savings.py
import savings
import vault

savings.pay_interest("ben")
print(vault.balance("ben"))
```

```python
# closing.py
import autopay
import savings


def close_month():
    for day in range(1, 31):
        autopay.run(day)
    for name in ["ada", "ben", "cleo"]:
        savings.pay_interest(name)
```

```python
# demo_closing.py
import closing
import vault

closing.close_month()
print(vault.balance("ada"), vault.balance("ben"), vault.balance("cleo"))
```

```python
# statements.py
import cashbook
import closing


def statement(name):
    closing.close_month()
    return cashbook.history(name)[-3:][::-1]
```

```python
# demo_statements.py
import statements

print(*statements.statement("cleo"))
```
