"""Names and defaults."""

DOMAIN = "says_who"
UPDATED = "says_who_updated"
PANEL = "says-who"
FILES = "/says_who_files"
KEPT = (DOMAIN, f"{DOMAIN}.ignored", f"{DOMAIN}.memory")  # what it keeps in .storage: the last diagnosis, what nobody wants to hear about, and the evidence of the last thirty days
DAYS, TIME, REPAIRS = "days", "time", "repairs"
DEFAULTS = {DAYS: 30, TIME: "03:40:00", REPAIRS: True}
