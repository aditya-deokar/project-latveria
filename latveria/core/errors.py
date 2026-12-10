"""Shared core errors."""


class Refused(Exception):
    """An operation the engine refuses to perform."""


class ContractError(Exception):
    """An adapter does not satisfy a core contract."""
