import streamlit_authenticator as stauth

# Hash passwords individually
hashed_password1 = stauth.Hasher.hash('abc123')
hashed_password2 = stauth.Hasher.hash('def456')

print("Your hashed passwords are:")
print("Password 1 (jsmith):", hashed_password1)
print("Password 2 (rbriggs):", hashed_password2)