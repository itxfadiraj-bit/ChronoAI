# AI-assisted development log
Initial development used ChatGPT to read the B01 brief, design the app and implement the initial source files.
Representative user prompt: "Build a premium Streamlit timetable app with manual entry, upload PDF/Excel/Word/images and AI prompt extraction for a selected section."
Implementation decisions: independent scheduling engine, optional local LLM, editable import preview, greedy benchmark.
Verification: unit tests, document extraction tests, Streamlit page checks and synthetic baseline run. See evaluation/.
Limitations: actual local LLM not available for a live inference test during this development session. Students must verify own inputs, record additional prompts, code changes, failures, fixes and team review as they occur. Do not represent this generated log as work done by individual students.
