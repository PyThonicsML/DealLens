from slowapi import Limiter
from slowapi.util import get_remote_address

# Creates an instance of the rate limiter using the incoming remote address
limiter = Limiter(key_func=get_remote_address)
