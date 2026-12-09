import asyncio

from pwdlib import PasswordHash

# Argon2id with the library's recommended parameters; the salt is stored inside the hash.
_password_hasher = PasswordHash.recommended()


async def hash_password(password: str) -> str:
    # Hashing is deliberately slow (CPU-bound); run it in a thread so the event loop stays free.
    return await asyncio.to_thread(_password_hasher.hash, password)
