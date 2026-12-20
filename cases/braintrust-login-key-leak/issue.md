# Calling login() again with a different API key exposes both keys in the error message

If you call `login()` a second time with a different API key than the first call, the SDK raises an exception. The exception message contains both the new API key and the original one. These exceptions show up in logs, crash reports and terminals, so the secret keys can leak there.

Steps to reproduce:
1. Call `login()` with an API key.
2. Call `login()` again with a different API key, without forcing a re-login.
3. Read the message of the exception that is raised.

Expected: The api_key mismatch error should not include either API key value. It should still say that the re-login used a different api_key than the original, and that you can force a re-login by passing `force_login=True`.
