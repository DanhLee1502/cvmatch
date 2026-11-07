"""cvmatch_mcp — MCP server (stdio) đưa các chức năng của CVMatch cho các agent dùng.

Server gọi trực tiếp các service Python trong `app.services` / `app.pipeline` (in-process,
không qua HTTP). Chạy từ thư mục `backend`:  `python -m cvmatch_mcp`.
"""

SERVER_NAME = "cvmatch_mcp"
__version__ = "0.1.0"
