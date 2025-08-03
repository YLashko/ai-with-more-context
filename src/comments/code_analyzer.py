from langchain_ollama.chat_models import ChatOllama
from langchain_core.language_models.chat_models import BaseChatModel
from logging import Logger
from src.comments.util import custom_walk, file_path_to_index
from src.comments.models import FunctionPoints, Comment
from langchain_core.prompts import PromptTemplate
import hashlib
from src.comments import prompts
import logging
import json
import os


logger = logging.getLogger('pa')


class ConfigurationError(Exception): ...


class AnalysisFile:
    def __init__(self, calculate_hash: bool = False):
        self.is_calculate_hash = calculate_hash
        self.contents: list[str] | None = None
        self.file_comment = None
        self.function_points = None
        self.llm_comments: dict[str, str] = {}
        self.content_hash: str | None = None
        self.path = None
    

    def read_file(self, path: os.PathLike) -> None:
        self.path = path
        file_contents = (f := open(path)).readlines()
        f.close()
        self.set_contents(file_contents)


    def set_contents(self, lines: list[str]):
        self.contents = lines
        if self.is_calculate_hash:
            self.hash_contents()

    
    def get_function_point_contents(self, function_point: dict):
        if not function_point in self.function_points:
            raise ValueError("Function point does not exist.")
        
        min_idx = max(0, function_point["start_line"] - 1) # accounting for lines starting from 1
        max_idx = min(len(self.contents), function_point["end_line"] + 2) # higher idx is excluded

        return ''.join([
            self.format_line(i)
            for i in range(min_idx, max_idx)
        ])
    

    def is_empty(self) -> bool:
        return ''.join(self.contents).strip() == ''
    

    def format_line(self, line_n: int, line_numbers: bool = True, comments: bool = True) -> str:
        """"""
        return (f'{line_n + 1} | ' if line_numbers else '') + \
            (self.contents[line_n].strip('\n')) + \
            (f'# {self.llm_comments[str(line_n + 1)]}' if comments and (str(line_n + 1) in self.llm_comments.keys()) else '') + \
            '\n'
    

    def get_contents_str(self, line_numbers: bool = True, comments: bool = True) -> str:
        """Format for the llm"""
        return ''.join([
            self.format_line(i, line_numbers=line_numbers, comments=comments)
            for i in range(len(self.contents))
        ])
    

    def complete_with_comments(self, comments: dict) -> str:
        if not self.contents:
            raise ConfigurationError('Contents are not loaded or empty')

        if not self.content_hash:
            self.hash_contents()
        
        if self.content_hash == comments["hash"]:
            self.function_points = comments["function_points"] if "function_points" in comments.keys() else None
            self.llm_comments = comments["llm_comments"] if "llm_comments" in comments.keys() else None
            self.file_comment = comments["file_comment"] if "file_comment" in comments.keys() else None
    

    def to_vector_store_chunks(self, chunk_size: int) -> list[str]:
        header = (f'File: {self.path}\n' if self.path else '') + \
            (f'File summary: {self.file_comment}' if self.file_comment else '')
        current_chunk_size = 0
        current_position = 0
        current_chunk = header
        chunks = []
        for point_n, function_point in enumerate(self.function_points):
            current_chunk += ('\n' + ''.join(
                [
                    self.format_line(
                        line_n=i,
                        line_numbers=False,
                        comments=True
                    ) for i in range(current_position, min(function_point["end_line"] + 1, len(self.contents)))
                ]
            ))
            current_position = function_point["end_line"]
            current_chunk_size += (function_point["end_line"] - current_position + 1)
            
            if len(current_chunk) > chunk_size or point_n == len(self.function_points) - 1:
                chunks.append(current_chunk)
                current_chunk = header
                current_chunk_size = 0

        if current_position < len(self.contents):
            current_chunk = header
            current_chunk += ('\n' + ''.join(
                [
                    self.format_line(
                        line_n=i,
                        line_numbers=False,
                        comments=True
                    ) for i in range(current_position, len(self.contents))
                ]
            ))
            chunks.append(current_chunk)
        return chunks
    

    @property
    def is_analysis_completed(self):
        return self.function_points and self.llm_comments


    def add_function_point_comment(self, function_point: dict, comment: str) -> None:
        if not function_point in self.function_points:
            raise ValueError("Function point does not exist.")
        
        comment_line = str(function_point["start_line"])
        if comment_line in self.llm_comments.keys():
            self.llm_comments[comment_line] += comment
        else:
            self.llm_comments[comment_line] = comment
    

    def add_file_comment(self, file_comment: str):
        self.file_comment: str = file_comment
    

    def hash_contents(self) -> None:
        self.content_hash = hashlib.sha256(''.join(self.contents).encode('utf-8')).hexdigest()

    
    def write_function_points_to_file(self, path: os.PathLike):
        file = open(path, 'w')
        file.write(json.dumps({
            "function_points": self.function_points,
            "llm_comments": self.llm_comments,
            "file_path": self.path,
            "file_comment": self.file_comment,
            "hash": self.content_hash
        }))
        file.close()


