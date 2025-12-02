from langchain_openai import ChatOpenAI,OpenAIEmbeddings


from app.config import settings
from app.rag.vectorstore import get_vectorstore
from langchain_community.embeddings import ZhipuAIEmbeddings


def get_llm():
    return ChatOpenAI(
        model=settings.model_name,
        api_key=settings.deepseek_api_key,
        temperature=0.2,
        streaming=True,
        base_url=settings.base_url,
    )


# def get_embeddings():
#     return OpenAIEmbeddings(
#         api_key=settings.zhipu_api_key,
#         base_url=settings.zhipu_base_url,
#         model=settings.embeddings_model_name
#     )
def get_embeddings():
    return ZhipuAIEmbeddings(
        model = settings.embeddings_model_name,
        api_key = settings.zhipu_api_key
    )


def get_vs():
    return get_vectorstore(get_embeddings())

if __name__ == "__main__":
    print(get_llm())
    # # print(get_embeddings())
    print(get_vs())


    llm = get_llm()
    response = llm.invoke("你好，介绍一下自己")
    print(response.content)