from werkzeug.security import generate_password_hash

# The password you want to hash
password = '1234'

# Generate the hash
hashed_password = generate_password_hash(password)

# Print the hashed password
print(hashed_password)