class CodeAnalyzer:
    def __init__(
            self, analyzing_model: BaseChatModel,
            project_name: str,
            project_folder: os.PathLike, 
            comments_folder: os.PathLike, 
            extenstions_filter: set[str], 
            ignore_filter: set[os.PathLike]
        ):
        self.model: BaseChatModel = analyzing_model
        self.project_name: str = project_name
        self.project_folder: os.PathLike = project_folder
        self.comments_folder: os.PathLike = comments_folder
        self.extenstions_filter: set[str] = extenstions_filter
        self.ignore_filter = set([os.path.join(self.project_folder, file_filter) for file_filter in ignore_filter])
        self.files_dict: dict[str, AnalysisFile] = {}


    def find_function_points(self, file: AnalysisFile):
        """
        Finds function points and adds them inplace
        """
        file_model = self.model.with_structured_output(FunctionPoints)

        prompt_template = PromptTemplate.from_template(prompts.FIND_FUNCTION_POINTS)
        prompt_value = prompt_template.invoke({"file_contents": file.get_contents_str(line_numbers=True, comments=False)})
        function_points = file_model.invoke(prompt_value) # todo replace with ainvoke with asyncio for apis

        if isinstance(function_points, FunctionPoints):
            function_points = function_points.model_dump()
        file.function_points = function_points['function_points']


    def comment_function_points(self, file: AnalysisFile):
        """"""
        comment_model = self.model.with_structured_output(Comment)
        function_point_template = PromptTemplate(
            template=prompts.COMMENT_FUNCTION_POINT, 
            input_variables=['function_point_contents']
        )

        for function_point in file.function_points:
            function_point_contents = file.get_function_point_contents(
                function_point=function_point
            )
            
            prompt_value = function_point_template.invoke(
                {
                    "function_point_contents": function_point_contents
                }
            )

            # logger.info('Asked to generate code for function point \n' + str(prompt_value))
            comment = comment_model.invoke(prompt_value)
            if isinstance(comment, Comment):
                comment = comment.model_dump()

            file.add_function_point_comment(
                function_point=function_point,
                comment=comment["comment"]
            )
    

    def comment_file(self, file: AnalysisFile):
        comment_model = self.model.with_structured_output(Comment)
        file_comment_template = PromptTemplate(
            template=prompts.COMMENT_FILE, 
            input_variables=['function_points']
        )
        prompt_value = file_comment_template.invoke(
            {
                "function_points": json.dumps(file.function_points)
            }
        )
        comment = comment_model.invoke(prompt_value)
        if isinstance(comment, Comment):
            comment = comment.model_dump()
        file.add_file_comment(comment["comment"])
    

    def load_comments(self) -> dict:
        loaded_comments = {}
        for file in os.listdir(self.comments_folder):
            if not os.path.splitext(file)[-1] == '.json':
                continue
            
            with open(os.path.join(self.comments_folder, file), 'r') as f:
                comments: dict = json.loads(f.read())

            loaded_comments[os.path.splitext(file)[0]] = comments
        
        return loaded_comments


    def get_file_chunks(self, min_chunk_size: int) -> list[str]:
        chunks = []
        for file in self.files_dict.values():
            if file.is_analysis_completed:
                chunks += file.to_vector_store_chunks(min_chunk_size)
        return chunks
    

    def save_comments(self):
        for path, analysis_file in self.files_dict.items():
            save_path = os.path.join(self.comments_folder, file_path_to_index(path) + '.json')
            logger.info(f"Saving the file {save_path}")
            analysis_file.write_function_points_to_file(
                path=save_path
            )

    
    def load_project(self):
        """"""
        logger.info("Scanning the project folder...")
        files = custom_walk(
            path=self.project_folder,
            file_extensions=self.extenstions_filter,
            exclude_filter=self.ignore_filter
        )
        logger.info(f"Found {len(files)} files")

        self.files_dict: dict[str, AnalysisFile] = {}

        for file_path in files:
            logger.info(f'Loaded {file_path}')

            analysis_file = AnalysisFile(calculate_hash=True)
            analysis_file.read_file(file_path)
            self.files_dict[file_path] = analysis_file
        
        for loaded_comments_file in self.load_comments().values():
            analysis_file: AnalysisFile = self.files_dict[loaded_comments_file["file_path"]]
            if not analysis_file.is_empty():
                self.files_dict[loaded_comments_file["file_path"]].complete_with_comments(loaded_comments_file)
        
    def run_analysis(self):
        if not self.files_dict:
            raise ConfigurationError('load_project first')

        for path, analysis_file in self.files_dict.items():
            if analysis_file.is_empty():
                continue

            if analysis_file.is_analysis_completed:
                continue
            
            logger.info(f'Detected a change in {path}, running the analysis')
            self.find_function_points(analysis_file)
            logger.info(f"Found {len(analysis_file.function_points)} function points for {path}")

            logger.info(f"Commenting the function points for {path}")
            self.comment_function_points(file=analysis_file)
            self.comment_file(file=analysis_file)
            

class CodeComment: ...

