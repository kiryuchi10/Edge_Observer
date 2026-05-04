# Edge Reader Fullstack + Hardware Integration Prompt Pack

This pack converts the uploaded Edge Reader ZIP into implementation-ready prompts and instructions for Claude, Cursor, and engineering execution.

Target project:
- Edge Reader app
- React frontend dashboard
- FastAPI backend
- Edge Agent for Raspberry Pi / Jetson / Ubuntu
- MCU bridge for Arduino / ESP32
- OpenCV measurement + CAD/Blender command generation
- MCP-style tool integration layer
- PostgreSQL/SQLite database
- Docker, Docker Compose, CI/CD, testing, validation, and hardware deployment

Recommended order:
1. Read `00_master/PROJECT_CONTEXT.md`
2. Use `01_cursor/CURSOR_MASTER_PROMPT.md` to scaffold branches and files
3. Use `02_claude/CLAUDE_IMPLEMENTATION_PROMPT.md` for implementation generation
4. Execute prompts module-by-module from folders `03_` to `10_`
5. Validate with `09_testing_validation/VALIDATION_MATRIX.md`
