import uuid

from fastapi import APIRouter, Request, UploadFile
from sqlalchemy import select
from starlette.responses import HTMLResponse

from DataBase.session import SessionLocal
from app.deps import get_current_user
from app.templating import templates

router = APIRouter(tags=["minio"])



@router.get("/product/add", response_class=HTMLResponse)
def homes(request: Request):
    user = request.session.get("user")
    if user is None:
        return templates.TemplateResponse("authorization.html", {"request": request})
    client_id = user.get("client_id")
    user = get_current_user(client_id)

    if user["is_admin"] == True:

        with SessionLocal() as session:
            stmt = select(Category)
            categories = session.execute(stmt).scalars().all()



        return templates.TemplateResponse("add_products_form.html", {"request": request, "categories" : categories})

    else:
        return templates.TemplateResponse("personalaccount.html", {"request": request, "user": user})



@router.post("/upload/photo")
async def homes(file: UploadFile = File(...)):
    object_key = f"products/{uuid.uuid4().hex}.jpg"

    content = await file.read()


    data = io.BytesIO(content)

    client.put_object(
        bucket,
        object_key,
        data=data,
        length = len(content),
        content_type=file.content_type
    )

    return {"object_key": object_key}

@router.post("/upload/products")
def create_product(product: ProductCreate):
    with SessionLocal() as session:

        new_product = Products(name=product.name, price=product.price,availability=product.availability,description=product.description, photo=product.photo,category_id=product.category_id,)


        session.add(new_product)
        session.commit()


        return {"status": True}
