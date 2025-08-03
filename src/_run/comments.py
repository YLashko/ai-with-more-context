import src.logging_setup
from src.comments.code_analyzer import CodeAnalyzer
from src.comments.embeddings import generate_embeddings
from langchain_ollama.chat_models import ChatOllama


if __name__ == '__main__':
    llm = ChatOllama(model='qwen3:8b', reasoning=False)
    ca = CodeAnalyzer(
        analyzing_model=llm,
        project_name='easy-stickers',
        project_folder='./projects/easy-stickers',
        comments_folder='./comments/easy-stickers',
        extenstions_filter=set(['.vue', '.js', '.py']),
        ignore_filter=set(['node_modules'])
    )
    ca.load_project()
    ca.run_analysis()
    ca.save_comments()
    generate_embeddings(
        from_chunks=ca.get_file_chunks(1500),
        to_file='./embeddings_db/easy-stickers'
    )
    
