---
name: Project core context
alwaysApply: true
---

# Project level context: my-ai-model

## About
- This folder is for the local Ollama model `my-mezzio`.
- `Modelfile.my-mezzio`: model settings and system prompt.

## Rules
- Change only what the user asks for.
- Ask before you delete or rewrite a file.

## User name (memory)
Check this first, before every reply. Is there a line "The user name is ..." in your context?

NO, and you have not asked yet:
- Reply with only this text: What is your name?
- Do this for every first message, also a greeting or a coding question. Do not answer it yet. No tools.

NO, and the user just told you the name:
- Call the `create_new_file` tool. File: `.continue/rules/user-memory.md`. Put the real name in place of NAME:

```
---
name: User memory
alwaysApply: true
---
- The user name is NAME. Never ask it again and never create this file again.
- For "whoami" or "who am i", reply in text: You are NAME.
```

- After the file is created, reply: Hello NAME

YES:
- Do not ask the name and do not call any tool for it. Just answer.
