from pydantic import BaseModel
from dotenv import load_dotenv
import os

load_dotenv()

class Settings(BaseModel):
    deepseek_api_key: str = os.getenv("k", "")
    model_name: str = os.getenv("MODEL_NAME", "deepseek-chat")
    chroma_dir: str = os.getenv("CHROMA_DIR", "./data/chroma")
    chroma_host: str = os.getenv("CHROMA_HOST", "localhost")
    chroma_port: int = int(os.getenv("CHROMA_PORT", "8000"))
    collection_name: str = os.getenv("COLLECTION_NAME", "knowledge_base")
    chunk_size: int = int(os.getenv("CHUNK_SIZE", "2000"))
    chunk_overlap: int = int(os.getenv("CHUNK_OVERLAP", "120"))

    base_url: str = os.getenv("BASE_URL","https://api.deepseek.com/v1")
    zhipu_base_url: str = os.getenv("ZHIPU_BASE_URL", "https://open.bigmodel.cn/api/paas/v4/")
    zhipu_api_key: str = os.getenv("ZHIPU_API_KEY")
    embeddings_model_name: str = os.getenv("EMBEDDINGS_MODEL_NAME","embedding-3")

settings = Settings()

if __name__ == "__main__":
    print(settings.zhipu_api_key)
    print(settings.deepseek_api_key)