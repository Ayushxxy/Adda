# Adda

One four-person online playground with Draw & Guess, Ludo and Archery. No accounts or private invitation controls. Anyone with the URL can join while a slot is available. Games and player state live in memory and are lost when the server restarts. This is a small friends-only prototype, not a hardened public service. The installed app requires internet to play.

Run: `python -m pip install -r requirements.txt` then `python server.py`. Default port 8770, or the PORT environment variable.

For Render: upload the source files to the root of the GitHub repository, connect the repository as a Free Python Web Service, build `pip install -r requirements.txt`, start `python server.py`. Changes to the server interrupt current games. Free hosting can sleep or restart.
