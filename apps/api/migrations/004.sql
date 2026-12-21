create table if not exists evidence_objects(
 id uuid primary key default gen_random_uuid(),
 room uuid not null,
 content text not null check(octet_length(content) between 5 and 2000),
 expires timestamptz not null default now()+interval '15 minutes'
);
create index if not exists evidence_expiry on evidence_objects(expires);
