from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
import sqlite3 as sq
from pydantic import BaseModel
from typing import Optional

class QuoteModel(BaseModel):
	author : str
	quote : str
	
class PutModel(BaseModel):
	author : str
	quote : str
	id_ : int

class PatchModel(BaseModel):
	author : Optional[str] = None
	quote : Optional[str] = None
	id_ : int

def get_con():
	con = sq.connect("quotes.db")
	con.row_factory = sq.Row # <--- ВОТ ЭТА МАГИЯ ВЕРНУЛАСЬ
	return con

def get_db():
	con = get_con()
	try:
		yield con
	finally:
		con.close()

app = FastAPI()
templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")
	
@app.get("/", status_code=200)
def home():
	return {
		"status": 200,
		"endpoints": {
	"Эндпоинты": "get на /",
	"Случайная мудрость": "get на /random",
	"Вся мудрость": "get на /all",
	"Мудрость кого-то конкретного": "get на /search/by_author/автор",
	"Мудрость по отрывку": "get на /search/by_excerpt/отрывок",
	"Добавить свою мудрость": "post на /quote или /quote/add"
}
	}

@app.get("/coffee", status_code=418)
def get_coffee():
	return {"status": 418, "detail": "I'm a Teapot"}
	 
@app.get("/random", status_code=200)
def get_random(con = Depends(get_db)):
	cur = con.cursor()
	cur.execute("""SELECT * FROM quotes ORDER BY RANDOM() LIMIT 1""")
	data = cur.fetchone()
	if data:
  	  return {"status": 200, "quote": dict(data)}
	return {"status": 404, "quote": None}
	
@app.get("/search/by_author/{author_name}", status_code=200)
def get_by_author(author_name : str, con = Depends(get_db)):
	c = con.cursor()
	c.execute("""SELECT * FROM quotes WHERE author LIKE ?""", (f"%{author_name}%",))
	un = c.fetchall()
	if un:
		return {"status": 200, "quotes": [dict(row) for row in un]}
	else:
		return {"status": 404, "quotes": []}
	
@app.get("/search/by_excerpt/{snippet}", status_code=200)
def get_by_excerpt(snippet : str, con = Depends(get_db)):
	c = con.cursor()
	c.execute("""SELECT * FROM quotes WHERE [quote] LIKE ?""", (f"%{snippet}%",))
	un = c.fetchall()
	if un:
		return {"status": 200, "quotes": [dict(row) for row in un]}
	else:
		return {"status": 404, "quotes": []}

@app.get("/all", status_code=200)
def get_all(con = Depends(get_db)):
	cursor = con.cursor()
	cursor.execute("""SELECT * FROM quotes""")
	data = cursor.fetchall()
	quotes = [dict(row) for row in data]
	return {"status": 200, "quotes": quotes}

@app.post("/quote", status_code=201)
def create_quote(quote : QuoteModel, con = Depends(get_db)):
	cursor = con.cursor()
	cursor.execute("""INSERT INTO quotes (author, [quote]) VALUES (?, ?)""", (quote.author, quote.quote))
	con.commit()
	return {"status": 201, "detail": "Created"}
		
@app.post("/quote/add", status_code=201)
def create_quote_query(author : str, quote : str, con = Depends(get_db)):
	cursor = con.cursor()
	cursor.execute("""INSERT INTO quotes (author, [quote]) VALUES (?, ?)""", (author, quote))
	con.commit()
	return {"status": 201, "detail": "Created"}

@app.put("/quote", status_code=201)
def swap_quote_with(data : PutModel, con = Depends(get_db)):
	c = con.cursor()
	c.execute("""UPDATE quotes SET author = ?, [quote] = ? WHERE id_ = ?""", (data.author, data.quote, data.id_))
	if c.rowcount == 0:
		raise HTTPException(status_code=404, detail="Not Found")
	con.commit()
	return {"status": 200, "detail": "Done"}
	
@app.put("/quote/{id_}/replace", status_code=201)
def swap_quote_with_query(author : str, quote : str, id_ : int, con = Depends(get_db)):
	c = con.cursor()
	c.execute("""UPDATE quotes SET author = ?, [quote] = ? WHERE id_ = ?""", (author, quote, id_))
	if c.rowcount == 0:
		raise HTTPException(status_code=404, detail="Not Found")
	con.commit()
	return {"status": 200, "detail": "Done"}
	
@app.patch("/quote", status_code=201)
def edit_quote(data : PatchModel, con = Depends(get_db)):
	c = con.cursor()
	c.execute("""SELECT * FROM quotes WHERE id_ = ?""", (data.id_,))
	some = c.fetchone()
	if not some:
		raise HTTPException(status_code=404, detail="Not Found")
	if data.author:
		c.execute("""UPDATE quotes SET author = ? WHERE id_ = ?""", (data.author, data.id_))
	if data.quote:
		c.execute("""UPDATE quotes SET [quote] = ? WHERE id_ = ?""", (data.quote, data.id_))
	con.commit()
	return {"status": 201, "detail": "Done"}

@app.patch("/quote/{id_}/edit", status_code=201)
def edit_quote_with_query(id_ : int, author : str = None, quote : str = None, con = Depends(get_db)):
	c = con.cursor()
	c.execute("""SELECT * FROM quotes WHERE id_ = ?""", (id_,))
	some = c.fetchone()
	if not some:
		raise HTTPException(status_code=404, detail="Not Found")
	if author:
		c.execute("""UPDATE quotes SET author = ? WHERE id_ = ?""", (author, id_))
	if quote:
		c.execute("""UPDATE quotes SET [quote] = ? WHERE id_ = ?""", (quote, id_))
	con.commit()
	return {"status": 201, "detail": "Done"}
	
@app.delete("/quote", status_code=204)
def delete_quote(id_ : int, con = Depends(get_db)):
	c = con.cursor()
	c.execute("""DELETE FROM quotes WHERE id_ = ?""", (id_,))
	if c.rowcount == 0:
		raise HTTPException(status_code=404, detail="Not Found")
	con.commit()
	return {"status": 204, "detail": "No Content"}
	
@app.delete("/quote/{id_}", status_code=204)
def delete_quote_with_query(id_ : int, con = Depends(get_db)):
	c = con.cursor()
	c.execute("""DELETE FROM quotes WHERE id_ = ?""", (id_,))
	if c.rowcount == 0:
		raise HTTPException(status_code=404, detail="Not Found")
	con.commit()
	return {"status": 204, "detail": "No Content"}
	
@app.get("/web", status_code=200)
def realize(request : Request, con = Depends(get_db)):
	c = con.cursor()
	c.execute("""SELECT * FROM quotes""")
	quotes = [dict(row) for row in c.fetchall()]
	return templates.TemplateResponse(request=request, name="index.html", context={"quotes": quotes})
	
@app.get("/search", status_code=200)
def to_find(request : Request):
	return templates.TemplateResponse(request=request, name="find.html", context={})
