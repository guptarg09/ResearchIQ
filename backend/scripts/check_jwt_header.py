import base64
import json
from getpass import getpass

token = getpass("Paste your Supabase access token: ").strip()

if token.startswith("Bearer "):
    token = token[7:].strip()

parts = token.split(".")

if len(parts) != 3:
    print("ERROR: Invalid JWT format. Expected three dot-separated parts.")
    raise SystemExit(1)

try:
    header = parts[0]
    header += "=" * (-len(header) % 4)

    decoded = base64.urlsafe_b64decode(header)
    header_data = json.loads(decoded)

    print("\nDecoded JWT Header:")
    print(json.dumps(header_data, indent=4))

except Exception as error:
    print(f"ERROR: {type(error).__name__}: {error}")

