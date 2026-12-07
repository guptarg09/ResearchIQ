import os
from getpass import getpass
from supabase import create_client

url = input("Enter Supabase Project URL: ").strip()
key = input("Enter Supabase Publishable Key: ").strip()

email = input("Enter test user email: ")
password = getpass("Enter test user password: ")

client = create_client(url, key)

try:
    response = client.auth.sign_in_with_password({
        "email": email,
        "password": password
    })

    if response.session:
        print("\nLogin successful!")
        print("\nAccess Token:")
        print(response.session.access_token)
    else:
        print("Login failed: No session returned.")

except Exception as error:
    print("\nLogin failed:", error)

