from typing import List

from pydantic import BaseModel, Field



class RegBase(BaseModel):
    first_name: str = Field()
    middle_name: str = Field()
    last_name: str = Field()
    email: str = Field()
    password: str = Field()
    phone_number: str = Field()

class Registrationclient(RegBase):
   pass
