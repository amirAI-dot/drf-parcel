# Security

Report a vulnerability privately, through GitHub's *Report a vulnerability*
on the repository's Security tab - not in a public issue.

## What the library does for you

* **A bug never tells its secrets.** An unexpected exception answers a
  generic sentence; its text - a query, a path, a person's details - stays in
  the log.
* **A 404 says nothing of what was looked for.** Django's text names the
  model; the answer does not.
* **The database's words stay in the database.** A constraint is answered by
  its kind, never its text, a column's or a constraint's name.
* **A client cannot read a whole table.** Every page size a client chooses
  has a ceiling, and none can be switched off.
* **A cursor cannot be forged.** It is signed with the project's
  `SECRET_KEY`; one changed by hand is refused before the database is asked.
  It is signed, not encrypted: order a feed only by a value its readers may
  see, and keep an `OrderingFilter`'s `ordering_fields` to such values.
* **A refused request is not a bug.** What Django refuses - a form of too
  many fields, a body over its limit, `BadRequest`, `SuspiciousOperation` -
  is a 400 that says nothing of it, told to Django's security log as Django
  tells it, and never handed to the reporter: a flood of them is not a flood
  of bug reports.
* **The server failing is heard of.** Every 5xx - a bug, or one raised on
  purpose - is logged and reported.

## What it does not do

`data` leaves the server as it was raised: put in it only what the person
asking may read.
