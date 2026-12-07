import json
import math
from typing import Any
from sqlalchemy import JSON, TypeDecorator
from sqlalchemy.engine import Dialect


class SafeVector(TypeDecorator):
    """
    Dual-dialect vector column type with strict runtime validation.

    Supported dialects:
      - 'postgresql': Maps to native pgvector.sqlalchemy.Vector(dim).
      - 'sqlite': Maps to JSON for in-memory unit and integration test isolation.

    Explicitly raises NotImplementedError for any other dialect.
    """

    impl = JSON
    cache_ok = True

    def __init__(self, dim: int = 1024):
        super().__init__()
        self.dim = dim

    def load_dialect_impl(self, dialect: Dialect):
        if dialect.name == "postgresql":
            from pgvector.sqlalchemy import Vector
            return dialect.type_descriptor(Vector(self.dim))
        elif dialect.name == "sqlite":
            return dialect.type_descriptor(JSON())
        else:
            raise NotImplementedError(
                f"SafeVector does not support database dialect '{dialect.name}'. "
                f"Only 'postgresql' and 'sqlite' are supported."
            )

    def _validate_vector(self, value: Any) -> list[float]:
        """
        Validates that value contains exactly dim finite numeric elements.
        Explicitly rejects booleans, NaN, Inf, overflow values, and non-numeric types.
        """
        if hasattr(value, "tolist"):
            value = value.tolist()

        if not isinstance(value, (list, tuple)):
            raise ValueError(
                f"Vector must be a list, tuple, or ndarray; got {type(value).__name__}"
            )

        if len(value) != self.dim:
            raise ValueError(
                f"Vector dimension mismatch: expected {self.dim}, got {len(value)}"
            )

        validated: list[float] = []
        for idx, item in enumerate(value):
            # In Python, bool is a subclass of int (isinstance(True, int) is True).
            # We must explicitly reject bool before validating int/float.
            if isinstance(item, bool):
                raise ValueError(
                    f"Vector element at index {idx} is a boolean, which is invalid for numeric vectors: {item!r}"
                )

            if not isinstance(item, (int, float)):
                raise ValueError(
                    f"Vector element at index {idx} has invalid non-numeric type {type(item).__name__}: {item!r}"
                )

            try:
                num = float(item)
            except (OverflowError, ValueError) as conv_err:
                raise ValueError(
                    f"Vector element at index {idx} overflowed or cannot be converted to float: {item!r} ({conv_err})"
                ) from conv_err

            if not math.isfinite(num):
                raise ValueError(
                    f"Vector element at index {idx} is non-finite (NaN or Inf): {num}"
                )

            validated.append(num)

        return validated

    def process_bind_param(self, value: Any, dialect: Dialect):
        if value is None:
            return None

        floats = self._validate_vector(value)

        if dialect.name == "postgresql":
            return floats
        elif dialect.name == "sqlite":
            return floats  # SQLAlchemy JSON serializer handles list[float]
        else:
            raise NotImplementedError(
                f"SafeVector does not support bind processing for dialect '{dialect.name}'"
            )

    def process_result_value(self, value: Any, dialect: Dialect) -> list[float] | None:
        if value is None:
            return None

        if dialect.name == "postgresql":
            if hasattr(value, "tolist"):
                return value.tolist()
            return [float(x) for x in value]
        elif dialect.name == "sqlite":
            if isinstance(value, str):
                parsed = json.loads(value)
            else:
                parsed = value
            return [float(x) for x in parsed]
        else:
            raise NotImplementedError(
                f"SafeVector does not support result processing for dialect '{dialect.name}'"
            )

