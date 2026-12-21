create table if not exists funds(
 room uuid primary key, budget bigint not null check(budget between 1 and 100000000),
 cap bigint not null check(cap between 1 and budget), available bigint not null check(available between 0 and budget),
 expires timestamptz not null default now()+interval '24 hours'
);
create table if not exists intents(
 id uuid primary key default gen_random_uuid(), room uuid not null, request_key uuid not null,
 campaign uuid references campaigns not null, amount bigint not null check(amount between 1 and 100000000),
 estimate bigint not null check(estimate between 0 and amount),
 expires timestamptz not null default now()+interval '15 minutes',
 status text default 'pending' check(status in ('pending','confirmed','review')),
 unique(room,request_key)
);
create table if not exists events(
 intent uuid primary key references intents, payload_hash text not null, received timestamptz default now()
);
create table if not exists conflicts(
 intent uuid references events, payload_hash text, primary key(intent,payload_hash)
);
create table if not exists postings(
 intent uuid primary key references events, direct bigint not null check(direct>0),
 matched bigint not null check(matched between 0 and direct), posted timestamptz default now()
);
create or replace view ledger as
 select p.intent,i.campaign,i.room,l.account,l.sen from postings p join intents i on p.intent=i.id
 cross join lateral (values ('clearing',-direct),('sponsor',-matched),('restricted',direct+matched)) l(account,sen)
 where l.sen<>0;
create table if not exists outbox(
 intent uuid primary key references events, outcome text not null, created timestamptz default now()
);
create or replace function deny_change() returns trigger language plpgsql as $$
begin raise exception 'immutable record'; end;
$$;
do $$
declare rel text;
begin
 foreach rel in array array['actions','postings','events'] loop
 execute format('create or replace trigger immutable before update or delete on %I for each row execute function deny_change()',rel);
 end loop;
end $$;
