# httprepeater

This project sends HTTP requests defined by a raw request template (request.txt),
replacing the placeholder `%%replacement%%` with each non-empty line from `modifications.txt`.

## Virtual environment

A local Python virtual environment is included in the project as `.venv`.

- Activate on Windows (PowerShell):
  - `./.venv/Scripts/Activate.ps1`
- Activate on Windows (cmd):
  - `..\.venv\Scripts\activate.bat`

Install dependencies (already installed in `.venv` if you used the prepared environment):

```
pip install -r requirements.txt
```

## Run

Once the venv is active:

```
python main.py
```

The script will parse `request.txt`, substitute values from `modifications.txt`, and send one request per line, using 5 parallel threads.

## IDE Run configurations

- PyCharm/IntelliJ IDEA:
  - A run configuration is provided at `.idea/runConfigurations/Run_main.xml`.
  - It uses the project venv interpreter at `.venv\Scripts\python.exe` and runs `main.py` with working directory set to the project root.
  - Open the project in PyCharm and select "Run main" from the Run configurations dropdown.

- VS Code:
  - `.vscode/settings.json` selects the interpreter `.venv/Scripts/python.exe` automatically for the workspace.
  - `.vscode/launch.json` provides a launch config "Python: Run main.py (venv)" to run `main.py` using the venv.
