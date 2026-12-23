alter table memberships add column if not exists sponsor_approved boolean not null default false;
create table if not exists operator_actions(
 id uuid primary key default gen_random_uuid(),
 room uuid not null, role text not null, action text not null check(action in ('recover','approve','suspend')),
 reference uuid not null unique, recorded timestamptz not null default now(),
 foreign key(room,role) references actors(room,role) on delete cascade
);
