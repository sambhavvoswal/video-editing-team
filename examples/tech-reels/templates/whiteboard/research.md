# DD000 research: how passwords are actually stored

Sources:
1. OWASP Password Storage Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html
   - Order: Argon2id → scrypt → bcrypt (legacy) → PBKDF2 (FIPS).
   - Argon2id minimum: 19 MiB memory, 2 iterations, parallelism 1.
   - bcrypt: work factor ≥ 10, 72-byte input limit. PBKDF2-HMAC-SHA256: 600,000 iterations.
   - "Fast hashing algorithms such as SHA-256 are not suitable for password storage."
   - A unique salt per user defeats precomputed lookup / rainbow tables. Most libraries generate and store it for you.
2. hashcat v6.2.6 benchmark, RTX 4090 (Chick3nman): https://gist.github.com/Chick3nman/32e662a5bb63bc4f51b847bb422222fd
   - MD5 (mode 0): 164.1 GH/s. SHA2-256 (mode 1400): 21,975.5 MH/s.
   - bcrypt (mode 3200, 32 iterations = cost 5): 184.0 kH/s.
   - Ratio MD5 / bcrypt(cost 5) ≈ 890,000× (computed). At OWASP's cost 10 bcrypt is 32× slower again.

Numbers shown on screen:
- 164 billion / s (MD5) vs 184 thousand / s (bcrypt cost 5), one RTX 4090.
- SHA-256 hex digests computed locally (Python hashlib):
  - sha256("hunter2") = f52fbd32…26a3f6c7
  - sha256("k9Qz"+"hunter2") = eab8b693…926d9363
  - sha256("R2xb"+"hunter2") = 7884e5e1…4954d29d
  The salted SHA-256 rows are labelled as an illustration (real systems use Argon2id/bcrypt, which salt internally).
