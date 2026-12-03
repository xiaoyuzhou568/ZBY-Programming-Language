print("before")
from dataclasses import dataclass

@dataclass
class Student:
    name: str
    score: int

item = Student(name="Ada")
