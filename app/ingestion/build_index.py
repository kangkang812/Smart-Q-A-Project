from app.ingestion.loader import load_docs,split_docs
from app.deps import get_embeddings,get_vs


def main():
    docs =split_docs(load_docs("./data/docs"))
    vs = get_vs()
    vs.add_documents(docs)
    #默认持久化了  新版本写了会报错
    # try:
    #     vs.persist() #持久化
    # except Exception:
    #     pass
    print(f"indexed{len(docs)}chunks into Chroma.")


if __name__ == "__main__":
    main()

