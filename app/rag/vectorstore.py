import chromadb
from langchain_chroma import Chroma
from app.config import settings

def get_vectorstore(embeddings): #获得向量存储的东西
    client=chromadb.HttpClient(host=settings.chroma_host, port=settings.chroma_port)
    #client表示获得一个指向chromadb的连接
    return Chroma(
        client=client,
        collection_name=settings.collection_name,
        embedding_function=embeddings
    )
