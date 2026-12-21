create table if not exists actors(
 token text primary key, room uuid not null, role text not null,
 expires timestamptz default now()+interval '1 day', unique(room,role)
);
create table if not exists campaigns(
 id uuid primary key default gen_random_uuid(), room uuid not null,
 animal text not null, species text not null, purpose text not null, evidence text not null,
 goal bigint not null check(goal between 1 and 100000000),
 raised bigint not null default 0 check(raised between 0 and goal),
 status text default 'draft' check(status in ('draft','submitted','published','rejected')),
 reviewed timestamptz, reason text
);
create index if not exists campaigns_room on campaigns(room,status);
create table if not exists actions(
 campaign uuid references campaigns, actor text not null, action text not null,
 at timestamptz default now()
);
