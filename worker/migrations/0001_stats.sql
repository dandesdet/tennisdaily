CREATE TABLE sessions (s TEXT PRIMARY KEY, t INTEGER NOT NULL, fresh INTEGER, country TEXT, city TEXT, src TEXT, lang TEXT, dev TEXT);
CREATE TABLE events (id INTEGER PRIMARY KEY, s TEXT NOT NULL, t INTEGER NOT NULL, type TEXT NOT NULL, path TEXT, v TEXT);
CREATE INDEX events_t ON events (t);
CREATE INDEX events_s ON events (s);
CREATE INDEX sessions_t ON sessions (t);
