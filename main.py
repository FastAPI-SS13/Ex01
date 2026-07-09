from fastapi import FastAPI, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from datetime import datetime, timezone

from database import get_db
from models import MenuItem
from schema import MenuItemCreate, MenuItemUpdate, MenuItemResponse

app = FastAPI()

def build_response(status_code: int, message: str, path: str, error: str = None, data=None):
    content = {
        "statusCode": status_code,
        "message": message,
        "error": error,
        "data": data,
        "path": path,
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    }
    return JSONResponse(status_code=status_code, content=content)

@app.post("/menu-items")
def create_menu_item(item: MenuItemCreate, request: Request, db: Session = Depends(get_db)):
    try:
        db_item = MenuItem(**item.model_dump())
        db.add(db_item)
        db.commit()
        db.refresh(db_item)
        data = MenuItemResponse.model_validate(db_item).model_dump()
        return build_response(201, "Thêm món ăn thành công", request.url.path, data=data)
    except IntegrityError:
        db.rollback()
        return build_response(400, "Mã món ăn đã tồn tại", request.url.path, error="Bad Request")
    except Exception as e:
        db.rollback()
        return build_response(500, "Lỗi hệ thống", request.url.path, error=str(e))

@app.get("/menu-items")
def get_menu_items(request: Request, db: Session = Depends(get_db)):
    items = db.query(MenuItem).all()
    data = [MenuItemResponse.model_validate(i).model_dump() for i in items]
    return build_response(200, "Lấy danh sách món ăn thành công", request.url.path, data=data)

@app.get("/menu-items/{item_id}")
def get_menu_item(item_id: int, request: Request, db: Session = Depends(get_db)):
    item = db.query(MenuItem).filter(MenuItem.id == item_id).first()
    if not item:
        return build_response(404, "Menu item not found", request.url.path, error="Not Found")
    data = MenuItemResponse.model_validate(item).model_dump()
    return build_response(200, "Lấy thông tin món ăn thành công", request.url.path, data=data)

@app.put("/menu-items/{item_id}")
def update_menu_item(item_id: int, item_update: MenuItemUpdate, request: Request, db: Session = Depends(get_db)):
    try:
        db_item = db.query(MenuItem).filter(MenuItem.id == item_id).first()
        if not db_item:
            return build_response(404, "Menu item not found", request.url.path, error="Not Found")

        update_data = item_update.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(db_item, key, value)

        db.commit()
        db.refresh(db_item)
        data = MenuItemResponse.model_validate(db_item).model_dump()
        return build_response(200, "Cập nhật món ăn thành công", request.url.path, data=data)
    except IntegrityError:
        db.rollback()
        return build_response(400, "Mã món ăn đã tồn tại", request.url.path, error="Bad Request")
    except Exception as e:
        db.rollback()
        return build_response(500, "Lỗi hệ thống", request.url.path, error=str(e))

@app.delete("/menu-items/{item_id}")
def delete_menu_item(item_id: int, request: Request, db: Session = Depends(get_db)):
    try:
        db_item = db.query(MenuItem).filter(MenuItem.id == item_id).first()
        if not db_item:
            return build_response(404, "Menu item not found", request.url.path, error="Not Found")

        db.delete(db_item)
        db.commit()
        return build_response(200, "Xóa món ăn thành công", request.url.path)
    except Exception as e:
        db.rollback()
        return build_response(500, "Lỗi hệ thống", request.url.path, error=str(e))