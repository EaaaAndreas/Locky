#!/usr/bin/env python3
"""
Modultest — tester individuelle funktioner isoleret uden HTTP, database eller MQTT.

Kør fra projektets rodmappe:
  cd backend && python ../test_modules.py
  (skal køres fra backend/ så imports virker)
"""
import sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))
os.environ.setdefault("JWT_SECRET_KEY", "test-jwt-secret")
os.environ.setdefault("SECRET_KEY",     "test-aes-secret")

from generate_token import generate_jwt_token, verify_jwt_token
from encryption import _encrypt_data, _decrypt_data
import datetime

PAUSE = 1
results = []

def sep(titel):
    print()
    print("─" * 60)
    print(f"  {titel}")
    print("─" * 60)

def tjek(nr, beskrivelse, forventet, faktisk, ok):
    symbol = "✓" if ok else "✗"
    status = "BESTÅET" if ok else "FEJLET"
    print(f"  {symbol} Test {nr}: {beskrivelse}")
    print(f"    Forventet: {forventet}")
    print(f"    Faktisk:   {faktisk}")
    print(f"    Status:    {status}")
    results.append((nr, beskrivelse, forventet, str(faktisk), status))
    time.sleep(PAUSE)


print()
print("=" * 60)
print("  Locky — Modultest")
print("  JWT-generering, validering og AES-kryptering")
print("=" * 60)


# ── JWT ───────────────────────────────────────────────────────────────────────
sep("JWT — generate_jwt_token() og verify_jwt_token()")

# Test 1
token = generate_jwt_token(email="bruger@test.dk", locker_nr="01")
tjek(1, "generate_jwt_token() returnerer en string",
     "str", type(token).__name__, isinstance(token, str))

# Test 2
payload = verify_jwt_token(token)
tjek(2, "verify_jwt_token() med gyldigt token → payload-dict",
     "dict", type(payload).__name__ if payload else None, isinstance(payload, dict))

# Test 3
korrekt_locker = payload.get("locker_nr") == "01" if payload else False
tjek(3, "Payload indeholder korrekt locker_nr",
     "01", payload.get("locker_nr") if payload else None, korrekt_locker)

# Test 4
korrekt_email = payload.get("email") == "bruger@test.dk" if payload else False
tjek(4, "Payload indeholder korrekt email",
     "bruger@test.dk", payload.get("email") if payload else None, korrekt_email)

# Test 5 — manipuleret token
manipuleret = token[:-5] + "XXXXX"
result = verify_jwt_token(manipuleret)
tjek(5, "verify_jwt_token() med manipuleret token → None",
     "None", result, result is None)

# Test 6 — forkert nøgle
os.environ["JWT_SECRET_KEY"] = "forkert-nogle"
result = verify_jwt_token(token)
os.environ["JWT_SECRET_KEY"] = "test-jwt-secret"
tjek(6, "verify_jwt_token() med forkert JWT-nøgle → None",
     "None", result, result is None)

# Test 7 — udløbet token
udloebet = generate_jwt_token(
    email="bruger@test.dk",
    locker_nr="01",
    expires_delta=datetime.timedelta(seconds=-1)
)
result = verify_jwt_token(udloebet)
tjek(7, "verify_jwt_token() med udløbet token → None",
     "None", result, result is None)


# ── AES-kryptering ────────────────────────────────────────────────────────────
sep("AES — _encrypt_data() og _decrypt_data()")

# Test 8
original = "dette er en teststreng"
krypteret = _encrypt_data(original)
tjek(8, "_encrypt_data() returnerer en string",
     "str", type(krypteret).__name__, isinstance(krypteret, str))

# Test 9
dekrypteret = _decrypt_data(krypteret)
tjek(9, "_decrypt_data() gendanner original streng",
     original, dekrypteret, dekrypteret == original)

# Test 10
krypteret2 = _encrypt_data(original)
tjek(10, "To krypteringer af samme streng giver forskelligt output (tilfældig IV)",
     "forskelligt output", "✓" if krypteret != krypteret2 else "✗ ens output",
     krypteret != krypteret2)

# Test 11
tjek(11, "Krypteret output ligner ikke originalen (er ikke læsbar)",
     "original ikke synlig", "✓" if original not in krypteret else "✗ synlig",
     original not in krypteret)


# ── Resultatoversigt ──────────────────────────────────────────────────────────
print()
print("=" * 60)
print("  Resultatoversigt")
print("=" * 60)
print(f"  {'Nr':<4} {'Test':<42} {'Status'}")
print(f"  {'─'*4} {'─'*42} {'─'*8}")
for nr, beskrivelse, _, _, status in results:
    symbol = "✓" if status == "BESTÅET" else "✗"
    print(f"  {nr:<4} {beskrivelse:<42} {symbol} {status}")

bestaaet = sum(1 for r in results if r[4] == "BESTÅET")
print()
print(f"  {bestaaet}/{len(results)} tests bestået")
print("=" * 60)
print()
