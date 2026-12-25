# SS4-Studios-Projects

Created by **SS4 Studios** and **Saksham**, Creator & Founder.

Official source code and development records of SS4 Studios projects.

## SS4 Studios MCP Connector

A public Python MCP connector for SS4 Studios. It uses FastMCP with Streamable
HTTP at `/mcp`, FastAPI for the landing page and health endpoint, and SQLite for
the public catalog and optional community data.

## Run locally

Requires Python 3.11 or newer.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python server.py
```

Open `http://localhost:8000/`. The MCP endpoint is
`http://localhost:8000/mcp`; `/health` returns service status. For local Gemini
testing, the endpoint must be reachable by Gemini over HTTPS, for example via a
temporary HTTPS tunnel.

## Connect with Gemini

1. Copy `https://<your-app>.onrender.com/mcp` from the landing page.
2. In Gemini, open **Customize → Connectors → + Custom**.
3. Paste the MCP URL and save the connector.

Public discovery tools do not require a login. Personal tools use a `user_handle`
parameter (default `guest`) for bookmarks, reading-progress notes, and feedback.
Use a distinct handle for each profile.

## Push to GitHub

Create an empty GitHub repository, then from this project directory run:

```powershell
git init
git add server.py database.py tools templates requirements.txt Dockerfile render.yaml README.md
git commit -m "Build SS4 Studios MCP connector"
git branch -M main
git remote add origin https://github.com/<your-account>/<your-repository>.git
git push -u origin main
```

## Free Render deployment

1. Push the project to GitHub using the commands above.
2. In Render, choose **New → Blueprint**, connect the repository, and apply the
   `render.yaml` configuration. Alternatively create a **Web Service** using the
   repository, select **Docker**, and choose the Free plan.
3. Wait for the service health check to pass at `/health`.
4. Share `https://<your-app>.onrender.com/mcp` with users. The root URL serves
   the connector instructions and copy button.

FastMCP validates request hosts to protect against DNS rebinding. Render's
`RENDER_EXTERNAL_HOSTNAME` is allowed automatically. On another host, set
`SS4_ALLOWED_HOSTS` to a comma-separated list of accepted Host values. If the
MCP client sends an `Origin` header, also set `SS4_ALLOWED_ORIGINS` to the exact
allowed origins (for example `https://gemini.google.com`).

Render's free web service has an ephemeral filesystem and may sleep when idle.
Because this app stores SQLite data locally, bookmarks and feedback can be lost
when the service restarts, redeploys, or spins down. Use a host with a persistent
volume or move the database to a persistent database service before relying on
long-term personal data.

## Tools

- `get_ss4_info`
- `browse_catalog(category="")`
- `search_ss4(query)`
- `get_latest_releases`
- `bookmark_project(title, user_handle="guest", note="")`
- `get_my_bookmarks(user_handle="guest")`
- `submit_fan_feedback(user_handle, project_title, message)`

Catalog seed entries reflect only titles and categories supplied for SS4 Studios.
Add confirmed URLs and release rows to `catalog_items` and `releases` as official
content becomes available. The website, YouTube, Instagram, and other official
links can be configured with `SS4_WEBSITE_URL`, `SS4_YOUTUBE_URL`,
`SS4_INSTAGRAM_URL`, and `SS4_OTHER_URL`.

## Security and authentication status

The public MCP endpoint has no admin or destructive tools. Tool inputs are
length-checked, catalog and user data are queried with parameterized SQL, and
community writes are limited per handle (30 bookmark saves/updates and 5
feedback submissions per hour), with service-wide caps of 500 bookmark writes
and 100 feedback submissions per hour. This is basic anti-spam protection, not
identity-based abuse prevention.

**User handles are not authentication.** Anyone can choose another person's
handle and read or update bookmarks for that handle. Do not store sensitive
personal data and do not treat bookmarks as private until authentication is
enabled. The `users.auth_subject` column is reserved for a verified OAuth
subject; use it in a future OAuth 2.0/PKCE or validated Bearer-token integration
to resolve the caller to a server-verified user ID. Never trust a client-supplied
handle or store raw bearer tokens. The catalog is public; write tools are
optional and persist feedback in the SQLite database.
