import os

def custom_walk(path: os.PathLike, file_extensions: set[str], exclude_filter: set[os.PathLike]):
    if path in exclude_filter:
        return []

    if os.path.isfile(path):
        return [path] if os.path.splitext(path)[-1] in file_extensions else []
    
    if os.path.isdir(path):
        found = []
        for dir_file_name in os.listdir(path):
            found += custom_walk(os.path.join(path, dir_file_name), file_extensions, exclude_filter)
        return found


def file_path_to_index(file_path: str) -> str:
    return os.path.splitext(str(file_path).replace('/', '__').strip('.'))[0]
