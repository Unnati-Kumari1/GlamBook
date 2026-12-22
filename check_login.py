from auth import login_user

email = input("Enter email: ").strip()
password = input("Enter password: ")

user = login_user(email, password)

if user:
    print("\nLOGIN SUCCESSFUL")
    print("Name:", user["name"])
    print("Role:", user["role"])
    print("User ID:", user["id"])
else:
    print("\nLOGIN FAILED")
    print("Password does not match or user was not found.")
