FIND_FUNCTION_POINTS = 'You are a code analysing tool. ' \
'Your task is to find function points in a given file. ' \
'Function points can be a single function block within a' \
'program, like a python function, a sql procedure, or an html ' \
'with contents of a similar purpose, serving as a single unit.' \
'Find such function points and return their names and line' \
'numbers, accordingly to the provided format. point_name is' \
'a very short name of the point (50 characters max), like function/procedure/element/table name.' \
'Return as many function points as you can identify, preferrably covering the whole file .' \
'File contents with line numbers:\n' \
'{file_contents}'

COMMENT_FUNCTION_POINT = 'You are a code analysing tool. ' \
'You are given a piece of code with line numbers on the left, ' \
'and your task is to leave a short meaningful comment on what the ' \
'code does (input parameters, manipulations and output). Explain ' \
'its input, how the data is processed, and output. The key is to ' \
'summarize the code in the grand scheme of things to be able to refer ' \
'to it later based on the summary. ' \
'Code:\n' \
'{function_point_contents}'

COMMENT_FILE = 'You are a code analysing tool. ' \
'You are presented with a summary of various function' \
'points of a single file. Your task is to summarize the whole' \
'file. The meaning should be clear and relatively short (try to' \
'keep it under 100-150 characters if possible). Function points: ' \
'{function_points}'
