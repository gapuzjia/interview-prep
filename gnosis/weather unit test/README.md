# 🌦️ Interview Practice Project — WeatherClient

This is a mock interview exercise. It mirrors the format you'll face in your real interview.

---

## Setup

```bash
pip install requests pytest
```

## Run the tests

```bash
cd practice_project
pytest test_weather_client.py -v
```

You'll see some tests **pass** and some **fail**.

---

## Your Task

Open `weather_client.py` and fix the bugs so all tests pass.  
**Do not modify `test_weather_client.py`.**

There are **3 bugs** hidden in `weather_client.py`, each in a different method.  
The failing test names will point you to where to look.

---

## Tips (mirroring real interview conditions)

- Read the test names carefully — they describe exactly what's expected
- Look at what data the mock response returns vs. what the code tries to access
- Talk through your reasoning out loud as you work (practice this!)
- Use Claude/ChatGPT only to look up syntax — try to find the bugs yourself first

---

## Hints (only peek if stuck!)

<details>
<summary>Hint 1 — get_current_weather</summary>
Look at the mock response structure. What key holds the city name?
</details>

<details>
<summary>Hint 2 — get_forecast</summary>
Read the validation condition carefully. When should it raise vs. not raise?
</details>

<details>
<summary>Hint 3 — celsius_to_fahrenheit</summary>
Double-check the formula. Is it + 32 or - 32?
</details>
