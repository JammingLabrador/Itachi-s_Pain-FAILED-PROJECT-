**How it works (ideally) in version 2:**
It generates the bare tickets, and puts them on "sale", it does this through dynamic reading and writing from a JSON file and database tables, nothing too complex in terms of the building blocks used. Oh and also, the tickets put up on sale are based on the logic that the cheapest tickets would be the most desirable and there the program kinda takes advantage of the perceived demand by limiting the stock of the three cheapest tickets to only 1 and framing it as a sort of "may the first man win" (idk man, i pulled this shit outta my ass while i was figuring out what to write code about)

As you can see, there are two versions of the main file, the first version is basically
the flawed version, but I didn't wanna remove it and start all over again, you know, it hurts to destroy something that you made, and you guys can see where I went astray.

the first version was flawed because it was too manual, and therefore prone to errors, either intentional(security risks) or not(edge cases).
I thought a bunch of admins could hypothetically run the route functions that set up the environment for the user, but where would I find admins lol

I don't know man, I made this project on the fly without thinking too much about its practicality.

UPDATE: Nah, this entire project is fucked, the apscheduler thing isn't causing any errors but it corrupts the database so only the current_board table exists, being empty.
At this point, version 1 seems more promising, cause at least it's straightforward and doesn't cause any explosions