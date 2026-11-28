from typing import List

from pydantic import BaseModel, Field, EmailStr


# Это для регистрации
class RegBase(BaseModel):
    surname: str = Field()
    name: str = Field()
    middle_name: str = Field()
    email: EmailStr
    password: str = Field(min_length=5, max_length=40)
    phone: str = Field(min_length=10, max_length=20)

class RegistrationCreate(RegBase):
   pass




# Это для авторизации
class LoginBase(BaseModel):
    email: EmailStr
    password: str = Field(min_length=5, max_length=40)
class LoginCreate(LoginBase):
   pass




# Это схема для того, когда забыли пароль личного кабинета
class Forgotpassword(BaseModel):
    email: str = Field()
class ForgotCreate(Forgotpassword):
   pass



# Для проверки код по email
class VerifyCode(BaseModel):
    email: str = Field()
    code: str = Field(min_length=6, max_length=6)
class VerifyCreate(VerifyCode):
    pass



# Для создания нового пароля
class NewPassword(BaseModel):
    email: str = Field()
    new_password: str = Field(min_length=8, max_length=40)
class NewCreate(NewPassword):
    pass





# Данная схема была создана дл работы с MiniO
class ProductCreate(BaseModel):
    title: str = Field(min_length=2, max_length=120)
    price: int = Field(ge=0)
    stock_qty: int = Field(default=0, ge=0)
    description: str = ""
    photo_key: str | None = None
    category_id: int