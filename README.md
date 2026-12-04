# Aegis Sentinel

A Streamlit demonstration prototype for Fire NOC application intake and review.

## Run locally

1. Install Python 3.10 or newer.
2. Open this folder in VS Code.
3. In the VS Code terminal, run `python -m pip install -r requirements.txt`.
4. Create `.streamlit/secrets.toml` (see the example below).
5. Run `python -m streamlit run app.py`.

## Private local secrets

Create a folder named `.streamlit`, then create `secrets.toml` inside it. Put your own private values in it:

```toml
GEMINI_API_KEY = "YOUR_GEMINI_API_KEY"
AEGIS_OFFICER_PASSWORD = "CHOOSE_A_PRIVATE_OFFICER_PASSWORD"
AEGIS_ADMIN_PASSWORD = "CHOOSE_A_PRIVATE_ADMIN_PASSWORD"
```

Do not commit `secrets.toml` or share its contents. The `.gitignore` file excludes it. Configure these values in Streamlit Community Cloud's Advanced settings > Secrets when deploying.

The first run creates the demo staff accounts only if the passwords above are configured. Applicant accounts can register from the app.

## Demo staff usernames

- Officer email: `officer@aegis.demo`
- Admin email: `admin@aegis.demo`

Use the private passwords you configured above.

## Important limitations

This is a hackathon/demo prototype, not a production Fire NOC service. It uses local SQLite and local file storage. Streamlit Community Cloud does not guarantee persistence of local files, so user accounts, applications, and uploaded documents may be lost after a restart or platform cleanup. Use synthetic test data only. A production deployment needs managed persistent database and file storage, stronger access controls, backups, and security review. AI suggestions are not official decisions.
