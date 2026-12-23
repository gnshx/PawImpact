alter table actors add column if not exists session_until timestamptz;
create table if not exists memberships(
 id uuid primary key default gen_random_uuid(),room uuid not null, role text not null,
 unique(room,role), foreign key(room,role) references actors(room,role) on delete cascade,
 invite text unique, invite_until timestamptz not null default now()+interval '1 hour',
 credential text unique, public_key bytea, counter bigint not null default 0);
create table if not exists ceremonies(
 id uuid primary key default gen_random_uuid(), member uuid references memberships on delete cascade,
 challenge bytea not null, expires timestamptz not null default now()+interval '3 minutes');
create index if not exists ceremony_expiry on ceremonies(expires);
