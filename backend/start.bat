set FLASK_APP=wsgi:app
set FLASK_ENV=development
REM 为保证录制稳定，禁用 reloader。
venv\Scripts\flask.exe run --no-reload --host=0.0.0.0 --port=5001