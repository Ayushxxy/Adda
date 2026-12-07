# Adda

One four-person online playground with Draw & Guess, Ludo, Archery and Pool. No accounts or private invitation controls. Anyone with the URL can join while a slot is available. Games and player state live in memory and are lost when the server restarts. This is a small friends-only prototype, not a hardened public service. The installed app requires internet to play.

Run: `python -m pip install -r requirements.txt` then `python server.py`. Default port 8770, or the PORT environment variable.

For Render: upload the source files to the root of the GitHub repository, connect the repository as a Free Python Web Service, build `pip install -r requirements.txt`, start `python server.py`. Changes to the server interrupt current games. Free hosting can sleep or restart.

Music credits: Gymnopédie No. 1, performed by Robin Alciatore, via Musopen (public domain): https://commons.wikimedia.org/wiki/File:Erik_Satie_-_gymnopedies_-_la_1_ere._lent_et_douloureux.ogg
Clair de lune, performed by Laurens Goedhart, licensed CC BY 3.0: https://commons.wikimedia.org/wiki/File:Clair_de_lune_(Claude_Debussy)_Suite_bergamasque.ogg and https://creativecommons.org/licenses/by/3.0/ . Both recordings edited to 35-second excerpts from later in the performances, with fade in/out, and converted to mono MP3 (64 kbps). Detailed attribution is in music-credits.txt.

Pool: 2–4 players, take one shot per turn; each coloured ball scores one point. The white cue ball scores nothing and returns to the table if pocketed. Most coloured balls wins once all 15 are potted.

Game chat: players in Adda can chat in each game. Messages are kept in memory for the current game (last 50) and disappear when it ends or the server restarts. Draw & Guess uses a single chat-and-guess box: correct guesses are scored privately, and already-guessed players and the drawer cannot reveal the exact active answer in chat.

## Carrom (Adda rules)
2–4 players. Use the slider to move the striker, pull back on the board and release. Each coin is 1 point, the red queen is 2; a pocketed striker deducts 1 point (minimum score 0). A clean coin pocket earns another turn. Once all coins are pocketed, the highest score wins. These are simplified Adda rules, not official tournament carrom rules.
## It is completely end to end encrypted with only a single server
