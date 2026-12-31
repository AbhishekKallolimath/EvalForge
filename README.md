# EvalForge v0.1

Blocks a prompt or model change that makes answers worse. Needs Python 3.9+ and Ollama.

    ollama pull qwen2.5:3b
    python evalforge.py baseline --prompt prompt.txt
    python evalforge.py check --prompt prompt.txt       # expect PASS
    python evalforge.py check --prompt bad_prompt.txt   # expect BLOCK

Edit `cases.jsonl` to add tests. Record a new baseline after changing them.
