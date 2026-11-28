def safe_pop[T](stack: list[T]) -> T:
    if len(stack) == 0:
        raise ValueError("Incomplete expression")
    return stack.pop()
