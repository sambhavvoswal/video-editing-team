# DD000 · Deep dives #00 · How passwords are actually stored (pilot / Series B style test)
Sources: research.md. VO: assets/vo/vo.txt (Kokoro am_michael 1.05×, 50.5 s). Total 52.1 s.

| t (s) | VO | Board |
|---|---|---|
| 0–3.1 | A good website never knows your password. So what does it store? | Sticky (frame 0): THE SITE NEVER KNEW YOUR PASSWORD. "So what does it store?" |
| 3.1–10 | A hash. hunter2 in, fixed scramble out. Same in, same out, no way back. | hunter2 → [hash()] → f52f… pipeline + notes |
| 10–17 | Everyone using hunter2 gets the same hash → rainbow tables. | users table, identical hashes circled red, RAINBOW TABLE sticky |
| 17–26.5 | Fix one: a salt. Unique per user, stored next to the hash. Tables useless. | salt column (blue), hashes rewrite, red strike through sticky |
| 26.5–37.8 | Fix two: slow. 164 billion MD5/s vs 184 thousand bcrypt/s. | full hatched bar vs a blue dot, ≈ 890,000× |
| 37.8–44.3 | Who uses this today? OWASP's first pick: Argon2id (memory-hard). | Argon2id, 19 MiB · 2 passes, then scrypt → bcrypt |
| 44.3–52.1 | Never store passwords. Store salted, slow hashes. Follow. | CTA + sticky teasing DD001 (Mon) |
