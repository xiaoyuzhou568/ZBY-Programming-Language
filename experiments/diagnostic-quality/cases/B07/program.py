print("before")
from dataclasses import dataclass

@dataclass
class Student:
    name: str

item = Student("Ada")
print(item.nmae)
