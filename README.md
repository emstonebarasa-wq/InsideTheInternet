# Inside the Internet

## Run locally

From the repository folder, start the Flask app with:

```powershell
.\venv\Scripts\python.exe app.py
```

Then open `http://127.0.0.1:5000`.

## Readable data file

The app stores accounts, lessons, quiz attempts, and learning progress in the
readable JSON file `instance\inside_the_internet.json`. The app creates this
file and adds any missing seeded lessons on startup. Open it in a text editor
or VS Code to inspect the data.

Back up the JSON file before editing it. Account passwords are stored as hashes,
but the file still contains private account and progress information, so keep
it private. The app writes changes atomically and is intended for a single
application process; JSON storage does not coordinate writes across multiple
worker processes. Files under `instance\` are ignored by Git.

