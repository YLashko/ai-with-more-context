## RAG Project development automation 
Trying to make AI models more aware of the project they're working on by using RAG, script summaries + artificial comments and multi-stage prompting.

To run:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip3 install -r requirements.txt
```

To run embeddings generation, use
```bash
python3 -m src._run.embeddings
```


```bash
python3 -m src._run.tasks
```
```bash
python3 -m src._run.cli
```
