from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import ClassVar

from models import Tokens
from util import safe_pop


@dataclass(frozen=True, slots=True)
class Node(ABC):
    token: ClassVar[str]

    @property
    @abstractmethod
    def children(self) -> "tuple[Node, ...]":
        pass


@dataclass(frozen=True, slots=True)
class Var(Node):
    token: ClassVar[str] = "x"

    @property
    def children(self):
        return ()


@dataclass(frozen=True, slots=True)
class One(Node):
    token: ClassVar[str] = "1"

    @property
    def children(self):
        return ()


@dataclass(frozen=True, slots=True)
class Exp(Node):
    token: ClassVar[str] = "exp"
    arg: Node

    @property
    def children(self):
        return (self.arg,)


@dataclass(frozen=True, slots=True)
class Ln(Node):
    token: ClassVar[str] = "ln"
    arg: Node

    @property
    def children(self):
        return (self.arg,)


@dataclass(frozen=True, slots=True)
class Minus(Node):
    token: ClassVar[str] = "-"
    left: Node
    right: Node

    @property
    def children(self):
        return self.left, self.right


@dataclass(frozen=True, slots=True)
class Eml(Node):
    token: ClassVar[str] = "eml"
    left: Node
    right: Node

    @property
    def children(self):
        return self.left, self.right


def tokens_to_tree(tokens: Tokens) -> Node:
    stack: list[Node] = []

    for token in tokens:
        match token:
            case "x":
                stack.append(Var())
            case "1":
                stack.append(One())
            case "exp":
                stack.append(Exp(safe_pop(stack)))
            case "ln":
                stack.append(Ln(safe_pop(stack)))
            case "-":
                right = safe_pop(stack)
                left = safe_pop(stack)
                stack.append(Minus(left, right))
            case "eml":
                y = safe_pop(stack)
                x = safe_pop(stack)
                stack.append(Eml(x, y))

            case _:
                raise ValueError(f"unknown token: {token}")

    if len(stack) != 1:
        raise ValueError("Incomplete expression")

    return stack[0]


def tree_to_tokens(root: Node) -> Tokens:
    stack: list[Node] = [root]
    tokens: Tokens = []

    while stack:
        node = stack.pop()
        stack.extend(node.children)
        tokens.append(node.token)

    return tokens[::-1]
