from pydantic import BaseModel

class FunctionPoint(BaseModel):
    start_line: int
    end_line: int
    point_name: str

class FunctionPoints(BaseModel):
    function_points: list[FunctionPoint]

class Comment(BaseModel):
    comment: str
