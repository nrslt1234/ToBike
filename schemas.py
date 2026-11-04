from typing import List

from pydantic import BaseModel, Field, EmailStr


class RegBase(BaseModel):
    surname: str = Field()
    name: str = Field()
    middle_name: str = Field()
    email: EmailStr
    password: str = Field(min_length=5, max_length=40)
    phone: str = Field(min_length=10, max_length=20)

class RegistrationCreate(RegBase):
   pass
