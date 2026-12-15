# Muhammad Umar Naeem — Python Portfolio

## Run locally (Windows PowerShell)

```powershell
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

Create `.streamlit/secrets.toml` by copying `.streamlit/secrets.toml.example`, then set a private password:

```toml
ADMIN_PASSWORD = "umarnaeem"
```

Start the portfolio:

```powershell
streamlit run app.py
```

Open `http://localhost:8501`.

## Features
- Premium dark visual theme
- Home, About, Projects, Skills and Contact pages
- Private Admin Dashboard
- Upload/change profile picture
- Edit profile details, skills and education
- Add/delete projects

## Important storage note
This starter saves the uploaded picture and edits in local files (`uploads/` and `portfolio_data.json`). This works on your own computer. On Streamlit Community Cloud, local files may not be permanent across app restarts/redeployments. For permanent online editing, connect Supabase Storage + database before publishing. Never upload your `secrets.toml` or passwords to GitHub.
