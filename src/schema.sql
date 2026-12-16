PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS accounts(id INTEGER PRIMARY KEY, company TEXT,domain TEXT UNIQUE,url TEXT,industry TEXT,split TEXT);
CREATE TABLE IF NOT EXISTS pages(id INTEGER PRIMARY KEY REFERENCES accounts, stamp TEXT,hash TEXT,page TEXT);
CREATE TABLE IF NOT EXISTS runs(run_id TEXT PRIMARY KEY,id INTEGER REFERENCES accounts,stamp TEXT,version TEXT,mode TEXT,hash TEXT,score INTEGER,state TEXT,reason TEXT,evidence TEXT,latency_ms REAL,cache INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS contacts(run_id TEXT PRIMARY KEY REFERENCES runs,persona TEXT,verified INTEGER DEFAULT 0,bant TEXT);
CREATE TABLE IF NOT EXISTS outreach_drafts(run_id TEXT PRIMARY KEY REFERENCES runs,body TEXT,audit TEXT);
CREATE TABLE IF NOT EXISTS agent_runs(run_id TEXT REFERENCES runs,agent_name TEXT,prompt_version TEXT,latency_ms REAL,input_tokens INTEGER,output_tokens INTEGER,cost_usd REAL,status TEXT,failure_reason TEXT, PRIMARY KEY(run_id,agent_name));
CREATE TABLE IF NOT EXISTS decisions(run_id TEXT PRIMARY KEY REFERENCES runs,stamp TEXT,action TEXT,tag TEXT,note TEXT);
CREATE TABLE IF NOT EXISTS outbox(id INTEGER PRIMARY KEY REFERENCES accounts,run_id TEXT UNIQUE REFERENCES runs,body TEXT,stamp TEXT);
CREATE TABLE IF NOT EXISTS prompt_versions(version TEXT PRIMARY KEY,description TEXT);
CREATE TABLE IF NOT EXISTS experiment_runs(version TEXT,split TEXT,metrics TEXT, PRIMARY KEY(version,split));
CREATE TABLE IF NOT EXISTS feedback(run_id TEXT PRIMARY KEY REFERENCES runs, note TEXT);
CREATE TABLE IF NOT EXISTS budget(stamp TEXT,run_id TEXT,unit TEXT,amount INTEGER);
CREATE TABLE IF NOT EXISTS model_cache(key TEXT PRIMARY KEY,stamp TEXT,result TEXT);
CREATE TABLE IF NOT EXISTS activities(
    reference TEXT PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES runs,
    kind TEXT NOT NULL CHECK(kind IN ('Validated','Sent','Follow-up','Stop')),
    stamp TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS goals(
    day TEXT PRIMARY KEY,
    research INTEGER NOT NULL,
    validated INTEGER NOT NULL,
    sent INTEGER NOT NULL,
    followup INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS outcomes(
    reference TEXT PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES runs,
    kind TEXT NOT NULL CHECK(kind IN ('Reply','Meeting booked','Meeting held','Opportunity')),
    stamp TEXT NOT NULL,
    UNIQUE(run_id,kind)
);
CREATE VIEW IF NOT EXISTS history AS SELECT * FROM activities UNION ALL SELECT * FROM outcomes;
