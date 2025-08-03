from langchain_ollama import OllamaEmbeddings
from langchain_milvus import Milvus
from langchain_chroma import Chroma
from langchain_core.documents import Document
import os


def generate_embeddings(from_chunks: list[str], to_file: os.PathLike):
    embeddings = OllamaEmbeddings(model='qwen3:8b')
    # vector_store = Milvus(
    #     embedding_function=embeddings,
    #     connection_args={"uri": to_file},
    #     index_params={"index_type": "FLAT", "metric_type": "L2"},
    # )
    # if os.path.exists(to_file):
    #     os.remove(to_file)
    vector_store = Chroma(
        collection_name="example_collection",
        embedding_function=embeddings,
        persist_directory=to_file
    )
    vector_store.add_documents(documents=[Document(chunk) for chunk in from_chunks])
