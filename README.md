# Adda — single-place lobby

Four-person lobby, no room codes or accounts. This is a prototype, not a hardened public service. The game tiles are placeholders. Anyone with the public URL may join while a slot is available. The player list is in memory and resets if the server restarts. The client sends a small keep-alive while connected; this cannot prevent a provider restart or network failure.

## Run
`python -m pip install -r requirements.txt` then `python server.py`. Default port 8770; deployment uses the PORT environment variable.

## Free Render deployment
Upload these files to the root of a GitHub repository. On Render create a Web Service (not a Static Site), connect the repo, choose Python and Free, with build command `pip install -r requirements.txt` and start command `python server.py`. Render supplies a public onrender.com address. Free hosting may sleep and restart; no deployment has been done by this project itself. Don't add a payment method if unexpected charges are unacceptable.
