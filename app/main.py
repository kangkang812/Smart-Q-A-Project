from pathlib import Path
from typing import Optional

import uvicorn
from fastapi import FastAPI,UploadFile,File,Form,HTTPException
from pydantic import BaseModel

from app.config import settings
from app.deps import get_vs
from app.ingestion.loader import load_single_file, split_with_visibility, load_docs, split_docs, batch_chunks
from app.router_graph import router_graph
import time
import uuid
import chromadb
# 13. app/main.py（FastAPI）
from fastapi import FastAPI
from pydantic import BaseModel
from app.router_graph import router_graph
from fastapi.middleware.cors import CORSMiddleware
app = FastAPI(title="Enterprise KB Assistant")

app.add_middleware(                                     #CORS中间件  支持跨域
    CORSMiddleware,
    allow_origins=["*"],                                # 本地开发可以先全开，线上再收紧
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DATA_DOCS_DIR=Path("../data/docs")
SESSIONS:dict[str,dict]={}
DATA_DOCS_DIR.mkdir(parents=True,exist_ok=True)

class ChatReq(BaseModel):
    text: str
    user_role: str = "public"
    requester: str = "anonymous"
    mode:Optional[str]=None
    session_id : Optional[str]=None


class ChatResp(BaseModel):
    answer: str

@app.post("/chat", response_model=ChatResp)
def chat(req: ChatReq):
    payload = req.model_dump()
    sid = payload.get("session_id")

    if sid and sid in SESSIONS:
        prev = SESSIONS[sid]
        merged = {**prev, **payload}
        merged["text"] = payload.get("text")
        payload = merged

    out = router_graph.invoke(payload)

    if sid:
        SESSIONS[sid] = {**payload, **out}

    return {"answer": out["answer"]}



@app.post("/ingest")                                              #接收前端传过来的单个文件和表单参数
async def ingest(file:UploadFile=File(...),
                 visibility:str=Form("public"),
                 doc_id:Optional[str]=Form(None)):
    if not file.filename:                                         #file.filename 是 UploadFile的属性 返回上传的文件名
        raise HTTPException(status_code=400,detail="Empty filename")

    visibility = (visibility or "public").strip().lower()

    suffix = Path(file.filename).suffix
    safe_name = f"{int(time.time())}_{uuid.uuid4().hex}{suffix}"
    save_path = DATA_DOCS_DIR / safe_name

    content = await file.read()                                    #异步读取二进制文件
    if not content:
        raise HTTPException(status_code=400, detail="Empty file")

    save_path.write_bytes(content)                                 #将二进制文件写入制定的路径    文件会被写到本地但不会写入向量数据库

    docs = load_single_file(save_path)                             #处理单独文件
    if not docs:
        raise HTTPException(status_code=400, detail=f"Unsupported or empty file type: {suffix}")

    chunks = split_with_visibility(docs, visibility=visibility,doc_id=doc_id)

    vs = get_vs()
    for chunk in batch_chunks(docs, 64):
        vs.add_documents(chunk)
    return {
        "saved_as": str(save_path),
        "visibility": visibility,
        "doc_id": doc_id,
        "chunks": len(chunks),
    }

@app.post("/reindex")
def reindex(visibility_default:str = Form("public")):                                  #索引重建
    visibility_default = (visibility_default or "public").strip().lower()             #容错处理和格式标准化

    client=chromadb.HttpClient(host=settings.chroma_host,port = settings.chroma_port) #创建chromadb的HTTP客户端实例，远程连接chromadb服务
    #创建chromadb的HTTP客户端实例，远程连接chromadb服务
    try:
        client.delete_collection(settings.collection_name)                             #调用chroma客户端的删除集合的方法
    except Exception:
        print("=================删除chromadb报错了")
    client.get_or_create_collection(settings.collection_name)                          #创建或获取chroma客户端的集合，因为上一步是删除，索引这一步是重建

    vs = get_vs()                                                                      #返回了一个 LangChain chroma的实例 ，封装了原生客户端+函数+集合适配LangChain抽象接口，可直接和Langchain其他组件联动
    raw_docs = load_docs(str(DATA_DOCS_DIR))
    if not raw_docs:
        return {"chunks":0,"docs":0,"message":"No documents found in data/docs"}

    chunks = split_docs(raw_docs)
    for c in chunks:
        c.metadata = dict(c.metadata or {})
        c.metadata.setdefault("visibility",visibility_default)

    vs.add_documents(chunks)

    return {"docs":len(raw_docs),"chunks":len(chunks),"visibility":visibility_default}


@app.get("/")
def root():
    return {"status":"ok","docs": "/docs"}


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8002,)
