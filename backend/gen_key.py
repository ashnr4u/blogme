import secrets
import string

# Generate a 32-character secure random string
def generate_secret_key(length=32):
    alphabet = string.ascii_letters + string.digits + string.punctuation
    return ''.join(secrets.choice(alphabet) for _ in range(length))

# Generate a 64-character key for extra security
def generate_strong_key(length=64):
    return secrets.token_urlsafe(length)

if __name__ == "__main__":
    print("Simple 32-char key:", generate_secret_key(32))
    print("\nStrong 64-char key:", generate_strong_key(64))
    print("\nURL-safe 64-char key:", secrets.token_urlsafe(64))