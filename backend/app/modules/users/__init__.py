from app.modules.users.models import User
from app.modules.users.repository import UserRepository
from app.modules.users.service import UserService

__all__ = ["User", "UserRepository", "UserService"]

# 1. This file acts as an API boundary for the 'users' module. It tells FastAPI: "If someone imports app.modules.users, this is what they get."
# 2. It exposes the public interface (models, repositories, services) while hiding internal implementation details.
# 3. It allows the module to be imported as a whole unit, making it easier to organize and manage code in larger applications.