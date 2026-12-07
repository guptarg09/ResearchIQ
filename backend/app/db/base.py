# Why do we need Base?
# --Base is the parent class for our SQLAlchemy models.

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass




# why we created base.py?

# base.py is created because SQLAlchemy needs a common foundation for all our database models.

# Think of it as the parent class / registry for our database models.

# Without Base

# Suppose we create:

# class User:
#     ...

# Python knows this is a normal Python class, but SQLAlchemy doesn't automatically know:

# "This class represents a database table."

# With Base

# We create:

# from sqlalchemy.orm import DeclarativeBase


# class Base(DeclarativeBase):
#     pass

# Now we can write:

# class User(Base):
#     __tablename__ = "users"

# The important part is:

# class User(Base):

# By inheriting from Base, SQLAlchemy knows that User is a mapped database model.