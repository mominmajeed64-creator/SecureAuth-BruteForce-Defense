"""
Part A — Offline Hash Cracker
IS Project: Brute Force & Cryptographic Hash Cracking

Usage:
    python hash_cracker.py

This script:
1. Generates sample hashes (or load from file)
2. Identifies hash algorithm automatically
3. Cracks them using wordlist attack
"""

import hashlib

# ─────────────────────────────────────────────────────────────
#  Step 1: Sample passwords and their hashes
#  (These simulate the hashes given by your professor)
# ─────────────────────────────────────────────────────────────

ORIGINAL_PASSWORDS = [
    "password", "123456", "hello", "admin", "qwerty",
    "abc123", "letmein", "monkey", "dragon", "sunshine",
]

def generate_hashes():
    """Generate MD5, SHA1, SHA256 hashes for all passwords"""
    print("=" * 60)
    print("GENERATED HASHES (for report table)")
    print("=" * 60)

    md5_hashes    = []
    sha1_hashes   = []
    sha256_hashes = []

    for p in ORIGINAL_PASSWORDS:
        md5    = hashlib.md5(p.encode()).hexdigest()
        sha1   = hashlib.sha1(p.encode()).hexdigest()
        sha256 = hashlib.sha256(p.encode()).hexdigest()

        md5_hashes.append((md5, p))
        sha1_hashes.append((sha1, p))
        sha256_hashes.append((sha256, p))

        print(f"\nPassword : {p}")
        print(f"  MD5    : {md5}")
        print(f"  SHA-1  : {sha1}")
        print(f"  SHA-256: {sha256}")

    return md5_hashes, sha1_hashes, sha256_hashes


# ─────────────────────────────────────────────────────────────
#  Step 2: Identify Hash Algorithm by Length
# ─────────────────────────────────────────────────────────────

def identify_hash(hash_str):
    """Identify hash algorithm by character length"""
    length = len(hash_str)
    if length == 32:
        return "MD5"
    elif length == 40:
        return "SHA-1"
    elif length == 64:
        return "SHA-256"
    else:
        return "UNKNOWN"


# ─────────────────────────────────────────────────────────────
#  Step 3: Brute-Force Cracker (Wordlist Attack)
# ─────────────────────────────────────────────────────────────

# Common passwords wordlist
WORDLIST = [
    "password", "123456", "hello", "admin", "qwerty",
    "abc123", "letmein", "monkey", "dragon", "sunshine",
    "iloveyou", "welcome", "shadow", "master", "666666",
    "password1", "123456789", "12345678", "12345",
    "football", "baseball", "superman", "batman",
    "pass", "test", "guest", "root", "toor",
    "login", "secret", "changeme", "1234",
]

def crack_hash(target_hash, algorithm):
    """Try every word in wordlist against the target hash"""
    for word in WORDLIST:
        if algorithm == "MD5":
            computed = hashlib.md5(word.encode()).hexdigest()
        elif algorithm == "SHA-1":
            computed = hashlib.sha1(word.encode()).hexdigest()
        elif algorithm == "SHA-256":
            computed = hashlib.sha256(word.encode()).hexdigest()
        else:
            return None

        if computed == target_hash:
            return word
    return None  # Not found


# ─────────────────────────────────────────────────────────────
#  Step 4: Main — Crack All Hashes & Print Report Table
# ─────────────────────────────────────────────────────────────

def main():
    print("\n" + "=" * 70)
    print("  IS PROJECT — PART A: OFFLINE HASH CRACKING")
    print("=" * 70)

    # Generate hashes
    md5_hashes, sha1_hashes, sha256_hashes = generate_hashes()

    all_hashes = (
        [("MD5",     h, orig) for h, orig in md5_hashes] +
        [("SHA-1",   h, orig) for h, orig in sha1_hashes] +
        [("SHA-256", h, orig) for h, orig in sha256_hashes]
    )

    print("\n\n" + "=" * 70)
    print("  CRACKING RESULTS")
    print("=" * 70)
    print(f"\n{'#':<4} {'ALGORITHM':<10} {'HASH (truncated)':<35} {'CRACKED?':<10} {'PASSWORD'}")
    print("-" * 70)

    cracked_count = 0

    for i, (algo, hash_val, original) in enumerate(all_hashes, 1):
        identified_algo = identify_hash(hash_val)
        result = crack_hash(hash_val, identified_algo)

        if result:
            cracked_count += 1
            status   = "✅ YES"
            password = result
        else:
            status   = "❌ NO"
            password = "Not found"

        print(f"{i:<4} {algo:<10} {hash_val[:32]+'...':<35} {status:<10} {password}")

    print("\n" + "=" * 70)
    print(f"  SUMMARY: Cracked {cracked_count} / {len(all_hashes)} hashes")
    print("=" * 70)

    # Save full table to file for report
    with open("cracking_results.txt", "w") as f:
        f.write("IS PROJECT — PART A: HASH CRACKING RESULTS\n")
        f.write("=" * 80 + "\n\n")
        f.write(f"{'#':<4} {'ALGORITHM':<10} {'FULL HASH':<67} {'PASSWORD'}\n")
        f.write("-" * 100 + "\n")
        for i, (algo, hash_val, original) in enumerate(all_hashes, 1):
            result = crack_hash(hash_val, identify_hash(hash_val)) or "NOT FOUND"
            f.write(f"{i:<4} {algo:<10} {hash_val:<67} {result}\n")

    print("\n✅ Full results saved to: cracking_results.txt")
    print("   (Use this file for your project report table)\n")


if __name__ == "__main__":
    main()
