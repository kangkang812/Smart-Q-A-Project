from pathlib import Path
from typing import List
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader
import docx
from app.config import settings

def load_pdf(path: Path) -> List[Document]:
    """"
    处理pdf文件
    """
    reader = PdfReader(path)#创建一个类的实例，专门用来解析PDF的类，创建实例，就可以调用他的各种方法
    docs=[]
    for i , page in enumerate(reader.pages):#枚举页数
        text=page.extract_text() or "" # 调用 PDF 页面对象的文本提取方法
        if text.strip():
            docs.append(Document(
                page_content=text,
                metadate={"source":str(path),"page":i+1},
            ))
    return docs


def load_docx(path: Path) -> List[Document]:
    d=docx.Document(str(path))
    text="\n".join(p.text for p in d.paragraphs if p.text.strip())
    return [Document(
        page_content=text, ##拼接后的文本
        metadata={"source":str(path)}, #储存文件来源的路径
    )] if text else []


def load_docs(dir_path: Path) -> List[Document]:
    p=Path(dir_path)
    docs:List[Document]=[]
    for f in p.glob("*"): #递归遍历p目录下的所有子目录
        if f.suffix.lower() == ".pdf": #获取文件扩展名 f.suffix  判断是是否为 ***
            docs.extend(load_pdf(f))
        elif f.suffix.lower() in [".docx","doc"]:
            docs.extend(load_docx(f))
        elif f.suffix.lower() in [ ".md","txt"]:
            docs.append(Document(page_content=f.read_text(encoding="utf-8"),metadata={"source":str(f)}))
    return docs

def split_docs(docs: List[Document]) -> List[Document]:
    splitter = RecursiveCharacterTextSplitter(   #递归字符分割器
        chunk_size=settings.chunk_size,          #指定每个文本块的最大长度
        chunk_overlap=settings.chunk_overlap    #指定相邻两个文本块重叠的长度
    )
    return splitter.split_documents(docs)


#该函数是 RAG 流程中的关键步骤，通过智能文本分块将长文档转为适配模型的小片段，既满足模型输入限制，又保证语义完整性，为后续向量存储和检索打下基础

